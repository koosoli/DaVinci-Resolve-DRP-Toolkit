from drp_toolkit.core.plugin import DRPPlugin, PluginContext
from drp_toolkit.core.logger import get_logger

logger = get_logger()

class RescuePlugin(DRPPlugin):
    """
    Safe-Mode Rescue Plugin. Detects heavy or corrupt Edit page effect blobs
    and replaces them with empty filters, repairing DRP load crashes.
    """
    @property
    def name(self) -> str:
        return "Safe-Mode Rescue"

    @property
    def description(self) -> str:
        return "Strips corrupt or excessively large ResolveFX effect blobs from clips."

    def run(self, context: PluginContext) -> bool:
        mode = context.options.get("mode", "large")  # "all" or "large"
        threshold = context.options.get("threshold", 100)  # bytes threshold for "large" mode
        
        logger.info(f"Starting Safe-Mode Rescue in '{mode}' mode (threshold: {threshold} bytes)...")
        
        modified_files_count = 0
        modified_clips_count = 0
        
        from drp_toolkit.core.parser import strip_clip_effects_text
        
        for timeline in context.project.timelines:
            timeline_modified = False
            for track in timeline.tracks:
                for clip in track.clips:
                    # Check if clip has any non-empty effects
                    for effect in clip.effects:
                        if not effect.is_empty:
                            should_strip = False
                            if mode == "all":
                                should_strip = True
                            elif mode == "large" and effect.size_bytes > threshold:
                                should_strip = True
                                
                            if should_strip:
                                logger.info(
                                    f"Stripping heavy effect from Clip: '{clip.name}' "
                                    f"on Track: '{track.track_type} {track.track_index + 1}' "
                                    f"in Timeline: '{timeline.name}' (Size: {effect.size_bytes} bytes)"
                                )
                                
                                success = strip_clip_effects_text(
                                    timeline.file_path, 
                                    clip.clip_id, 
                                    track.track_type
                                )
                                if success:
                                    effect.is_empty = True
                                    effect.raw_hex = ""
                                    effect.size_bytes = 0
                                    effect.content_hash = ""
                                    timeline_modified = True
                                    modified_clips_count += 1
                                else:
                                    logger.warning(f"Could not strip effect from '{clip.name}' in file.")
            
            if timeline_modified:
                modified_files_count += 1

        logger.info(
            f"Safe-Mode Rescue completed. Stripped {modified_clips_count} effect(s) "
            f"across {modified_files_count} timeline(s)."
        )
        
        # Save results in the context so the GUI or other modules can read summary stats
        context.results["stripped_clips_count"] = modified_clips_count
        context.results["stripped_timelines_count"] = modified_files_count
        
        return True
