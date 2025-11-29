"""
ChoiceScript Interpreter - Main Entry Point

Run a ChoiceScript game from the command line.

Usage:
    python -m choicescript path/to/scenes
    
Or:
    python main.py
"""

import sys
from pathlib import Path


def main():
    """Run a ChoiceScript game."""
    from choicescript.game import ConsoleGame
    
    # Determine the scenes path
    if len(sys.argv) > 1:
        scenes_path = Path(sys.argv[1])
    else:
        # Default to ./scenes relative to current directory
        scenes_path = Path("./scenes")
    
    if not scenes_path.exists():
        print(f"Error: Scenes directory not found: {scenes_path}")
        sys.exit(1)
    
    # Check for startup.txt
    startup_file = scenes_path / "startup.txt"
    if not startup_file.exists():
        print(f"Error: startup.txt not found in {scenes_path}")
        sys.exit(1)
    
    # Create and start the game
    game = ConsoleGame(scenes_path)
    
    # Optional: Enable debug mode
    if "--debug" in sys.argv:
        game.debug_mode = True
    
    try:
        game.start()
    except KeyboardInterrupt:
        print("\n\nGame interrupted.")
        sys.exit(0)
    except Exception as e:
        print(f"\nError: {e}")
        if "--debug" in sys.argv:
            import traceback
            traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
