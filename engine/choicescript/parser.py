"""
Parser for ChoiceScript scene files.

Handles loading scene files, parsing labels, and managing scene structure.
"""

import re
from pathlib import Path
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field


@dataclass
class ChoiceOption:
    """Represents a single choice option."""
    text: str
    line: int
    end_line: int = 0
    condition: str = None
    selectable_if: str = None
    reuse: str = "allow"  # "allow", "hide", or "disable"
    suboptions: List['ChoiceOption'] = field(default_factory=list)


@dataclass
class SceneData:
    """Parsed scene data."""
    name: str
    lines: List[str]
    labels: Dict[str, int]
    
    @classmethod
    def from_file(cls, filepath: Path) -> 'SceneData':
        """Load a scene from a file."""
        name = filepath.stem
        
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()
        
        return cls.from_string(content, name)
    
    @classmethod
    def from_string(cls, content: str, name: str = "scene") -> 'SceneData':
        """Parse scene data from a string."""
        # Normalize line endings and split
        content = content.replace('\r\n', '\n').replace('\r', '\n')
        lines = content.split('\n')
        
        # Remove BOM if present
        if lines and lines[0].startswith('\ufeff'):
            lines[0] = lines[0][1:]
        
        # Parse labels
        labels = {}
        for i, line in enumerate(lines):
            match = re.match(r'\s*\*label\s+(\S+)', line, re.IGNORECASE)
            if match:
                label_name = match.group(1).lower()
                if label_name in labels:
                    raise ValueError(f"Duplicate label '{label_name}' on line {i + 1}")
                labels[label_name] = i
        
        return cls(name=name, lines=lines, labels=labels)


class Parser:
    """
    Parser for ChoiceScript files.
    
    Handles:
    - Loading and parsing scene files
    - Parsing startup.txt for game metadata
    - Managing scene lists
    """
    
    def __init__(self, scenes_path: Path):
        """
        Initialize the parser.
        
        Args:
            scenes_path: Path to the scenes directory
        """
        self.scenes_path = Path(scenes_path)
        self.scenes: Dict[str, SceneData] = {}
    
    def load_scene(self, name: str) -> SceneData:
        """
        Load a scene by name.
        
        Args:
            name: Name of the scene (without .txt extension)
            
        Returns:
            SceneData object for the scene
        """
        if name in self.scenes:
            return self.scenes[name]
        
        filepath = self.scenes_path / f"{name}.txt"
        if not filepath.exists():
            raise FileNotFoundError(f"Scene file not found: {filepath}")
        
        scene = SceneData.from_file(filepath)
        self.scenes[name] = scene
        return scene
    
    def parse_startup(self) -> Dict[str, Any]:
        """
        Parse the startup.txt file for game metadata.
        
        Returns:
            Dictionary containing:
            - title: Game title
            - author: Game author
            - ifid: Game IFID (Interactive Fiction ID)
            - scene_list: List of scene names
            - variables: Dict of initial variable values
        """
        scene = self.load_scene('startup')
        
        result = {
            'title': '',
            'author': '',
            'ifid': '',
            'description': '',
            'short_description': '',
            'scene_list': [],
            'variables': {},
            'achievements': {},  # codename -> {title, description, points, visible}
        }
        
        in_scene_list = False
        scene_list_indent = 0
        current_achievement = None  # Track current achievement being parsed
        
        for i, line in enumerate(scene.lines):
            stripped = line.strip()
            
            # Skip empty lines and comments
            if not stripped or stripped.startswith('*comment'):
                continue
            
            # Check for commands
            cmd_match = re.match(r'\*(\w+)\s*(.*)', stripped)
            if cmd_match:
                cmd = cmd_match.group(1).lower()
                data = cmd_match.group(2).strip()
                
                if cmd == 'title':
                    result['title'] = data
                    in_scene_list = False
                
                elif cmd == 'author':
                    result['author'] = data
                    in_scene_list = False
                
                elif cmd == 'ifid':
                    result['ifid'] = data
                    in_scene_list = False
                
                elif cmd == 'description':
                    result['description'] = data
                    in_scene_list = False
                
                elif cmd == 'short_description':
                    result['short_description'] = data
                    in_scene_list = False
                
                elif cmd == 'scene_list':
                    in_scene_list = True
                    # Get the indentation of the next non-empty line
                    for j in range(i + 1, len(scene.lines)):
                        if scene.lines[j].strip():
                            scene_list_indent = self.get_indent(scene.lines[j])
                            break
                
                elif cmd == 'create':
                    var_match = re.match(r'(\w+)\s+(.*)', data)
                    if var_match:
                        var_name = var_match.group(1).lower()
                        var_value = self._parse_value(var_match.group(2).strip())
                        result['variables'][var_name] = var_value
                    in_scene_list = False
                    current_achievement = None
                
                elif cmd == 'achievement':
                    # Parse: codename visible|hidden points Title
                    # e.g., *achievement escaped_dungeon visible 10 Free at Last
                    ach_match = re.match(r'(\w+)\s+(visible|hidden)\s+(\d+)\s+(.+)', data, re.IGNORECASE)
                    if ach_match:
                        codename = ach_match.group(1).lower()
                        visible = ach_match.group(2).lower() == 'visible'
                        points = int(ach_match.group(3))
                        title = ach_match.group(4).strip()
                        result['achievements'][codename] = {
                            'title': title,
                            'description': '',  # Will be set from next indented line
                            'points': points,
                            'visible': visible,
                        }
                        current_achievement = codename
                    in_scene_list = False
                
                else:
                    in_scene_list = False
                    current_achievement = None
            
            elif in_scene_list:
                # Check if we're still in the scene list (based on indentation)
                current_indent = self.get_indent(line)
                if current_indent >= scene_list_indent and stripped:
                    result['scene_list'].append(stripped)
            
            elif current_achievement and stripped:
                # This is the description line for an achievement
                result['achievements'][current_achievement]['description'] = stripped
                current_achievement = None
        
        return result
    
    def get_indent(self, line: str) -> int:
        """Get the indentation level of a line."""
        if not line:
            return 0
        match = re.match(r'^(\s*)', line)
        return len(match.group(1)) if match else 0
    
    def _parse_value(self, value_str: str) -> Any:
        """Parse a value string into its appropriate type."""
        value_str = value_str.strip()
        
        # Boolean
        if value_str.lower() == 'true':
            return True
        if value_str.lower() == 'false':
            return False
        
        # Quoted string
        if value_str.startswith('"') and value_str.endswith('"'):
            return value_str[1:-1]
        
        # Number
        try:
            if '.' in value_str:
                return float(value_str)
            return int(value_str)
        except ValueError:
            pass
        
        # Unquoted string (shouldn't happen in valid ChoiceScript)
        return value_str


def get_indent(line: str) -> int:
    """Get the indentation level of a line (number of leading spaces/tabs)."""
    if not line:
        return 0
    match = re.match(r'^(\s*)', line)
    return len(match.group(1)) if match else 0
