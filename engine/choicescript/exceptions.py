"""
Custom exceptions for the ChoiceScript interpreter.
"""


class ChoiceScriptError(Exception):
    """Base exception for all ChoiceScript errors."""
    
    def __init__(self, message: str, scene_name: str = None, line_num: int = None):
        self.scene_name = scene_name
        self.line_num = line_num
        if scene_name and line_num is not None:
            message = f"{scene_name} line {line_num + 1}: {message}"
        super().__init__(message)


class ParseError(ChoiceScriptError):
    """Error during parsing of ChoiceScript files."""
    pass


class RuntimeError(ChoiceScriptError):
    """Error during execution of ChoiceScript."""
    pass


class InvalidCommandError(ChoiceScriptError):
    """Invalid or unknown command encountered."""
    pass


class VariableError(ChoiceScriptError):
    """Error related to variable operations."""
    pass


class IndentationError(ChoiceScriptError):
    """Error related to indentation."""
    pass


class LabelError(ChoiceScriptError):
    """Error related to labels and goto operations."""
    pass
