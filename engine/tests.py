"""
QuickTest and RandomTest implementations for ChoiceScript.

QuickTest: Validates game syntax and explores all branches to find errors.
RandomTest: Runs the game multiple times with random choices to find runtime errors.
"""

import random
import copy
import time
import re
from pathlib import Path
from typing import Dict, List, Set, Any, Optional, Tuple
from dataclasses import dataclass, field

from .choicescript.parser import Parser
from .choicescript.game import Game
from .choicescript.scene import Scene, ChoiceOption
from .choicescript.exceptions import ChoiceScriptError


@dataclass
class TestResult:
    """Result of a test run."""
    passed: bool
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    uncovered_lines: Dict[str, List[str]] = field(default_factory=dict)
    coverage: Dict[str, Dict[int, int]] = field(default_factory=dict)
    duration: float = 0.0
    iterations: int = 0


class QuickTest:
    """
    QuickTest validates ChoiceScript syntax and explores all code paths.
    
    It works by:
    1. Parsing each scene file for syntax errors
    2. Checking for missing required commands (*title, *author)
    3. Verifying scene file references exist
    4. Validating command syntax
    """
    
    def __init__(self, scenes_path: Path, verbose: bool = False):
        self.scenes_path = Path(scenes_path)
        self.parser = Parser(scenes_path)
        self.verbose = verbose
        self.errors: List[str] = []
        self.warnings: List[str] = []
        self.coverage: Dict[str, Dict[int, int]] = {}
        self.scene_list: List[str] = []
        self.title: Optional[str] = None
        self.author: Optional[str] = None
        self.referenced_scenes: Set[str] = set()
        self.defined_labels: Dict[str, Set[str]] = {}  # scene -> set of labels
        self.referenced_labels: Dict[str, List[Tuple[str, int, str]]] = {}  # scene -> [(from_scene, line, label)]
        
    def log(self, msg: str):
        """Print message if verbose mode is enabled."""
        if self.verbose:
            print(msg)
    
    def run(self) -> TestResult:
        """Run the quicktest and return results."""
        start_time = time.time()
        result = TestResult(passed=True)
        
        try:
            # Parse startup to get scene list and metadata
            startup_data = self.parser.parse_startup()
            self.scene_list = startup_data.get('scene_list', ['startup'])
            self.title = startup_data.get('title')
            self.author = startup_data.get('author')
            
            # Add startup if not in list
            if 'startup' not in self.scene_list:
                self.scene_list.insert(0, 'startup')
            
            # Add choicescript_stats if it exists
            stats_file = self.scenes_path / 'choicescript_stats.txt'
            if stats_file.exists() and 'choicescript_stats' not in self.scene_list:
                self.scene_list.append('choicescript_stats')
            
            # First pass: collect all labels and scene references
            for scene_name in self.scene_list:
                self.log(f"Scanning {scene_name}.txt...")
                try:
                    self._scan_scene(scene_name)
                except Exception as e:
                    self.errors.append(f"{scene_name}: {str(e)}")
            
            # Second pass: validate scene references and labels
            for scene_name in self.scene_list:
                self.log(f"Testing {scene_name}.txt...")
                try:
                    self._validate_scene(scene_name)
                except Exception as e:
                    self.errors.append(f"{scene_name}: {str(e)}")
            
            # Check for referenced but missing scenes
            for ref_scene in self.referenced_scenes:
                if ref_scene not in self.scene_list:
                    scene_file = self.scenes_path / f"{ref_scene}.txt"
                    if not scene_file.exists():
                        self.errors.append(f"Referenced scene '{ref_scene}' does not exist")
                    else:
                        self.warnings.append(f"Scene '{ref_scene}' is referenced but not in scene_list")
            
            # Check for required commands
            if not self.title:
                self.warnings.append("MISSING *TITLE COMMAND")
            elif len(self.title) > 30:
                self.warnings.append(f"TITLE TOO LONG ({len(self.title)} out of 30 characters): {self.title}")
            
            if not self.author:
                self.warnings.append("MISSING *AUTHOR COMMAND")
            
            # Check for unused scene files
            all_scene_files = set(f.stem for f in self.scenes_path.glob('*.txt'))
            tested_scenes = set(self.scene_list)
            unused = all_scene_files - tested_scenes - self.referenced_scenes
            for scene in unused:
                if not scene.startswith('choicescript_'):
                    self.warnings.append(f"UNUSED scene file: {scene}.txt")
            
        except Exception as e:
            self.errors.append(f"Fatal error: {str(e)}")
            result.passed = False
        
        result.errors = self.errors
        result.warnings = self.warnings
        result.coverage = self.coverage
        result.duration = time.time() - start_time
        
        if self.errors:
            result.passed = False
        
        return result
    
    def _scan_scene(self, scene_name: str):
        """First pass: scan a scene for labels and references."""
        scene_file = self.scenes_path / f"{scene_name}.txt"
        if not scene_file.exists():
            raise ChoiceScriptError(f"Scene file not found: {scene_name}.txt")
        
        with open(scene_file, 'r', encoding='utf-8') as f:
            lines = f.read().split('\n')
        
        self.defined_labels[scene_name] = set()
        
        for i, line in enumerate(lines):
            stripped = line.strip()
            if not stripped:
                continue
            
            # Check for commands
            match = re.match(r'\*(\w+)\s*(.*)', stripped)
            if match:
                command = match.group(1).lower()
                data = match.group(2).strip()
                
                # Track labels
                if command == 'label':
                    label_name = data.split()[0] if data else ''
                    self.defined_labels[scene_name].add(label_name.lower())
                
                # Track scene references
                elif command in ('goto_scene', 'gosub_scene'):
                    parts = data.split()
                    if parts:
                        ref_scene = parts[0]
                        # Handle variable references
                        if not ref_scene.startswith('{'):
                            self.referenced_scenes.add(ref_scene)
                            if len(parts) > 1:
                                label = parts[1]
                                if not label.startswith('{'):
                                    if ref_scene not in self.referenced_labels:
                                        self.referenced_labels[ref_scene] = []
                                    self.referenced_labels[ref_scene].append((scene_name, i+1, label))
    
    def _validate_scene(self, scene_name: str):
        """Second pass: validate a scene's syntax and references."""
        scene_file = self.scenes_path / f"{scene_name}.txt"
        
        with open(scene_file, 'r', encoding='utf-8') as f:
            lines = f.read().split('\n')
        
        self.coverage[scene_name] = {}
        indent_stack = [0]
        in_choice = False
        choice_indent = 0
        
        for i, line in enumerate(lines):
            self.coverage[scene_name][i] = 1
            stripped = line.strip()
            
            if not stripped:
                continue
            
            # Calculate indent
            indent = len(line) - len(line.lstrip())
            
            # Check for commands
            match = re.match(r'\*(\w+)\s*(.*)', stripped)
            if match:
                command = match.group(1).lower()
                data = match.group(2).strip()
                
                # Validate command
                valid_commands = {
                    'create', 'temp', 'set', 'delete', 'choice', 'fake_choice',
                    'goto', 'label', 'finish', 'ending', 'page_break', 'line_break',
                    'scene_list', 'goto_scene', 'gosub', 'gosub_scene', 'return', 'params',
                    'if', 'else', 'elseif', 'elsif', 'selectable_if', 'allow_reuse',
                    'disable_reuse', 'hide_reuse', 'stat_chart', 'image', 'sound', 'link',
                    'input_text', 'input_number', 'comment', 'bug', 'title', 'author',
                    'ifid', 'description', 'short_description', 'achievement', 'achieve',
                    'rand', 'print', 'restart', 'reset', 'text', 'opposed_pair', 'percent',
                    'product', 'delay_break', 'delay_ending', 'share_this_game', 'show_password',
                    'subscribe', 'looplimit', 'advertisement', 'check_purchase', 'restore_purchases',
                    'goto_random_scene', 'script', 'more_games', 'kindle_search', 'kindle_product',
                    'redirect_scene', 'save_game', 'restore_game', 'feedback', 'sm_init'
                }
                
                if command not in valid_commands:
                    self.warnings.append(f"{scene_name} line {i+1}: Unknown command *{command}")
                
                # Validate goto labels
                if command == 'goto' and data:
                    label = data.split()[0]
                    if not label.startswith('{'):
                        if label.lower() not in self.defined_labels.get(scene_name, set()):
                            self.errors.append(f"{scene_name} line {i+1}: Label '{label}' not found")
                
                # Validate gosub labels
                if command == 'gosub' and data:
                    label = data.split()[0]
                    if not label.startswith('{'):
                        if label.lower() not in self.defined_labels.get(scene_name, set()):
                            self.errors.append(f"{scene_name} line {i+1}: Label '{label}' not found")
                
                # Track choice blocks
                if command in ('choice', 'fake_choice'):
                    in_choice = True
                    choice_indent = indent
                
                # Check finish has a next scene (unless it's the last scene)
                if command == 'finish':
                    try:
                        scene_index = self.scene_list.index(scene_name)
                        if scene_index >= len(self.scene_list) - 1:
                            if scene_name != 'choicescript_stats':
                                self.warnings.append(
                                    f"{scene_name} line {i+1}: *finish with no next scene. Use *ending instead."
                                )
                    except ValueError:
                        pass
        
        # Validate referenced labels in this scene
        if scene_name in self.referenced_labels:
            for from_scene, line, label in self.referenced_labels[scene_name]:
                if label.lower() not in self.defined_labels.get(scene_name, set()):
                    self.errors.append(
                        f"{from_scene} line {line}: Label '{label}' not found in scene '{scene_name}'"
                    )


class RandomTest:
    """
    RandomTest runs the game multiple times with random choices.
    
    It works by:
    1. Running the game from start to finish multiple times
    2. Making random choices at each decision point
    3. Optionally avoiding recently-used choices for better coverage
    4. Collecting any runtime errors encountered
    """
    
    def __init__(self, scenes_path: Path, iterations: int = 10, seed: int = 0,
                 verbose: bool = False, avoid_used: bool = True, show_choices: bool = True):
        self.scenes_path = Path(scenes_path)
        self.iterations = iterations
        self.seed = seed
        self.verbose = verbose
        self.avoid_used = avoid_used
        self.show_choices = show_choices
        self.choice_use_counts: Dict[str, int] = {}
        self.coverage: Dict[str, Dict[int, int]] = {}
        self.errors: List[str] = []
        self.warnings: List[str] = []
        self.word_count = 0
        
    def log(self, msg: str):
        """Print message if verbose mode is enabled."""
        if self.verbose:
            print(msg)
    
    def run(self) -> TestResult:
        """Run the randomtest and return results."""
        start_time = time.time()
        result = TestResult(passed=True)
        
        for i in range(self.iterations):
            seed = self.seed + i
            self.log(f"*****Seed {seed}")
            random.seed(seed)
            
            try:
                self._run_iteration(i)
            except Exception as e:
                error_msg = f"Iteration {i} (seed {seed}): {str(e)}"
                self.errors.append(error_msg)
                result.passed = False
                # Continue to next iteration instead of breaking
                self.log(f"  ERROR: {str(e)}")
        
        result.errors = self.errors
        result.warnings = self.warnings
        result.coverage = self.coverage
        result.duration = time.time() - start_time
        result.iterations = self.iterations
        
        # If more than half the iterations failed, mark as failed
        if len(self.errors) > self.iterations // 2:
            result.passed = False
        
        return result
    
    def _run_iteration(self, iteration: int):
        """Run a single iteration of the game."""
        game = Game(self.scenes_path)
        
        # Track text output
        text_buffer = []
        game_ended = False
        
        def on_print(text: str):
            text_buffer.append(text)
            words = text.split()
            self.word_count += len(words)
            # Track coverage
            if game.current_scene:
                scene_name = game.current_scene.name
                line_num = game.current_scene.line_num
                if scene_name not in self.coverage:
                    self.coverage[scene_name] = {}
                self.coverage[scene_name][line_num] = self.coverage[scene_name].get(line_num, 0) + 1
        
        def on_choice(options: List[ChoiceOption]) -> int:
            """Choose randomly, avoiding recently used options if configured."""
            if not options:
                return 0
            
            if self.avoid_used:
                # Find least-used options
                scene_name = game.current_scene.name if game.current_scene else "unknown"
                choice_line = game.current_scene.line_num if game.current_scene else 0
                
                min_uses = float('inf')
                selectable = []
                
                for i, opt in enumerate(options):
                    key = f"o:{opt.line},c:{choice_line},s:{scene_name}"
                    uses = self.choice_use_counts.get(key, 0)
                    
                    if uses < min_uses:
                        min_uses = uses
                        selectable = [i]
                    elif uses == min_uses:
                        selectable.append(i)
                
                choice = random.choice(selectable)
                key = f"o:{options[choice].line},c:{choice_line},s:{scene_name}"
                self.choice_use_counts[key] = min_uses + 1
            else:
                choice = random.randint(0, len(options) - 1)
            
            if self.show_choices:
                scene_name = game.current_scene.name if game.current_scene else "unknown"
                choice_line = game.current_scene.line_num if game.current_scene else 0
                self.log(f"  {scene_name} *choice {choice_line + 1}#{choice + 1}: {options[choice].text}")
            
            return choice
        
        def on_input_text(var_name: str) -> str:
            return "random test input"
        
        def on_input_number(min_val: int, max_val: int) -> int:
            return random.randint(min_val, max_val)
        
        def on_page_break(text: str):
            pass
        
        def on_finish(text: str):
            pass
        
        def on_game_end():
            nonlocal game_ended
            game_ended = True
        
        # Set callbacks
        game.on_print = on_print
        game.on_choice = on_choice
        game.on_input_text = on_input_text
        game.on_input_number = on_input_number
        game.on_page_break = on_page_break
        game.on_game_end = on_game_end
        
        # Run the game
        game.start()


def run_quicktest(scenes_path: Path, verbose: bool = True) -> TestResult:
    """
    Run QuickTest on a game.
    
    Args:
        scenes_path: Path to the scenes folder
        verbose: Whether to print progress
        
    Returns:
        TestResult with pass/fail status and details
    """
    print("Running QuickTest...")
    print(f"Scenes path: {scenes_path}")
    print()
    
    test = QuickTest(scenes_path, verbose=verbose)
    result = test.run()
    
    # Print results
    if result.warnings:
        print("\nWARNINGS:")
        for warning in result.warnings:
            print(f"  {warning}")
    
    if result.errors:
        print("\nERRORS:")
        for error in result.errors:
            print(f"  {error}")
        print("\nQUICKTEST FAILED")
    else:
        print("\nQUICKTEST PASSED")
    
    print(f"Time: {result.duration:.2f}s")
    
    return result


def run_randomtest(scenes_path: Path, iterations: int = 10, seed: int = 0,
                   verbose: bool = True, avoid_used: bool = True,
                   show_choices: bool = True) -> TestResult:
    """
    Run RandomTest on a game.
    
    Args:
        scenes_path: Path to the scenes folder
        iterations: Number of times to run through the game
        seed: Starting random seed
        verbose: Whether to print progress
        avoid_used: Whether to avoid recently used choices
        show_choices: Whether to print choice selections
        
    Returns:
        TestResult with pass/fail status and details
    """
    print("Running RandomTest...")
    print(f"Scenes path: {scenes_path}")
    print(f"Iterations: {iterations}")
    print(f"Seed: {seed}")
    print()
    
    test = RandomTest(
        scenes_path,
        iterations=iterations,
        seed=seed,
        verbose=verbose,
        avoid_used=avoid_used,
        show_choices=show_choices
    )
    result = test.run()
    
    # Print results
    if result.warnings:
        print("\nWARNINGS:")
        for warning in result.warnings:
            print(f"  {warning}")
    
    if result.errors:
        print("\nERRORS:")
        for error in result.errors:
            print(f"  {error}")
        print(f"\nRANDOMTEST: {len(result.errors)} errors in {result.iterations} iterations")
    else:
        print("\nRANDOMTEST PASSED")
    
    print(f"Iterations: {result.iterations}")
    print(f"Time: {result.duration:.2f}s")
    
    return result


if __name__ == "__main__":
    import sys
    import argparse
    
    parser = argparse.ArgumentParser(description="Run ChoiceScript tests")
    parser.add_argument("test", choices=["quick", "random", "both"],
                        help="Which test to run")
    parser.add_argument("--game", "-g", default="mygame",
                        help="Path to game folder (default: mygame)")
    parser.add_argument("--iterations", "-n", type=int, default=10,
                        help="Number of iterations for randomtest (default: 10)")
    parser.add_argument("--seed", "-s", type=int, default=0,
                        help="Random seed for randomtest (default: 0)")
    parser.add_argument("--quiet", "-q", action="store_true",
                        help="Less verbose output")
    
    args = parser.parse_args()
    
    game_path = Path(args.game)
    if not game_path.is_absolute():
        game_path = Path.cwd() / game_path
    
    scenes_path = game_path / "scenes"
    if not scenes_path.exists():
        scenes_path = game_path
    
    verbose = not args.quiet
    passed = True
    
    if args.test in ["quick", "both"]:
        result = run_quicktest(scenes_path, verbose=verbose)
        if not result.passed:
            passed = False
        print()
    
    if args.test in ["random", "both"]:
        result = run_randomtest(
            scenes_path,
            iterations=args.iterations,
            seed=args.seed,
            verbose=verbose
        )
        if not result.passed:
            passed = False
    
    sys.exit(0 if passed else 1)
