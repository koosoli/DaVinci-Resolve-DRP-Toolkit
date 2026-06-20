from drp_toolkit.core.plugin import DRPPlugin, PluginContext
from drp_toolkit.core.logger import get_logger

logger = get_logger()

class DowngradePlugin(DRPPlugin):
    """
    Studio-to-Free Downgrader. Identifies and clears common Resolve Studio-only configurations
    (like Studio-only effect signatures or Dolby Vision metadata) to allow import on Free.
    """
    @property
    def name(self) -> str:
        return "Studio-to-Free Downgrade"

    @property
    def description(self) -> str:
        return "Strips Studio-only attributes (e.g. Dolby Vision metadata placeholders) for Free compatibility."

    def run(self, context: PluginContext) -> bool:
        logger.info("Initializing Studio-to-Free Downgrade scan...")
        
        # In a real downgrade plugin, we strip specific fields like DolbyVision metadata or Studio ResolveFX effects.
        # Here we provide a working template that can strip DolbyVision tags from timelines if enabled in options.
        strip_dolby_vision = context.options.get("strip_dolby_vision", True)
        
        modified_timelines = 0
        
        from drp_toolkit.core.parser import strip_xml_tag_text
        
        for timeline in context.project.timelines:
            timeline_modified = False
            if strip_dolby_vision:
                # Strip DolbyVision from the timeline file directly on disk
                success = strip_xml_tag_text(timeline.file_path, "DolbyVision")
                if success:
                    logger.info(f"Stripped DolbyVision tags from timeline '{timeline.name}' on disk.")
                    timeline_modified = True
            
            if timeline_modified:
                modified_timelines += 1
                
        logger.info(f"Studio-to-Free Downgrade finished. Modified {modified_timelines} timeline(s).")
        context.results["modified_timelines_count"] = modified_timelines
        return True
