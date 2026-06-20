import os
import re
import shutil
import tempfile
import zipfile
from datetime import datetime
from typing import Dict, List, Optional
import xml.etree.ElementTree as ET

from drp_toolkit.core.logger import get_logger
from drp_toolkit.core.parser import read_xml, write_xml
from drp_toolkit.core.models import DRPProject, DRPTimeline, DRPTrack, DRPClip, DRPEffect
from drp_toolkit.core.plugin import PluginContext, DRPPlugin

logger = get_logger()

# Regex to match standard UUID pattern
UUID_PATTERN = re.compile(r'[a-f0-9]{8}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{12}', re.IGNORECASE)

class DRPEngine:
    """
    Manages the lifecycle of DRP extraction, model parsing, pipeline execution,
    automatic backup generation, and transactional writeback.
    """
    def __init__(self):
        self.temp_dir: Optional[tempfile.TemporaryDirectory] = None
        self.extracted_path: Optional[str] = None
        self.original_drp_path: Optional[str] = None

    def load_project(self, drp_path: str) -> DRPProject:
        """
        Extracts the DRP and parses the project structure and timeline data models.
        """
        logger.info(f"Loading DRP file: {drp_path}")
        self.original_drp_path = drp_path
        
        # Create a unique temporary directory
        self.temp_dir = tempfile.TemporaryDirectory(prefix="drp_toolkit_")
        self.extracted_path = self.temp_dir.name
        logger.debug(f"Created temporary workspace at: {self.extracted_path}")

        # Extract the DRP (ZIP format)
        try:
            with zipfile.ZipFile(drp_path, 'r') as zip_ref:
                zip_ref.extractall(self.extracted_path)
            logger.info("DRP archive successfully extracted.")
        except Exception as e:
            logger.error(f"Failed to extract DRP zip archive: {e}")
            self.cleanup()
            raise

        # 1. Build a timeline UUID -> Name mapping from MediaPool folder configurations
        timeline_name_map = self._build_timeline_mapping()
        logger.debug(f"Discovered timeline name mappings: {timeline_name_map}")

        # 2. Find and parse timeline XMLs in SeqContainer
        timelines: List[DRPTimeline] = []
        seq_dir = os.path.join(self.extracted_path, "SeqContainer")
        
        if os.path.exists(seq_dir):
            for file in os.listdir(seq_dir):
                if file.endswith(".xml"):
                    xml_path = os.path.join(seq_dir, file)
                    timeline_uuid = os.path.splitext(file)[0]
                    timeline_name = timeline_name_map.get(timeline_uuid, f"Timeline ({timeline_uuid[:8]})")
                    
                    try:
                        timeline_model = self._parse_timeline(xml_path, timeline_uuid, timeline_name)
                        timelines.append(timeline_model)
                    except Exception as e:
                        logger.warning(f"Skipping timeline {file} due to parsing error: {e}")
        else:
            logger.warning("No SeqContainer directory found in DRP file.")

        project_name = os.path.splitext(os.path.basename(drp_path))[0]
        project = DRPProject(name=project_name, extracted_path=self.extracted_path, timelines=timelines)
        logger.info(f"Successfully loaded project '{project.name}' with {len(project.timelines)} timelines.")
        return project

    def run_pipeline(self, project: DRPProject, plugins: List[DRPPlugin], options: Dict[str, dict]) -> bool:
        """
        Executes a sequence of plugins on the project context.
        """
        context = PluginContext(project=project)
        
        for plugin in plugins:
            plugin_opts = options.get(plugin.name, {})
            context.options = plugin_opts
            logger.info(f"Running plugin: {plugin.name} ({plugin.description})")
            
            try:
                success = plugin.run(context)
                if not success:
                    logger.error(f"Plugin '{plugin.name}' failed. Aborting pipeline.")
                    return False
            except Exception as e:
                logger.error(f"Unhandled exception running plugin '{plugin.name}': {e}", exc_info=True)
                return False
                
        logger.info("Pipeline executed successfully.")
        return True

    def save_project(self, project: DRPProject, output_drp_path: str):
        """
        Writes modifications back to the XML files and packages them into the target DRP.
        Generates a backup of the original target file if it already exists.
        """
        if not self.extracted_path:
            raise ValueError("No active project loaded to save.")

        logger.info(f"Saving project modifications to: {output_drp_path}")

        # 1. Timeline XML files are already modified directly on disk as raw text to preserve formatting and comments,
        # so there is no need to write back using the ElementTree write_xml.

        # 2. If destination file exists, create a timestamped backup
        if os.path.exists(output_drp_path):
            self._create_backup(output_drp_path)

        # 3. Zip temp workspace back to target DRP (transactional write)
        temp_zip_path = output_drp_path + ".tmp"
        try:
            logger.debug(f"Compressing workspace to temporary file: {temp_zip_path}")
            with zipfile.ZipFile(temp_zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
                for root, dirs, files in os.walk(self.extracted_path):
                    for file in files:
                        abs_path = os.path.join(root, file)
                        rel_path = os.path.relpath(abs_path, self.extracted_path)
                        zipf.write(abs_path, rel_path)
            
            # Atomic rename to final path
            if os.path.exists(output_drp_path):
                os.remove(output_drp_path)
            os.rename(temp_zip_path, output_drp_path)
            logger.info(f"[+] Successfully saved repaired project DRP to: {output_drp_path}")
        except Exception as e:
            logger.error(f"Failed to compress repaired DRP archive: {e}")
            if os.path.exists(temp_zip_path):
                os.remove(temp_zip_path)
            raise

    def cleanup(self):
        """
        Cleans up the temporary directory workspace.
        """
        if self.temp_dir:
            logger.debug("Cleaning up temporary workspace directory...")
            self.temp_dir.cleanup()
            self.temp_dir = None
            self.extracted_path = None
            logger.debug("Cleanup complete.")

    def _build_timeline_mapping(self) -> Dict[str, str]:
        """
        Scans all MpFolder.xml files inside MediaPool directory to map Sequence UUIDs
        contained in binary FieldsBlobs to readable Timeline Names.
        """
        mapping: Dict[str, str] = {}
        media_pool_dir = os.path.join(self.extracted_path, "MediaPool")
        
        if not os.path.exists(media_pool_dir):
            return mapping

        for root, dirs, files in os.walk(media_pool_dir):
            for file in files:
                if file == "MpFolder.xml":
                    filepath = os.path.join(root, file)
                    try:
                        tree = read_xml(filepath)
                        for elem in tree.iter():
                            # Look for timeline records
                            if elem.tag.endswith("Sm2Timeline"):
                                name_elem = elem.find("Name")
                                name = name_elem.text if name_elem is not None else "Unnamed Timeline"
                                
                                seq_elem = elem.find("Sequence")
                                if seq_elem is not None:
                                    sm2_seq = seq_elem.find("Sm2Sequence")
                                    if sm2_seq is not None:
                                        fb = sm2_seq.find("FieldsBlob")
                                        if fb is not None and fb.text:
                                            # Decode FieldsBlob to look for sequence XML filename UUID
                                            try:
                                                raw_bytes = bytes.fromhex(fb.text.strip())
                                                decoded_str = raw_bytes.decode("utf-16-le", errors="ignore")
                                                uuids = UUID_PATTERN.findall(decoded_str)
                                                if uuids:
                                                    # Map the discovered XML filename to the timeline name
                                                    mapping[uuids[0]] = name
                                            except Exception:
                                                pass
                    except Exception as e:
                        logger.warning(f"Error parsing MediaPool metadata folder {filepath}: {e}")
        return mapping

    def _parse_timeline(self, filepath: str, uuid: str, name: str) -> DRPTimeline:
        """
        Parses an individual timeline XML file into our typed DRPTimeline structure.
        """
        tree = read_xml(filepath)
        root = tree.getroot()

        tracks: List[DRPTrack] = []

        # Parse Video Tracks
        video_vec = root.find("VideoTrackVec")
        if video_vec is not None:
            for idx, track_elem in enumerate(video_vec.findall("Element")):
                ti_track = track_elem.find("Sm2TiTrack")
                if ti_track is not None:
                    track_id = ti_track.attrib.get("DbId", f"video_track_{idx}")
                    track_model = DRPTrack(track_id=track_id, track_index=idx, track_type="Video")
                    
                    items_elem = ti_track.find("Items")
                    if items_elem is not None:
                        for clip_elem in items_elem.findall("Element"):
                            clip_ti = clip_elem.find("Sm2TiVideoClip")
                            if clip_ti is not None:
                                clip_model = self._parse_clip(clip_ti)
                                track_model.clips.append(clip_model)
                    tracks.append(track_model)

        # Parse Audio Tracks
        audio_vec = root.find("AudioTrackVec")
        if audio_vec is not None:
            for idx, track_elem in enumerate(audio_vec.findall("Element")):
                ti_track = track_elem.find("Sm2TiTrack")
                if ti_track is not None:
                    track_id = ti_track.attrib.get("DbId", f"audio_track_{idx}")
                    track_model = DRPTrack(track_id=track_id, track_index=idx, track_type="Audio")
                    
                    items_elem = ti_track.find("Items")
                    if items_elem is not None:
                        for clip_elem in items_elem.findall("Element"):
                            clip_ti = clip_elem.find("Sm2TiAudioClip")
                            if clip_ti is not None:
                                clip_model = self._parse_clip(clip_ti)
                                track_model.clips.append(clip_model)
                    tracks.append(track_model)

        return DRPTimeline(uuid=uuid, name=name, file_path=filepath, tracks=tracks, xml_tree=tree)

    def _parse_clip(self, clip_elem: ET.Element) -> DRPClip:
        """
        Parses clip properties and effects from the XML element structure.
        """
        clip_id = clip_elem.attrib.get("DbId", "unknown_clip")
        
        name_elem = clip_elem.find("Name")
        clip_name = name_elem.text if name_elem is not None else "Unnamed Clip"

        media_path_elem = clip_elem.find("MediaFilePath")
        media_path = media_path_elem.text if media_path_elem is not None else None

        # Parse Edit page effects from <EffectFiltersBA>
        effects: List[DRPEffect] = []
        effects_elem = clip_elem.find("EffectFiltersBA")
        if effects_elem is not None and effects_elem.text:
            effects.append(DRPEffect.from_hex(effects_elem.text))

        # Check Fusion comp presence/size
        fusion_size = 0
        comp_elem = clip_elem.find("CompositionBA")
        if comp_elem is not None and comp_elem.text:
            fusion_size = len(comp_elem.text) // 2

        return DRPClip(
            clip_id=clip_id,
            name=clip_name,
            media_path=media_path,
            effects=effects,
            fusion_comp_size=fusion_size,
            xml_element=clip_elem
        )

    def _create_backup(self, filepath: str):
        """
        Generates a timestamped backup copy of the target file in a backups/ directory.
        """
        dir_name = os.path.dirname(filepath) or "."
        backup_dir = os.path.join(dir_name, "backups")
        
        if not os.path.exists(backup_dir):
            logger.info(f"Creating backup directory at: {backup_dir}")
            os.makedirs(backup_dir)

        base_name = os.path.basename(filepath)
        name_part, ext = os.path.splitext(base_name)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_filename = f"{name_part}_backup_{timestamp}{ext}"
        backup_path = os.path.join(backup_dir, backup_filename)

        logger.info(f"Generating safe project backup: {backup_path}")
        shutil.copy2(filepath, backup_path)
