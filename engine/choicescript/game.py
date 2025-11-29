"""
Game controller for ChoiceScript.

Manages the overall game state, scene transitions, and provides
the main interface for running a ChoiceScript game.
"""

from pathlib import Path
from typing import Any, Callable, Dict, List, Optional
from dataclasses import dataclass, field

from .parser import Parser, SceneData, ChoiceOption
from .scene import Scene, StackFrame
from .exceptions import ChoiceScriptError


@dataclass
class GameState:
    """Represents the complete state of a game session."""
    current_scene: str
    line_num: int
    indent: int
    stats: Dict[str, Any]
    temps: Dict[str, Any]
    subscene_stack: List[StackFrame] = field(default_factory=list)
    current_scene_index: int = 0
    scene_list: List[str] = field(default_factory=list)
    
    def to_dict(self) -> dict:
        """Convert state to a JSON-serializable dictionary."""
        return {
            "current_scene": self.current_scene,
            "line_num": self.line_num,
            "indent": self.indent,
            "stats": self.stats,
            "temps": self.temps,
            "subscene_stack": [
                {
                    "scene_name": f.scene_name,
                    "line_num": f.line_num,
                    "indent": f.indent,
                    "temps": f.temps,
                }
                for f in self.subscene_stack
            ],
            "current_scene_index": self.current_scene_index,
            "scene_list": self.scene_list,
        }
    
    @classmethod
    def from_dict(cls, data: dict) -> "GameState":
        """Create a GameState from a dictionary."""
        subscene_stack = [
            StackFrame(
                scene_name=f["scene_name"],
                line_num=f["line_num"],
                indent=f["indent"],
                temps=f.get("temps", {}),
            )
            for f in data.get("subscene_stack", [])
        ]
        return cls(
            current_scene=data["current_scene"],
            line_num=data["line_num"],
            indent=data["indent"],
            stats=data["stats"],
            temps=data["temps"],
            subscene_stack=subscene_stack,
            current_scene_index=data.get("current_scene_index", 0),
            scene_list=data.get("scene_list", []),
        )


class Game:
    """
    Main game controller for ChoiceScript.
    
    This class manages:
    - Loading and parsing scenes
    - Scene transitions
    - Global game state
    - Saving and loading
    
    Example usage:
        game = Game("path/to/scenes")
        game.on_print = lambda text: print(text, end='')
        game.on_choice = lambda options: int(input("Choice: "))
        game.start()
    """
    
    def __init__(self, scenes_path: str | Path):
        """
        Initialize a new game.
        
        Args:
            scenes_path: Path to the directory containing scene files
        """
        self.scenes_path = Path(scenes_path)
        self.parser = Parser(self.scenes_path)
        
        # Game state
        self.stats: Dict[str, Any] = {}
        self.temps: Dict[str, Any] = {}
        self.scene_list: List[str] = []
        self.current_scene_index: int = 0
        self.current_scene: Optional[Scene] = None
        
        # Subscene stack for gosub_scene
        self.subscene_stack: List[StackFrame] = []
        
        # Page tracking for save/load
        self.page_start_scene: str = ""
        self.page_start_line: int = 0
        
        # Callbacks (set these before starting)
        self.on_print: Callable[[str], None] = lambda x: print(x, end='')
        self.on_choice: Callable[[List[ChoiceOption]], int] = None
        self.on_input_text: Callable[[str], str] = None
        self.on_input_number: Callable[[int, int], int] = None
        self.on_page_break: Callable[[str], None] = None
        self.on_game_end: Callable[[], None] = None
        
        # Debug mode
        self.debug_mode: bool = False
        
        # Title and metadata
        self.title: str = ""
        self.author: str = ""
        self.ifid: str = ""
        
        # Achievements
        self.achievements: Dict[str, dict] = {}  # codename -> {title, description, points, visible}
        self.earned_achievements: List[str] = []  # List of earned achievement codenames
        self.on_achieve: Callable[[str, dict], None] = None  # Callback when achievement earned
    
    def start(self) -> None:
        """
        Start the game from the beginning.
        
        This loads startup.txt, initializes variables, and begins execution.
        """
        # Parse startup for metadata and initial variables
        startup_data = self.parser.parse_startup()
        
        self.title = startup_data['title']
        self.author = startup_data['author']
        self.ifid = startup_data['ifid']
        self.scene_list = startup_data['scene_list']
        self.stats = dict(startup_data['variables'])
        self.achievements = startup_data.get('achievements', {})
        
        # Store title in stats for ${choice_title} access
        self.stats['choice_title'] = self.title
        self.stats['choice_author'] = self.author
        
        if self.debug_mode:
            print(f"Starting game: {self.title}")
            print(f"Scene list: {self.scene_list}")
            print(f"Initial variables: {self.stats}")
        
        # Start with the first scene
        if not self.scene_list:
            self.scene_list = ['startup']
        
        self.current_scene_index = 0
        
        # Initialize page tracking
        self.page_start_scene = self.scene_list[0]
        self.page_start_line = 0
        
        self._load_and_execute_scene(self.scene_list[0])
    
    def _load_and_execute_scene(self, scene_name: str, label: str = None, 
                                  line_num: int = None, indent: int = None) -> None:
        """
        Load a scene and begin execution.
        
        Args:
            scene_name: Name of the scene to load
            label: Optional label to start at
            line_num: Optional line number to start at (for loading saved state)
            indent: Optional indent level to start at (for loading saved state)
        """
        scene_data = self.parser.load_scene(scene_name)
        
        # Reset temps for new scene (unless returning from gosub or loading save)
        if not self.subscene_stack and line_num is None:
            self.temps = {'choice_reuse': 'allow'}
        
        self.current_scene = Scene(
            scene_data=scene_data,
            stats=self.stats,
            temps=self.temps,
            on_print=self.on_print,
            on_choice=self._handle_choice,
            on_input_text=self.on_input_text,
            on_input_number=self.on_input_number,
            on_page_break=self._handle_page_break,
            on_finish=self._handle_finish,
            on_goto_scene=self._handle_goto_scene,
            on_achieve=self._handle_achieve,
            debug_mode=self.debug_mode,
        )
        
        # Transfer gosub stack from game to scene
        self.current_scene.substack = list(self.subscene_stack)
        self.subscene_stack = []
        
        start_line = 0
        start_indent = 0
        
        # Priority: explicit line_num/indent > label > start of scene
        if line_num is not None:
            start_line = line_num
            start_indent = indent if indent is not None else 0
        elif label:
            if label not in scene_data.labels:
                raise ChoiceScriptError(f"Label '{label}' not found in scene '{scene_name}'")
            start_line = scene_data.labels[label]
            start_indent = self.current_scene.indent
        
        # Update page tracking for new scene
        self.page_start_scene = scene_name
        self.page_start_line = start_line
        
        self.current_scene.execute(start_line, start_indent)
    
    def _handle_choice(self, options: List[ChoiceOption]) -> int:
        """
        Handle a choice by delegating to the callback.
        
        Args:
            options: List of choice options
            
        Returns:
            Index of the selected option
        """
        if self.on_choice:
            return self.on_choice(options)
        
        # Default: select first option
        return 0
    
    def _handle_page_break(self, button_name: str) -> None:
        """
        Handle a page break.
        
        Args:
            button_name: Text for the continue button
        """
        if self.on_page_break:
            self.on_page_break(button_name)
            # Scene's cmd_page_break already updates page_start_line after this returns
    
    def _handle_finish(self, button_name: str) -> None:
        """
        Handle the end of a scene.
        
        Args:
            button_name: Text for the next chapter button
        """
        # Check for special markers
        if button_name == "__ENDING__":
            # Game is complete
            if self.on_game_end:
                self.on_game_end()
            return
        
        if button_name == "__RESTART__":
            self.restart()
            return
        
        # Show a page break with the custom button text before transitioning
        if self.on_page_break and button_name:
            self.on_page_break(button_name)
        
        # Check if returning from a gosub_scene
        if self.current_scene and self.current_scene.substack:
            frame = self.current_scene.substack.pop()
            if frame.scene_name != self.current_scene.name:
                # Return to a different scene
                self.temps = frame.temps
                self._load_and_execute_scene(frame.scene_name)
                return
        
        # Move to next scene in scene_list
        self.current_scene_index += 1
        
        if self.current_scene_index < len(self.scene_list):
            next_scene = self.scene_list[self.current_scene_index]
            
            if self.debug_mode:
                print(f"\n=== Next scene: {next_scene} ===\n")
            
            self._load_and_execute_scene(next_scene)
        else:
            # Game is complete
            if self.on_game_end:
                self.on_game_end()
    
    def _handle_achieve(self, codename: str) -> None:
        """
        Handle earning an achievement.
        
        Args:
            codename: The achievement codename
        """
        codename = codename.lower()
        
        # Check if achievement exists and not already earned
        if codename not in self.achievements:
            if self.debug_mode:
                print(f"  Warning: Unknown achievement '{codename}'")
            return
        
        if codename in self.earned_achievements:
            if self.debug_mode:
                print(f"  Achievement '{codename}' already earned")
            return
        
        # Earn the achievement
        self.earned_achievements.append(codename)
        achievement = self.achievements[codename]
        
        if self.debug_mode:
            print(f"  ACHIEVEMENT EARNED: {achievement['title']}")
        
        # Notify callback
        if self.on_achieve:
            self.on_achieve(codename, achievement)
    
    def _handle_goto_scene(self, scene_name: str, label: str = None) -> None:
        """
        Handle a goto_scene or gosub_scene command.
        
        Args:
            scene_name: Name of the scene to go to
            label: Optional label to jump to
        """
        # Check if this is the same scene
        if scene_name.lower() == self.current_scene.name.lower():
            # Same scene, just goto the label
            if label:
                self.current_scene.cmd_goto(label)
                self.current_scene.finished = False
                self.current_scene.execute(self.current_scene.line_num, self.current_scene.indent)
            return
        
        # Update scene index if the scene is in the list
        for i, s in enumerate(self.scene_list):
            if s.lower() == scene_name.lower():
                self.current_scene_index = i
                break
        
        # Transfer any subscene stack
        self.subscene_stack = self.current_scene.substack
        
        self._load_and_execute_scene(scene_name, label)
    
    def get_state(self) -> GameState:
        """
        Get the current game state for saving.
        
        Returns:
            GameState object representing current state
        """
        # Use Scene's page_start_line which is updated after choices and page breaks
        if self.current_scene:
            save_scene = self.current_scene.name
            save_line = self.current_scene.page_start_line
            save_indent = self.current_scene.page_start_indent
        else:
            save_scene = self.page_start_scene
            save_line = self.page_start_line
            save_indent = 0
        
        return GameState(
            current_scene=save_scene,
            line_num=save_line,
            indent=save_indent,
            stats=dict(self.stats),
            temps=dict(self.temps),
            subscene_stack=list(self.subscene_stack),
            current_scene_index=self.current_scene_index,
            scene_list=list(self.scene_list),
        )
    
    def load_state(self, state: GameState) -> None:
        """
        Load a previously saved game state.
        
        Args:
            state: GameState object to restore
        """
        self.stats = dict(state.stats)
        self.temps = dict(state.temps)
        self.subscene_stack = list(state.subscene_stack)
        self.scene_list = list(state.scene_list) if state.scene_list else self.scene_list
        self.current_scene_index = state.current_scene_index
        
        # Load and execute the scene from the saved position
        self._load_and_execute_scene(
            state.current_scene, 
            line_num=state.line_num, 
            indent=state.indent
        )
    
    def save_to_dict(self) -> dict:
        """
        Save the current game state to a dictionary.
        
        Returns:
            Dictionary that can be JSON serialized
        """
        state = self.get_state()
        return {
            "version": 1,
            "title": self.title,
            "ifid": self.ifid,
            "state": state.to_dict(),
            "earned_achievements": list(self.earned_achievements),
        }
    
    def load_from_dict(self, data: dict) -> None:
        """
        Load game state from a dictionary.
        
        Args:
            data: Dictionary from save_to_dict()
        """
        if data.get("version") != 1:
            raise ChoiceScriptError("Incompatible save file version")
        
        # Parse startup to get initial metadata (title, author, scene_list)
        startup_data = self.parser.parse_startup()
        self.title = startup_data['title']
        self.author = startup_data['author']
        self.ifid = startup_data['ifid']
        self.scene_list = startup_data['scene_list']  # Need scene_list before loading state
        self.achievements = startup_data.get('achievements', {})
        
        # Load earned achievements from save
        self.earned_achievements = list(data.get("earned_achievements", []))
        
        # Load the saved state
        state = GameState.from_dict(data["state"])
        self.load_state(state)
    
    def restart(self) -> None:
        """Restart the game from the beginning."""
        self.stats = {}
        self.temps = {}
        self.subscene_stack = []
        self.current_scene_index = 0
        self.current_scene = None
        self.start()


class ConsoleGame(Game):
    """
    A console-based implementation of the Game class.
    
    Provides simple text-based input/output for testing and CLI games.
    """
    
    def __init__(self, scenes_path: str | Path):
        super().__init__(scenes_path)
        
        # Set up console callbacks
        self.on_print = self._console_print
        self.on_choice = self._console_choice
        self.on_input_text = self._console_input_text
        self.on_input_number = self._console_input_number
        self.on_page_break = self._console_page_break
        self.on_game_end = self._console_game_end
    
    def _console_print(self, text: str) -> None:
        """Print text to console."""
        print(text, end='')
    
    def _console_choice(self, options: List[ChoiceOption]) -> int:
        """Present a choice to the user."""
        print("\n" + "=" * 40)
        for i, opt in enumerate(options, 1):
            print(f"  {i}. {opt.text}")
        print("=" * 40)
        
        while True:
            try:
                choice = input("\nEnter your choice (number): ").strip()
                idx = int(choice) - 1
                if 0 <= idx < len(options):
                    print()
                    return idx
                print(f"Please enter a number between 1 and {len(options)}")
            except ValueError:
                print("Please enter a valid number")
    
    def _console_input_text(self, var_name: str) -> str:
        """Get text input from user."""
        return input(f"Enter {var_name}: ").strip()
    
    def _console_input_number(self, min_val: int, max_val: int) -> int:
        """Get numeric input from user."""
        while True:
            try:
                value = int(input(f"Enter a number ({min_val}-{max_val}): "))
                if min_val <= value <= max_val:
                    return value
                print(f"Please enter a number between {min_val} and {max_val}")
            except ValueError:
                print("Please enter a valid number")
    
    def _console_page_break(self, button_name: str) -> None:
        """Handle a page break."""
        input(f"\n[{button_name}] Press Enter to continue...")
        print()
    
    def _console_game_end(self) -> None:
        """Handle game end."""
        print("\n" + "=" * 40)
        print("THE END")
        print("=" * 40)
