#!/usr/bin/env python3
"""
ChoiceScript Game Launcher

This script starts both the backend server and opens the game in a browser.
Place your scene files in the 'mygame/scenes' folder.

Usage:
    python run.py [scenes_path]           - Run the game
    python run.py quicktest [options]     - Run QuickTest
    python run.py randomtest [options]    - Run RandomTest
    python run.py test [options]          - Run both tests
"""

import sys
import os
import webbrowser
import asyncio
import subprocess
import time
import argparse
from pathlib import Path

# Add engine to path
sys.path.insert(0, str(Path(__file__).parent))


def find_scenes_path(path_arg: str = None):
    """Find the scenes folder."""
    # Check command line argument
    if path_arg:
        path = Path(path_arg)
        if path.exists():
            # Check if it's a game folder or scenes folder
            if (path / "scenes").exists():
                return path / "scenes"
            return path
        print(f"Error: Scenes path '{path}' does not exist")
        sys.exit(1)
    
    # Default: mygame/scenes
    default_path = Path(__file__).parent / "mygame" / "scenes"
    if default_path.exists():
        return default_path
    
    print("Error: No scenes folder found!")
    print("Please create 'mygame/scenes' or specify a path: python run.py <path>")
    sys.exit(1)


def check_startup_file(scenes_path: Path):
    """Verify startup.txt exists."""
    startup = scenes_path / "startup.txt"
    if not startup.exists():
        print(f"Error: startup.txt not found in {scenes_path}")
        print("Your scenes folder must contain a startup.txt file")
        sys.exit(1)


def start_server(scenes_path: Path, frontend_path: Path = None, host: str = "localhost", port: int = 8765):
    """Start the WebSocket server."""
    from engine.server import main as server_main
    
    print(f"Starting ChoiceScript server...")
    print(f"Scenes: {scenes_path}")
    print(f"WebSocket: ws://{host}:{port}")
    print()
    print("Press Ctrl+C to stop")
    print()
    
    try:
        asyncio.run(server_main(host, port, scenes_path, frontend_path))
    except KeyboardInterrupt:
        print("\nServer stopped.")


def run_tests(args):
    """Run QuickTest or RandomTest."""
    from engine.tests import run_quicktest, run_randomtest
    
    test_type = args.command
    
    # Find scenes path
    scenes_path = find_scenes_path(args.path)
    check_startup_file(scenes_path)
    
    print(f"Game: {scenes_path.parent.name}")
    print()
    
    if test_type == 'quicktest':
        result = run_quicktest(scenes_path, verbose=True)
        sys.exit(0 if result.passed else 1)
        
    elif test_type == 'randomtest':
        result = run_randomtest(
            scenes_path,
            iterations=args.iterations,
            seed=args.seed,
            verbose=True,
            avoid_used=args.avoid_used,
            show_choices=args.show_choices
        )
        sys.exit(0 if result.passed else 1)
        
    elif test_type == 'test':
        # Run both tests
        print("Running QuickTest...")
        print("-" * 40)
        quick_result = run_quicktest(scenes_path, verbose=True)
        print()
        
        print("Running RandomTest...")
        print("-" * 40)
        random_result = run_randomtest(
            scenes_path,
            iterations=getattr(args, 'iterations', 10),
            seed=getattr(args, 'seed', 0),
            verbose=True
        )
        
        passed = quick_result.passed and random_result.passed
        print()
        print("=" * 40)
        print(f"OVERALL: {'PASSED' if passed else 'FAILED'}")
        sys.exit(0 if passed else 1)


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="ChoiceScript Python Engine",
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    
    subparsers = parser.add_subparsers(dest='command', help='Command to run')
    
    # Run command (default)
    run_parser = subparsers.add_parser('run', help='Run the game')
    run_parser.add_argument('path', nargs='?', help='Path to scenes folder')
    
    # QuickTest command
    quick_parser = subparsers.add_parser('quicktest', help='Run QuickTest validation')
    quick_parser.add_argument('path', nargs='?', help='Path to scenes folder')
    
    # RandomTest command
    random_parser = subparsers.add_parser('randomtest', help='Run RandomTest')
    random_parser.add_argument('path', nargs='?', help='Path to scenes folder')
    random_parser.add_argument('-i', '--iterations', type=int, default=10,
                               help='Number of iterations (default: 10)')
    random_parser.add_argument('-s', '--seed', type=int, default=0,
                               help='Random seed (default: 0)')
    random_parser.add_argument('--avoid-used', action='store_true', default=True,
                               help='Avoid recently used choices')
    random_parser.add_argument('--no-avoid-used', dest='avoid_used', action='store_false',
                               help='Do not avoid recently used choices')
    random_parser.add_argument('--show-choices', action='store_true', default=True,
                               help='Show choices made during test')
    random_parser.add_argument('--no-show-choices', dest='show_choices', action='store_false',
                               help='Do not show choices')
    
    # Test command (run both)
    test_parser = subparsers.add_parser('test', help='Run both QuickTest and RandomTest')
    test_parser.add_argument('path', nargs='?', help='Path to scenes folder')
    test_parser.add_argument('-i', '--iterations', type=int, default=10,
                             help='Number of RandomTest iterations (default: 10)')
    test_parser.add_argument('-s', '--seed', type=int, default=0,
                             help='Random seed (default: 0)')
    
    # Parse args - if no command, check for old-style arguments
    args = parser.parse_args()
    
    print()
    print("=" * 50)
    print("  ChoiceScript Python Engine")
    print("=" * 50)
    print()
    
    # Handle commands
    if args.command in ['quicktest', 'randomtest', 'test']:
        run_tests(args)
        return
    
    # Default: run the game
    path_arg = args.path if args.command == 'run' else (
        sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith('-') else None
    )
    scenes_path = find_scenes_path(path_arg)
    check_startup_file(scenes_path)
    
    print(f"Game found: {scenes_path}")
    print()
    
    # Check if frontend is built
    frontend_dist = Path(__file__).parent / "frontend" / "dist"
    frontend_path = None
    if (frontend_dist / "index.html").exists():
        frontend_path = frontend_dist
        print(f"Opening game in browser...")
        webbrowser.open("http://localhost:8080")
    else:
        print("Note: Frontend not built. Run 'npm run build' in frontend/")
        print("Or run 'npm run dev' for development mode")
        print()
    
    # Start server
    start_server(scenes_path, frontend_path)


if __name__ == "__main__":
    main()
