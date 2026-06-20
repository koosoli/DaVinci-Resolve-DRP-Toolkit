import re
import xml.etree.ElementTree as ET
from drp_toolkit.core.logger import get_logger

logger = get_logger()

# Placeholder string that replaces '::' inside XML tags to allow standard parsing
NS_PLACEHOLDER = "_DOUBLE_COLON_"

def sanitize_tag_content(tag_str: str) -> str:
    """
    Replaces all double colons '::' inside a tag string (e.g., '<ListMgt::LmVersionTable>')
    with the NS_PLACEHOLDER.
    """
    # Replace '::' only if it's not a value. Inside <...>, we want to replace colons in tag name and attribute names.
    # To keep it simple and robust, we replace '::' in the tag name portion, and also attribute names.
    return tag_str.replace("::", NS_PLACEHOLDER)

def sanitize_xml_string(xml_str: str) -> str:
    """
    Finds all XML tag boundaries (<...>) and replaces '::' inside them with NS_PLACEHOLDER.
    """
    # Pattern matching any <...> XML tag
    tag_pattern = re.compile(r'(<[^>]+>)')
    
    def replace_tag(match):
        return sanitize_tag_content(match.group(1))
        
    return tag_pattern.sub(replace_tag, xml_str)

def desanitize_xml_string(xml_str: str) -> str:
    """
    Finds all XML tags (<...>) and restores the original '::' in place of NS_PLACEHOLDER.
    """
    tag_pattern = re.compile(r'(<[^>]+>)')
    
    def restore_tag(match):
        return match.group(1).replace(NS_PLACEHOLDER, "::")
        
    return tag_pattern.sub(restore_tag, xml_str)

def read_xml(file_path: str) -> ET.ElementTree:
    """
    Reads an XML file, sanitizes non-standard namespaces, and returns a standard ElementTree.
    """
    logger.debug(f"Reading and sanitizing XML: {file_path}")
    with open(file_path, "r", encoding="utf-8") as f:
        content = f.read()
    
    sanitized_content = sanitize_xml_string(content)
    
    # Parse the sanitized content
    try:
        # Use XMLParser with custom target or just parse string
        root = ET.fromstring(sanitized_content)
        return ET.ElementTree(root)
    except ET.ParseError as e:
        logger.error(f"XML parse error in {file_path}: {e}")
        # Log a snippet around the error to aid debugging
        lines = sanitized_content.splitlines()
        if hasattr(e, 'position'):
            line_no, col = e.position
            start = max(0, line_no - 3)
            end = min(len(lines), line_no + 3)
            snippet = "\n".join(f"{i+1:4d}: {lines[i]}" for i in range(start, end))
            logger.error(f"Error context (lines {start+1}-{end}):\n{snippet}")
        raise

def write_xml(tree: ET.ElementTree, file_path: str):
    """
    Writes an ElementTree back to disk, restoring the original '::' namespace representations.
    """
    logger.debug(f"Writing and desanitizing XML: {file_path}")
    
    # Serialize the XML tree to a string
    # We use utf-8 encoding and XML declaration
    xml_bytes = ET.tostring(tree.getroot(), encoding="utf-8", xml_declaration=True)
    xml_str = xml_bytes.decode("utf-8")
    
    # Desanitize the XML string back to Resolve's proprietary format
    desanitized_content = desanitize_xml_string(xml_str)
    
    # Write to file
    with open(file_path, "w", encoding="utf-8") as f:
        f.write(desanitized_content)

def strip_clip_effects_text(file_path: str, clip_id: str, track_type: str) -> bool:
    """
    Reads the XML file, finds the specific clip block by clip_id,
    and replaces its <EffectFiltersBA>...</EffectFiltersBA> with <EffectFiltersBA/>
    directly in the text content to preserve comments and formatting.
    """
    import re
    
    try:
        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            content = f.read()

        tag_name = "Sm2TiVideoClip" if track_type == "Video" else "Sm2TiAudioClip"
        
        # Match the tag and account for possible namespaces like ListMgt::Sm2TiVideoClip
        pattern = rf'(<[\w:]*?{tag_name}\b[^>]*?DbId\s*=\s*["\']{clip_id}["\'].*?>)(.*?)(</[\w:]*?{tag_name}>)'
        match = re.search(pattern, content, re.DOTALL)
        
        if match:
            start_tag, clip_body, end_tag = match.groups()
            
            effect_pattern = r'(<EffectFiltersBA\b[^>]*?>)(.*?)(</EffectFiltersBA>)'
            effect_match = re.search(effect_pattern, clip_body, re.DOTALL)
            
            if effect_match:
                new_clip_body = re.sub(effect_pattern, r'<EffectFiltersBA/>', clip_body, flags=re.DOTALL)
                
                old_clip_block = start_tag + clip_body + end_tag
                new_clip_block = start_tag + new_clip_body + end_tag
                
                new_content = content.replace(old_clip_block, new_clip_block)
                
                with open(file_path, "w", encoding="utf-8") as f:
                    f.write(new_content)
                return True
    except Exception as e:
        logger.error(f"Error executing text-based clip effect strip: {e}")
    return False

def strip_xml_tag_text(file_path: str, tag_pattern_str: str) -> bool:
    """
    Reads the file, removes all occurrences of any tags matching tag_pattern_str
    (e.g., tags containing 'DolbyVision') by replacing them with empty/cleared tags,
    and writes it back.
    """
    import re
    
    try:
        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            content = f.read()

        pattern = rf'(<([\w:]*?{tag_pattern_str}[\w:]*?)\b[^>]*?>)(.*?)(</\2>)'
        matches = re.findall(pattern, content, re.DOTALL)
        
        new_content = content
        modified = False
        
        if matches:
            for start_tag, full_tag_name, body, end_tag in matches:
                old_tag = start_tag + body + end_tag
                new_tag = f"<{full_tag_name}/>"
                new_content = new_content.replace(old_tag, new_tag)
                modified = True
                
        if modified:
            with open(file_path, "w", encoding="utf-8") as f:
                f.write(new_content)
            return True
    except Exception as e:
        logger.error(f"Error executing text-based tag strip: {e}")
    return False
