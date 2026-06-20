from abc import ABC, abstractmethod
from typing import Dict, Any, Optional
from drp_toolkit.core.models import DRPProject

class PluginContext:
    """
    Shared execution context containing the parsed DRP model and configuration options.
    """
    def __init__(self, project: DRPProject, options: Optional[Dict[str, Any]] = None):
        self.project: DRPProject = project
        self.options: Dict[str, Any] = options if options is not None else {}
        self.results: Dict[str, Any] = {}

class DRPPlugin(ABC):
    """
    Abstract base class for all DRP Toolkit plugins.
    """
    @property
    @abstractmethod
    def name(self) -> str:
        """The human-readable name of the plugin."""
        pass

    @property
    @abstractmethod
    def description(self) -> str:
        """A brief description of what the plugin does."""
        pass

    @abstractmethod
    def run(self, context: PluginContext) -> bool:
        """
        Executes the plugin logic.
        Returns True if successful, False otherwise.
        """
        pass
