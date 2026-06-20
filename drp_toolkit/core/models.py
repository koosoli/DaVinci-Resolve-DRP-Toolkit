import hashlib
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from typing import List, Optional

@dataclass
class DRPEffect:
    """
    Represents an effect filter payload from `<EffectFiltersBA>`.
    Since it contains opaque binary data, we model it by size, hash, and raw hex.
    """
    raw_hex: str
    size_bytes: int
    content_hash: str
    is_empty: bool

    @classmethod
    def from_hex(cls, hex_str: str) -> "DRPEffect":
        hex_str = hex_str.strip() if hex_str else ""
        size = len(hex_str) // 2
        content_hash = hashlib.md5(hex_str.encode('utf-8')).hexdigest() if hex_str else ""
        # An empty effect is either empty string or a very small default signature
        is_empty = len(hex_str) == 0
        return cls(raw_hex=hex_str, size_bytes=size, content_hash=content_hash, is_empty=is_empty)

@dataclass
class DRPClip:
    """
    Represents a video or audio clip in a timeline track.
    """
    clip_id: str
    name: str
    media_path: Optional[str] = None
    effects: List[DRPEffect] = field(default_factory=list)
    fusion_comp_size: int = 0
    # Keep reference to the raw XML element for direct in-place modifications
    xml_element: Optional[ET.Element] = None

@dataclass
class DRPTrack:
    """
    Represents an audio or video track in a timeline.
    """
    track_id: str
    track_index: int
    track_type: str  # "Video" or "Audio"
    clips: List[DRPClip] = field(default_factory=list)

@dataclass
class DRPTimeline:
    """
    Represents a parsed timeline XML from the SeqContainer directory.
    """
    uuid: str
    name: str
    file_path: str  # Path to the individual XML file
    tracks: List[DRPTrack] = field(default_factory=list)
    xml_tree: Optional[ET.ElementTree] = None

@dataclass
class DRPProject:
    """
    Represents a full parsed DRP project directory.
    """
    name: str
    extracted_path: str
    timelines: List[DRPTimeline] = field(default_factory=list)
