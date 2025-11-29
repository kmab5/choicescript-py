"""
ChoiceScript Engine - Python implementation of the ChoiceScript interpreter.

This package provides:
- A full ChoiceScript interpreter
- WebSocket server for frontend communication
"""

from .choicescript import Game, ConsoleGame
from .choicescript.exceptions import ChoiceScriptError

__version__ = "1.0.0"
__all__ = ["Game", "ConsoleGame", "ChoiceScriptError"]
