"""
ChoiceScript Interpreter Engine for Python

A clean, reusable implementation of a ChoiceScript interpreter.
"""

from .scene import Scene
from .game import Game, ConsoleGame
from .parser import Parser
from .expression import ExpressionEvaluator
from .exceptions import ChoiceScriptError, ParseError, RuntimeError

__version__ = "1.0.0"
__all__ = [
    "Scene",
    "Game",
    "ConsoleGame",
    "Parser",
    "ExpressionEvaluator",
    "ChoiceScriptError",
    "ParseError",
    "RuntimeError",
]
