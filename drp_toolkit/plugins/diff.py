from typing import List, Dict, Optional
from drp_toolkit.core.plugin import DRPPlugin, PluginContext
from drp_toolkit.core.models import DRPProject, DRPTimeline, DRPTrack, DRPClip
from drp_toolkit.core.logger import get_logger

logger = get_logger()

class DiffPlugin(DRPPlugin):
    """
    Timeline Compare Engine. Performs a model-based structural comparison
    between two parsed DRP projects, detecting added/removed timelines,
    tracks, clips, media path changes, and effect differences.
    """
    @property
    def name(self) -> str:
        return "Timeline Compare"

    @property
    def description(self) -> str:
        return "Compares two DRP projects structurally (timelines, tracks, clips, effects)."

    def run(self, context: PluginContext) -> bool:
        logger.info("Starting DRP structural comparison...")
        
        other_project: Optional[DRPProject] = context.options.get("other_project")
        if not other_project:
            logger.error("No comparison project ('other_project') provided in options.")
            context.results["diff_report"] = ["Error: No comparison project was provided."]
            return False

        proj_a = context.project
        proj_b = other_project

        report: List[str] = []
        report.append(f"=== DRP DIFF REPORT ===")
        report.append(f"Project A (Base): {proj_a.name}")
        report.append(f"Project B (Comp): {proj_b.name}")
        report.append("")

        # Map timelines by UUID
        timelines_a: Dict[str, DRPTimeline] = {t.uuid: t for t in proj_a.timelines}
        timelines_b: Dict[str, DRPTimeline] = {t.uuid: t for t in proj_b.timelines}

        # Also map by name if UUIDs don't match (e.g., duplicated projects)
        names_a: Dict[str, DRPTimeline] = {t.name: t for t in proj_a.timelines}
        names_b: Dict[str, DRPTimeline] = {t.name: t for t in proj_b.timelines}

        # 1. Timeline Level Comparison
        all_uuids = set(timelines_a.keys()) | set(timelines_b.keys())
        matched_timelines: List[tuple] = []

        for uuid in all_uuids:
            t_a = timelines_a.get(uuid)
            t_b = timelines_b.get(uuid)
            
            if t_a and t_b:
                matched_timelines.append((t_a, t_b))
            elif t_a:
                # Check if we can match by name instead
                name_match = names_b.get(t_a.name)
                if name_match:
                    matched_timelines.append((t_a, name_match))
                else:
                    report.append(f"[-] Timeline '{t_a.name}' (UUID: {t_a.uuid[:8]}...) exists in Project A but is MISSING in Project B.")
            elif t_b:
                name_match = names_a.get(t_b.name)
                if not name_match:
                    report.append(f"[+] Timeline '{t_b.name}' (UUID: {t_b.uuid[:8]}...) is NEW in Project B.")

        # 2. Detailed matched timeline comparison
        for t_a, t_b in matched_timelines:
            t_header_written = False
            
            def log_timeline_diff(msg: str):
                nonlocal t_header_written
                if not t_header_written:
                    report.append(f"\n[Diff] Timeline '{t_a.name}':")
                    t_header_written = True
                report.append(f"  * {msg}")

            # Compare Tracks
            tracks_a = self._map_tracks(t_a.tracks)
            tracks_b = self._map_tracks(t_b.tracks)

            all_track_keys = set(tracks_a.keys()) | set(tracks_b.keys())
            for tk in sorted(all_track_keys):
                tr_a = tracks_a.get(tk)
                tr_b = tracks_b.get(tk)
                
                track_type, track_index = tk
                track_label = f"{track_type} Track {track_index + 1}"

                if tr_a and tr_b:
                    # Compare clips in tracks
                    self._compare_clips(tr_a.clips, tr_b.clips, track_label, log_timeline_diff)
                elif tr_a:
                    log_timeline_diff(f"Track '{track_label}' exists in A but is MISSING in B.")
                elif tr_b:
                    log_timeline_diff(f"Track '{track_label}' is NEW in B.")

        if len(report) == 4:
            report.append("[+] Projects are structurally identical.")

        context.results["diff_report"] = report
        for line in report:
            logger.info(line)

        return True

    def _map_tracks(self, tracks: List[DRPTrack]) -> Dict[tuple, DRPTrack]:
        # Key: (track_type, track_index)
        return {(t.track_type, t.track_index): t for t in tracks}

    def _compare_clips(self, clips_a: List[DRPClip], clips_b: List[DRPClip], track_label: str, log_callback):
        # We can map clips by name + index position in the track
        len_a, len_b = len(clips_a), len(clips_b)
        
        if len_a != len_b:
            log_callback(f"{track_label}: Clip count mismatch (A has {len_a} clips, B has {len_b} clips).")

        max_len = max(len_a, len_b)
        for i in range(max_len):
            if i < len_a and i < len_b:
                c_a = clips_a[i]
                c_b = clips_b[i]
                
                clip_label = f"Clip #{i+1} ('{c_a.name}')"
                
                # Check Name
                if c_a.name != c_b.name:
                    log_callback(f"{track_label}: Name mismatch at position {i+1} (A: '{c_a.name}', B: '{c_b.name}').")
                
                # Check Media Path
                if c_a.media_path != c_b.media_path:
                    log_callback(
                        f"{track_label} -> {clip_label}: Media path changed\n"
                        f"    Base: {c_a.media_path}\n"
                        f"    Comp: {c_b.media_path}"
                    )
                
                # Compare Effects
                effects_a = c_a.effects
                effects_b = c_b.effects
                
                # Simply compare size and hash
                eff_a_desc = [f"{e.size_bytes}b-{e.content_hash[:6]}" for e in effects_a if not e.is_empty]
                eff_b_desc = [f"{e.size_bytes}b-{e.content_hash[:6]}" for e in effects_b if not e.is_empty]
                
                if eff_a_desc != eff_b_desc:
                    log_callback(
                        f"{track_label} -> {clip_label}: Effects modified\n"
                        f"    Base: {', '.join(eff_a_desc) if eff_a_desc else 'None'}\n"
                        f"    Comp: {', '.join(eff_b_desc) if eff_b_desc else 'None'}"
                    )
                    
            elif i < len_a:
                log_callback(f"{track_label}: Clip '{clips_a[i].name}' at index {i+1} was REMOVED in B.")
            elif i < len_b:
                log_callback(f"{track_label}: Clip '{clips_b[i].name}' at index {i+1} was ADDED in B.")
