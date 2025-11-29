"""
Scene execution engine for ChoiceScript.

Handles the execution of a single scene file, including:
- Running commands
- Managing choices
- Handling flow control (goto, gosub, etc.)
"""

import re
import random
import json
from typing import Any, Callable, Dict, List, Optional, Tuple
from dataclasses import dataclass, field
from pathlib import Path

from .parser import SceneData, ChoiceOption, get_indent
from .expression import ExpressionEvaluator, Token, TokenType
from .exceptions import (
    ChoiceScriptError, 
    RuntimeError, 
    InvalidCommandError,
    VariableError,
    LabelError,
)


@dataclass
class StackFrame:
    """Represents a gosub return point."""
    scene_name: str
    line_num: int
    indent: int
    temps: Dict[str, Any] = field(default_factory=dict)


class Scene:
    """
    Executes a single ChoiceScript scene.
    
    This class handles all command execution within a scene,
    including flow control, variable manipulation, and choices.
    """
    
    # Valid commands that can appear in a scene
    VALID_COMMANDS = {
        # Variable management
        'create', 'temp', 'set', 'delete',
        
        # Flow control
        'choice', 'fake_choice', 'goto', 'label', 'finish', 'ending',
        'page_break', 'line_break',
        
        # Scene management
        'scene_list', 'goto_scene', 'gosub', 'gosub_scene', 'return', 'params',
        
        # Conditionals
        'if', 'else', 'elseif', 'elsif',
        'selectable_if', 'allow_reuse', 'disable_reuse', 'hide_reuse',
        
        # Display
        'stat_chart', 'image', 'sound', 'link',
        
        # Input
        'input_text', 'input_number',
        
        # Meta
        'comment', 'bug', 'title', 'author', 'ifid', 'description', 'short_description',
        'achievement', 'achieve', 'rand', 'print', 'restart', 'reset',
    }
    
    # Commands only allowed at the start of startup.txt
    INITIAL_COMMANDS = {'create', 'scene_list', 'title', 'author', 'ifid', 'description', 'short_description', 'achievement'}
    
    def __init__(
        self,
        scene_data: SceneData,
        stats: Dict[str, Any],
        temps: Dict[str, Any] = None,
        on_print: Callable[[str], None] = None,
        on_choice: Callable[[List[ChoiceOption]], int] = None,
        on_input_text: Callable[[str], str] = None,
        on_input_number: Callable[[int, int], int] = None,
        on_page_break: Callable[[str], None] = None,
        on_finish: Callable[[str], None] = None,
        on_goto_scene: Callable[[str, Optional[str]], None] = None,
        on_achieve: Callable[[str], None] = None,
        debug_mode: bool = False,
    ):
        """
        Initialize a Scene executor.
        
        Args:
            scene_data: Parsed scene data
            stats: Global stats/variables dictionary (shared across scenes)
            temps: Temporary variables (scene-local)
            on_print: Callback for text output
            on_choice: Callback for choices, returns selected index
            on_input_text: Callback for text input
            on_input_number: Callback for number input
            on_page_break: Callback for page breaks
            on_finish: Callback when scene finishes
            on_goto_scene: Callback to switch scenes
            on_achieve: Callback when an achievement is earned
            debug_mode: Enable debug output
        """
        self.data = scene_data
        self.name = scene_data.name
        self.lines = scene_data.lines
        self.labels = scene_data.labels
        self.stats = stats
        self.temps = temps if temps is not None else {
            'choice_reuse': 'allow',
        }
        
        # Callbacks
        self.on_print = on_print or (lambda x: print(x, end=''))
        self.on_choice = on_choice
        self.on_input_text = on_input_text
        self.on_input_number = on_input_number
        self.on_page_break = on_page_break or (lambda x: None)
        self.on_finish = on_finish or (lambda x: None)
        self.on_goto_scene = on_goto_scene
        self.on_achieve = on_achieve or (lambda x: None)
        
        # Execution state
        self.line_num = 0
        self.indent = 0
        self.finished = False
        self.debug_mode = debug_mode
        self.page_start_line = 0  # Line where current page started
        self.page_start_indent = 0  # Indent at page start
        
        # Gosub stack
        self.substack: List[StackFrame] = []
        
        # Choice tracking
        self.choice_used: Dict[int, bool] = {}
        
        # Accumulated paragraph text
        self.paragraph_buffer: List[str] = []
        self.prev_line_type = "empty"  # "empty", "text", or "block"
    
    @property
    def line_msg(self) -> str:
        """Get a prefix for error messages with current location."""
        return f"{self.name} line {self.line_num + 1}: "
    
    def error(self, message: str) -> ChoiceScriptError:
        """Create an error with the current scene/line context."""
        return RuntimeError(message, self.name, self.line_num)
    
    def get_var(self, variable: str) -> Any:
        """
        Get a variable value, checking temps first, then stats.
        
        Args:
            variable: Variable name (case-insensitive)
            
        Returns:
            The variable value
            
        Raises:
            VariableError: If the variable doesn't exist
        """
        variable = variable.lower()
        
        # Handle literal values
        if variable == 'true':
            return True
        if variable == 'false':
            return False
        
        # Try to parse as a number
        try:
            if '.' in variable:
                return float(variable)
            return int(variable)
        except ValueError:
            pass
        
        # Check temps first, then stats
        if variable in self.temps:
            return self.temps[variable]
        if variable in self.stats:
            return self.stats[variable]
        
        raise VariableError(f"Non-existent variable '{variable}'", self.name, self.line_num)
    
    def set_var(self, variable: str, value: Any) -> None:
        """
        Set a variable value.
        
        If the variable exists in temps, update temps.
        Otherwise, update stats.
        
        Args:
            variable: Variable name (case-insensitive)
            value: The value to set
            
        Raises:
            VariableError: If the variable doesn't exist
        """
        variable = variable.lower()
        
        if variable in self.temps:
            self.temps[variable] = value
        elif variable in self.stats:
            self.stats[variable] = value
        else:
            raise VariableError(f"Non-existent variable '{variable}'", self.name, self.line_num)
        
        if self.debug_mode:
            print(f"  SET {variable} = {value}")
    
    def create_evaluator(self) -> ExpressionEvaluator:
        """Create an expression evaluator with the current context."""
        return ExpressionEvaluator(self.get_var, self.name, self.line_num)
    
    def execute(self, start_line: int = 0, start_indent: int = 0) -> None:
        """
        Execute the scene from the specified line.
        
        Args:
            start_line: Line number to start execution from
            start_indent: Starting indentation level
        """
        self.line_num = start_line
        self.indent = start_indent
        self.finished = False
        self.page_start_line = start_line  # Mark page start
        self.page_start_indent = start_indent
        
        while not self.finished and self.line_num < len(self.lines):
            self._execute_line()
        
        # Flush any remaining paragraph
        self._flush_paragraph()
    
    def _execute_line(self) -> None:
        """Execute the current line and advance."""
        line = self.lines[self.line_num]
        
        # Skip empty lines (they create paragraph breaks)
        if not line.strip():
            self._flush_paragraph()
            self.line_num += 1
            return
        
        # Check indentation
        line_indent = get_indent(line)
        
        # Check if we're exiting a fake_choice block
        if '_choice_end_line' in self.temps:
            choice_end = self.temps['_choice_end_line']
            choice_indent = self.temps['_choice_end_indent']
            
            # If we've reached a line at or before the choice indent, 
            # or we're at a # line (another option), skip to after the choice
            if line_indent <= choice_indent or line.strip().startswith('#'):
                self.line_num = choice_end + 1
                self.indent = choice_indent
                del self.temps['_choice_end_line']
                del self.temps['_choice_end_indent']
                return
        
        if line_indent > self.indent:
            # Increasing indent is only valid after certain commands
            # For now, skip over-indented content
            self.line_num += 1
            return
        
        if line_indent < self.indent:
            self.indent = line_indent
        
        self.indent = line_indent
        
        # Check if this is an option line we should skip (we're in a choice)
        if line.strip().startswith('#'):
            # This is another option - we need to skip it
            # Find the end of all options at this level
            option_indent = line_indent
            while self.line_num < len(self.lines):
                next_line = self.lines[self.line_num]
                if not next_line.strip():
                    self.line_num += 1
                    continue
                next_indent = get_indent(next_line)
                if next_indent < option_indent:
                    # We've exited the choice block
                    self.indent = next_indent
                    return
                self.line_num += 1
            return
        
        # Check if it's a command
        cmd_match = re.match(r'\s*\*(\w+)(.*)', line)
        if cmd_match:
            command = cmd_match.group(1).lower()
            data = cmd_match.group(2).strip()
            
            if command == 'comment':
                self.line_num += 1
                return
            
            if command not in self.VALID_COMMANDS:
                raise InvalidCommandError(f"Unknown command '*{command}'", self.name, self.line_num)
            
            # Execute the command
            handler = getattr(self, f'cmd_{command}', None)
            if handler:
                handler(data)
            else:
                # Default: just skip the command
                if self.debug_mode:
                    print(f"  Unhandled command: *{command}")
            
            self.line_num += 1
        else:
            # Regular text line
            self._print_text(line.strip())
            self.line_num += 1
    
    def _print_text(self, text: str) -> None:
        """Process and buffer text for output."""
        if not text:
            return
        
        # Replace variables in text
        text = self._replace_variables(text)
        
        # Add to paragraph buffer
        self.paragraph_buffer.append(text)
        self.prev_line_type = "text"
    
    def _replace_variables(self, text: str) -> str:
        """Replace ${variable} and @{} conditional references in text."""
        # First handle @{} conditional text syntax
        # Format: @{expr option1|option2} or @{(condition) text_if_true | text_if_false}
        text = self._replace_conditional_text(text)
        
        # Then handle ${var}, $!{var}, $!!{var} variable substitution
        pattern = r'\$(!?!?)\{([^}]+)\}'
        
        def replace_match(match):
            caps = match.group(1)
            expr = match.group(2)
            
            evaluator = self.create_evaluator()
            try:
                tokens = evaluator.tokenize(expr)
                value = evaluator.evaluate(tokens)
            except Exception as e:
                return f"[ERROR: {e}]"
            
            value = str(value)
            
            if caps == '!':
                value = value[0].upper() + value[1:] if value else value
            elif caps == '!!':
                value = value.upper()
            
            return value
        
        return re.sub(pattern, replace_match, text)
    
    def _replace_conditional_text(self, text: str) -> str:
        """Replace @{} conditional text expressions."""
        # Pattern: @{(condition) text_if_true | text_if_false}
        # or @{variable option1|option2|...}
        result = []
        i = 0
        
        while i < len(text):
            if text[i:i+2] == '@{':
                # Find the matching closing brace
                depth = 1
                j = i + 2
                while j < len(text) and depth > 0:
                    if text[j] == '{':
                        depth += 1
                    elif text[j] == '}':
                        depth -= 1
                    j += 1
                
                if depth == 0:
                    content = text[i+2:j-1]
                    replacement = self._evaluate_conditional_text(content)
                    result.append(replacement)
                    i = j
                    continue
            
            result.append(text[i])
            i += 1
        
        return ''.join(result)
    
    def _evaluate_conditional_text(self, content: str) -> str:
        """Evaluate @{} conditional content."""
        content = content.strip()
        
        # Check if it starts with a parenthesized condition
        if content.startswith('('):
            # Find the matching closing paren
            depth = 1
            j = 1
            while j < len(content) and depth > 0:
                if content[j] == '(':
                    depth += 1
                elif content[j] == ')':
                    depth -= 1
                j += 1
            
            if depth == 0:
                condition = content[1:j-1]
                rest = content[j:].strip()
                
                # Split by | to get options
                options = rest.split('|')
                
                # Evaluate the condition
                evaluator = self.create_evaluator()
                try:
                    tokens = evaluator.tokenize(condition)
                    result = evaluator.evaluate(tokens)
                    
                    if result:
                        return options[0].strip() if options else ""
                    else:
                        return options[1].strip() if len(options) > 1 else ""
                except Exception as e:
                    return f"[ERROR: {e}]"
        
        # Otherwise, it's expr option1|option2|... format
        # The first word or expression is the selector, rest are options
        parts = content.split(None, 1)
        if len(parts) < 2:
            return ""
        
        expr = parts[0]
        options = parts[1].split('|')
        
        evaluator = self.create_evaluator()
        try:
            tokens = evaluator.tokenize(expr)
            value = evaluator.evaluate(tokens)
            
            # If boolean, use 1 for true, 2 for false
            if isinstance(value, bool) or str(value).lower() in ('true', 'false'):
                idx = 0 if value else 1
            else:
                idx = int(value) - 1  # 1-based index
            
            if 0 <= idx < len(options):
                return options[idx].strip()
            return ""
        except Exception as e:
            return f"[ERROR: {e}]"
    
    def _flush_paragraph(self) -> None:
        """Flush the paragraph buffer to output."""
        if self.paragraph_buffer:
            text = ' '.join(self.paragraph_buffer)
            # Handle formatting tags
            text = self._process_formatting(text)
            self.on_print(text + '\n\n')
            self.paragraph_buffer = []
            self.prev_line_type = "empty"
    
    def _process_formatting(self, text: str) -> str:
        """Process ChoiceScript formatting tags."""
        # [b]...[/b] -> **...**
        text = re.sub(r'\[b\](.*?)\[/b\]', r'**\1**', text, flags=re.IGNORECASE)
        # [i]...[/i] -> *...*
        text = re.sub(r'\[i\](.*?)\[/i\]', r'*\1*', text, flags=re.IGNORECASE)
        # [n/] -> newline
        text = text.replace('[n/]', '\n')
        return text
    
    # === Command Handlers ===
    
    def cmd_create(self, data: str) -> None:
        """Handle *create command."""
        match = re.match(r'(\w+)\s+(.*)', data)
        if not match:
            raise self.error(f"Invalid *create: {data}")
        
        var_name = match.group(1).lower()
        value_str = match.group(2).strip()
        
        evaluator = self.create_evaluator()
        tokens = evaluator.tokenize(value_str)
        
        if not tokens:
            raise self.error("*create requires a value")
        
        if len(tokens) == 1:
            if tokens[0].type == TokenType.STRING:
                value = tokens[0].value
            elif tokens[0].type == TokenType.NUMBER:
                value = tokens[0].value
            elif tokens[0].type == TokenType.VAR:
                val = tokens[0].value.lower()
                if val == 'true':
                    value = True
                elif val == 'false':
                    value = False
                else:
                    raise self.error(f"*create value must be a number, string, or true/false")
            else:
                value = evaluator.evaluate(tokens)
        else:
            raise self.error("*create value must be simple (no expressions)")
        
        self.stats[var_name] = value
        if self.debug_mode:
            print(f"  CREATE {var_name} = {value}")
    
    def cmd_temp(self, data: str) -> None:
        """Handle *temp command."""
        match = re.match(r'(\w+)\s*(.*)', data)
        if not match:
            raise self.error(f"Invalid *temp: {data}")
        
        var_name = match.group(1).lower()
        value_str = match.group(2).strip()
        
        if not value_str:
            self.temps[var_name] = None
            return
        
        evaluator = self.create_evaluator()
        tokens = evaluator.tokenize(value_str)
        value = evaluator.evaluate(tokens)
        
        self.temps[var_name] = value
        if self.debug_mode:
            print(f"  TEMP {var_name} = {value}")
    
    def cmd_set(self, data: str) -> None:
        """Handle *set command."""
        evaluator = self.create_evaluator()
        tokens = evaluator.tokenize(data)
        
        if not tokens:
            raise self.error("*set requires a variable and expression")
        
        # Get the variable name
        var_name = evaluator.evaluate_reference(list(tokens))
        
        # Rebuild tokens after consuming the variable reference
        tokens = evaluator.tokenize(data)
        evaluator.evaluate_reference(tokens)  # Consume variable
        
        if not tokens:
            raise self.error("*set requires an expression")
        
        # If the first remaining token is an operator, prepend the variable
        if tokens[0].type in (TokenType.OPERATOR, TokenType.FAIRMATH):
            tokens.insert(0, Token(TokenType.VAR, var_name))
        
        value = evaluator.evaluate(tokens)
        self.set_var(var_name, value)
    
    def cmd_goto(self, data: str) -> None:
        """Handle *goto command."""
        label = data.strip().lower()
        
        # Handle {variable} reference
        if label.startswith('{') and label.endswith('}'):
            evaluator = self.create_evaluator()
            tokens = evaluator.tokenize(label[1:-1])
            label = str(evaluator.evaluate(tokens)).lower()
        
        if label not in self.labels:
            raise LabelError(f"Label '{label}' not found", self.name, self.line_num)
        
        self.line_num = self.labels[label]
        self.indent = get_indent(self.lines[self.line_num])
        
        if self.debug_mode:
            print(f"  GOTO {label} (line {self.line_num + 1})")
    
    def cmd_label(self, data: str) -> None:
        """Handle *label command (no-op during execution)."""
        pass
    
    def cmd_gosub(self, data: str) -> None:
        """Handle *gosub command."""
        parts = data.split(None, 1)
        label = parts[0].lower()
        
        # Push return info onto stack
        self.substack.append(StackFrame(
            scene_name=self.name,
            line_num=self.line_num,
            indent=self.indent,
        ))
        
        # Jump to label
        self.cmd_goto(label)
        
        if self.debug_mode:
            print(f"  GOSUB {label}")
    
    def cmd_return(self, data: str) -> None:
        """Handle *return command."""
        if not self.substack:
            raise self.error("*return without *gosub")
        
        frame = self.substack.pop()
        self.line_num = frame.line_num
        self.indent = frame.indent
        
        if self.debug_mode:
            print(f"  RETURN to line {self.line_num + 1}")
    
    def cmd_params(self, data: str) -> None:
        """Handle *params command."""
        # Parse parameter names
        param_names = data.split()
        params = self.temps.get('param', [])
        
        for i, name in enumerate(param_names):
            if i < len(params):
                self.temps[name.lower()] = params[i]
        
        self.temps['param_count'] = len(params)
    
    def cmd_if(self, data: str, in_choice: bool = False) -> None:
        """Handle *if command."""
        evaluator = self.create_evaluator()
        tokens = evaluator.tokenize(data)
        result = evaluator.evaluate(tokens)
        
        if self.debug_mode:
            print(f"  IF {data} -> {result}")
        
        # Determine the indent of the if block
        block_indent = self.indent + 1
        for i in range(self.line_num + 1, len(self.lines)):
            if self.lines[i].strip():
                block_indent = get_indent(self.lines[i])
                break
        
        if result:
            # Execute the if block
            self.line_num += 1
            self.indent = block_indent
        else:
            # Skip to else/elseif/end of block
            self._skip_to_else_or_end(block_indent)
    
    def cmd_elseif(self, data: str, in_choice: bool = False) -> None:
        """Handle *elseif command."""
        # If we reached elseif during normal execution, skip the entire else chain
        self._skip_else_chain()
    
    def cmd_elsif(self, data: str, in_choice: bool = False) -> None:
        """Handle *elsif command (alias for elseif)."""
        self.cmd_elseif(data, in_choice)
    
    def cmd_else(self, data: str, in_choice: bool = False) -> None:
        """Handle *else command."""
        # If we reached else during normal execution, skip it
        self._skip_else_chain()
    
    def _skip_to_else_or_end(self, block_indent: int) -> None:
        """Skip to the next else/elseif at the same level, or end of block."""
        self.line_num += 1
        
        while self.line_num < len(self.lines):
            line = self.lines[self.line_num]
            
            if not line.strip():
                self.line_num += 1
                continue
            
            line_indent = get_indent(line)
            
            # If we've dedented past the block, we're done
            if line_indent < block_indent:
                # Check for else/elseif at the original if level
                if line_indent <= self.indent:
                    cmd_match = re.match(r'\s*\*(else|elseif|elsif)\b(.*)', line, re.IGNORECASE)
                    if cmd_match:
                        cmd = cmd_match.group(1).lower()
                        data = cmd_match.group(2).strip()
                        
                        if cmd == 'else':
                            # Execute the else block
                            self.line_num += 1
                            # Find the actual block indent
                            for i in range(self.line_num, len(self.lines)):
                                if self.lines[i].strip():
                                    self.indent = get_indent(self.lines[i])
                                    break
                            return
                        elif cmd in ('elseif', 'elsif'):
                            # Evaluate the elseif condition
                            evaluator = self.create_evaluator()
                            tokens = evaluator.tokenize(data)
                            result = evaluator.evaluate(tokens)
                            
                            if result:
                                self.line_num += 1
                                for i in range(self.line_num, len(self.lines)):
                                    if self.lines[i].strip():
                                        self.indent = get_indent(self.lines[i])
                                        break
                                return
                            else:
                                self.line_num += 1
                                continue
                    else:
                        # Some other command, we're done with the if
                        self.indent = line_indent
                        self.line_num -= 1
                        return
                else:
                    self.indent = line_indent
                    self.line_num -= 1
                    return
            
            self.line_num += 1
        
        self.line_num -= 1
    
    def _skip_else_chain(self) -> None:
        """Skip all remaining else/elseif blocks."""
        # Find the indent we need to get back to
        target_indent = self.indent
        self.line_num += 1
        
        while self.line_num < len(self.lines):
            line = self.lines[self.line_num]
            
            if not line.strip():
                self.line_num += 1
                continue
            
            line_indent = get_indent(line)
            
            if line_indent <= target_indent:
                # Check if it's another else/elseif
                cmd_match = re.match(r'\s*\*(else|elseif|elsif)\b', line, re.IGNORECASE)
                if cmd_match:
                    # Skip this too
                    self.line_num += 1
                    continue
                else:
                    # We're done
                    self.line_num -= 1
                    return
            
            self.line_num += 1
        
        self.line_num -= 1
    
    def cmd_choice(self, data: str) -> None:
        """Handle *choice command."""
        self._handle_choice(data, fake=False)
    
    def cmd_fake_choice(self, data: str) -> None:
        """Handle *fake_choice command."""
        self._handle_choice(data, fake=True)
    
    def _handle_choice(self, data: str, fake: bool = False) -> None:
        """Handle both *choice and *fake_choice commands."""
        self._flush_paragraph()
        
        choice_line = self.line_num
        choice_indent = self.indent
        
        # Parse options
        options = self._parse_options()
        
        if not options:
            raise self.error("*choice has no options")
        
        # Filter out invisible options
        visible_options = [opt for opt in options if opt.get('visible', True)]
        
        if not visible_options:
            raise self.error("*choice has no selectable options")
        
        # Filter to only selectable options for presentation
        selectable_options = [opt for opt in visible_options if opt.get('selectable', True)]
        
        # Remember where the choice block ends
        choice_end = self.line_num
        
        # Present choice to user
        if self.on_choice:
            # Build display list
            display_options = []
            for opt in visible_options:
                text = opt['text']
                if not opt.get('selectable', True):
                    text = f"[DISABLED] {text}"
                display_options.append(ChoiceOption(
                    text=text,
                    line=opt['line'],
                    end_line=opt.get('end_line', opt['line']),
                ))
            
            selected_idx = self.on_choice(display_options)
            selected = visible_options[selected_idx]
        else:
            # Default: select first selectable option
            selected = selectable_options[0] if selectable_options else visible_options[0]
        
        # Mark option as used
        self.choice_used[selected['line']] = True
        
        # Execute the selected option's content
        # Start at the line after the option header
        # We subtract 1 because _execute_line will add 1 after this handler returns
        self.line_num = selected['line']
        
        # Mark this as the start of a new page (after choice is made)
        self.page_start_line = selected['line'] + 1
        
        # Find the first content line to determine indent
        content_indent = None
        for i in range(selected['line'] + 1, len(self.lines)):
            line = self.lines[i]
            if line.strip():
                content_indent = get_indent(line)
                break
        
        if content_indent is None:
            content_indent = selected['option_indent'] + 2
        
        self.indent = content_indent
        self.page_start_indent = content_indent
        
        # For fake_choice, we need to continue after the entire choice block
        # For regular choice, we expect a *goto inside the option
        if fake:
            # Store where to continue after this option's content ends
            self.temps['_choice_end_line'] = choice_end
            self.temps['_choice_end_indent'] = choice_indent
    
    def _parse_options(self) -> List[Dict[str, Any]]:
        """Parse choice options starting from the current line."""
        options = []
        start_line = self.line_num
        start_indent = self.indent
        
        # Find the indent level of options (first non-empty line after *choice)
        option_indent = None
        i = self.line_num + 1
        
        while i < len(self.lines):
            line = self.lines[i]
            if not line.strip():
                i += 1
                continue
            
            line_indent = get_indent(line)
            if line_indent <= start_indent:
                break
            
            if option_indent is None:
                option_indent = line_indent
            
            # Only process lines at option_indent level (option headers)
            if line_indent == option_indent:
                # Check for option (starts with #)
                opt_match = re.match(r'\s*#(.+)', line)
                modifier_match = re.match(r'\s*\*(\w+)(?:\s*\(([^)]+)\))?\s*#(.+)', line)
                
                if modifier_match:
                    # Option with modifier like *if (condition) #text
                    modifier = modifier_match.group(1).lower()
                    condition = modifier_match.group(2)
                    text = modifier_match.group(3).strip()
                    
                    option = {
                        'text': self._replace_variables(text),
                        'line': i,
                        'option_indent': option_indent,
                        'visible': True,
                        'selectable': True,
                    }
                    
                    if modifier == 'if' and condition:
                        evaluator = self.create_evaluator()
                        try:
                            tokens = evaluator.tokenize(condition)
                            if not evaluator.evaluate(tokens):
                                option['visible'] = False
                        except:
                            option['visible'] = False
                    elif modifier == 'selectable_if' and condition:
                        evaluator = self.create_evaluator()
                        try:
                            tokens = evaluator.tokenize(condition)
                            if not evaluator.evaluate(tokens):
                                option['selectable'] = False
                        except:
                            option['selectable'] = False
                    elif modifier == 'hide_reuse':
                        if self.choice_used.get(i):
                            option['visible'] = False
                    elif modifier == 'disable_reuse':
                        if self.choice_used.get(i):
                            option['selectable'] = False
                    
                    options.append(option)
                
                elif opt_match:
                    # Simple option
                    text = opt_match.group(1).strip()
                    
                    option = {
                        'text': self._replace_variables(text),
                        'line': i,
                        'option_indent': option_indent,
                        'visible': True,
                        'selectable': True,
                    }
                    
                    # Check default reuse setting
                    reuse = self.temps.get('choice_reuse', 'allow')
                    if reuse == 'hide' and self.choice_used.get(i):
                        option['visible'] = False
                    elif reuse == 'disable' and self.choice_used.get(i):
                        option['selectable'] = False
                    
                    options.append(option)
                
                elif line.strip().startswith('*if'):
                    # Standalone *if before an option - handle conditional block
                    cond_match = re.match(r'\s*\*if\s+(.+)', line)
                    if cond_match:
                        evaluator = self.create_evaluator()
                        try:
                            tokens = evaluator.tokenize(cond_match.group(1))
                            if not evaluator.evaluate(tokens):
                                # Skip until we're back at option_indent or less
                                i += 1
                                while i < len(self.lines):
                                    if not self.lines[i].strip():
                                        i += 1
                                        continue
                                    if get_indent(self.lines[i]) <= option_indent:
                                        i -= 1
                                        break
                                    i += 1
                        except:
                            pass
            
            i += 1
        
        # Find the end line for each option (where the next option starts or choice ends)
        for j, opt in enumerate(options):
            if j + 1 < len(options):
                # End is the line before the next option
                opt['end_line'] = options[j + 1]['line'] - 1
            else:
                # End is where we stopped parsing
                opt['end_line'] = i - 1
        
        # Set line_num to after the entire choice block
        self.line_num = i - 1
        
        return options
    
    def cmd_finish(self, data: str) -> None:
        """Handle *finish command."""
        self._flush_paragraph()
        
        button_name = data.strip() if data.strip() else "Next Chapter"
        self.finished = True
        
        self.on_finish(button_name)
    
    def cmd_page_break(self, data: str) -> None:
        """Handle *page_break command."""
        self._flush_paragraph()
        
        button_name = data.strip() if data.strip() else "Next"
        self.on_page_break(button_name)
        
        # Mark the next line as the start of a new page
        self.page_start_line = self.line_num + 1
        self.page_start_indent = self.indent
    
    def cmd_line_break(self, data: str) -> None:
        """Handle *line_break command."""
        self.paragraph_buffer.append('[n/]')
    
    def cmd_goto_scene(self, data: str) -> None:
        """Handle *goto_scene command."""
        self._flush_paragraph()
        
        parts = data.split(None, 1)
        scene_name = parts[0]
        label = parts[1] if len(parts) > 1 else None
        
        if self.on_goto_scene:
            self.on_goto_scene(scene_name, label)
        
        self.finished = True
    
    def cmd_gosub_scene(self, data: str) -> None:
        """Handle *gosub_scene command."""
        parts = data.split(None, 1)
        scene_name = parts[0]
        label = parts[1] if len(parts) > 1 else None
        
        # This needs to be handled by the Game class
        if self.on_goto_scene:
            # Push current state
            self.substack.append(StackFrame(
                scene_name=self.name,
                line_num=self.line_num,
                indent=self.indent,
                temps=dict(self.temps),
            ))
            
            self.on_goto_scene(scene_name, label)
            self.finished = True
    
    def cmd_rand(self, data: str) -> None:
        """Handle *rand command."""
        evaluator = self.create_evaluator()
        tokens = evaluator.tokenize(data)
        
        if len(tokens) < 3:
            raise self.error("*rand requires variable, min, and max")
        
        var_name = evaluator.evaluate_reference(tokens)
        
        # Re-tokenize to get min/max
        tokens = evaluator.tokenize(data)
        evaluator.evaluate_reference(tokens)  # Consume variable
        
        min_val = evaluator.evaluate([tokens.pop(0)])
        max_val = evaluator.evaluate([tokens.pop(0)])
        
        # Check if we're doing integer or float random
        if isinstance(min_val, float) or isinstance(max_val, float):
            result = random.uniform(min_val, max_val)
        else:
            result = random.randint(int(min_val), int(max_val))
        
        self.set_var(var_name, result)
        
        if self.debug_mode:
            print(f"  RAND {var_name} = {result} (from {min_val} to {max_val})")
    
    def cmd_print(self, data: str) -> None:
        """Handle *print command."""
        evaluator = self.create_evaluator()
        tokens = evaluator.tokenize(data)
        value = evaluator.evaluate(tokens)
        self._print_text(str(value))
    
    def cmd_input_text(self, data: str) -> None:
        """Handle *input_text command."""
        var_name = data.strip().lower()
        
        if self.on_input_text:
            value = self.on_input_text(var_name)
            self.set_var(var_name, value)
        else:
            # Default: empty string
            self.set_var(var_name, "")
    
    def cmd_input_number(self, data: str) -> None:
        """Handle *input_number command."""
        evaluator = self.create_evaluator()
        tokens = evaluator.tokenize(data)
        
        var_name = evaluator.evaluate_reference(tokens)
        tokens = evaluator.tokenize(data)
        evaluator.evaluate_reference(tokens)
        
        min_val = int(evaluator.evaluate([tokens.pop(0)])) if tokens else 0
        max_val = int(evaluator.evaluate([tokens.pop(0)])) if tokens else 100
        
        if self.on_input_number:
            value = self.on_input_number(min_val, max_val)
            self.set_var(var_name, value)
        else:
            # Default: minimum value
            self.set_var(var_name, min_val)
    
    def cmd_image(self, data: str) -> None:
        """Handle *image command - display an image from the img folder."""
        # Parse: filename [alignment]
        # e.g., *image hero.png center
        parts = data.strip().split()
        if not parts:
            return
        
        filename = parts[0]
        alignment = parts[1] if len(parts) > 1 else "center"
        
        # Output special marker for the server/frontend
        self._flush_paragraph()
        self._print_text(f"__IMAGE__{filename}|{alignment}__END_IMAGE__")
    
    def cmd_sound(self, data: str) -> None:
        """Handle *sound command - play audio from the audio folder."""
        # Parse: filename
        # e.g., *sound background_music.mp3
        filename = data.strip()
        if not filename:
            return
        
        # Output special marker for the server/frontend
        self._print_text(f"__SOUND__{filename}__END_SOUND__")
    
    def cmd_link(self, data: str) -> None:
        """Handle *link command."""
        self._print_text(f"[LINK: {data}]")
    
    def cmd_stat_chart(self, data: str) -> None:
        """Handle *stat_chart command."""
        self._flush_paragraph()
        
        block_indent = self.indent
        self.line_num += 1
        
        # Collect stat chart items
        items = []
        
        while self.line_num < len(self.lines):
            line = self.lines[self.line_num]
            if not line.strip():
                self.line_num += 1
                continue
            
            if get_indent(line) <= block_indent:
                self.line_num -= 1
                break
            
            # Parse the stat line
            parts = line.split()
            if len(parts) >= 2:
                stat_type = parts[0]  # percent, text, opposed_pair
                var_name = parts[1]
                
                # For opposed_pair: opposed_pair variable LeftLabel RightLabel
                if stat_type == 'opposed_pair' and len(parts) >= 4:
                    left_label = parts[2]
                    right_label = ' '.join(parts[3:])
                    label = left_label
                    opposed_label = right_label
                else:
                    label = ' '.join(parts[2:]) if len(parts) > 2 else var_name.replace('_', ' ').title()
                    opposed_label = None
                
                # Get the current value
                try:
                    value = self.get_var(var_name)
                except:
                    value = None
                
                item = {
                    'type': stat_type,
                    'variable': var_name,
                    'label': label,
                    'value': value
                }
                if opposed_label:
                    item['opposedLabel'] = opposed_label
                    
                items.append(item)
            
            self.line_num += 1
        
        # Output the stat chart as formatted text
        if items:
            # Send as a special stat_chart message if callback supports it
            # Otherwise render as text
            chart_text = self._render_stat_chart(items)
            self.on_print(f"__STAT_CHART__{json.dumps(items)}__END_STAT_CHART__")
    
    def _render_stat_chart(self, items: list) -> str:
        """Render a stat chart as plain text (fallback)."""
        lines = []
        for item in items:
            value = item.get('value')
            label = item.get('label', '')
            stat_type = item.get('type', 'text')
            
            if value is None:
                continue
            
            if stat_type == 'percent':
                # Show as percentage bar
                pct = int(value) if isinstance(value, (int, float)) else 0
                bar_len = 20
                filled = int(pct / 100 * bar_len)
                bar = '█' * filled + '░' * (bar_len - filled)
                lines.append(f"  {label}: [{bar}] {pct}%")
            elif stat_type == 'text':
                lines.append(f"  {label}: {value}")
            elif stat_type == 'opposed_pair':
                pct = int(value) if isinstance(value, (int, float)) else 50
                lines.append(f"  {label}: {pct}%")
            else:
                lines.append(f"  {label}: {value}")
        
        return '\n'.join(lines)
    
    def cmd_bug(self, data: str) -> None:
        """Handle *bug command."""
        raise self.error(f"BUG: {data}")
    
    def cmd_achieve(self, data: str) -> None:
        """Handle *achieve command."""
        codename = data.strip()
        if self.debug_mode:
            print(f"  ACHIEVEMENT: {codename}")
        self.on_achieve(codename)
    
    def cmd_achievement(self, data: str) -> None:
        """Handle *achievement command (definition)."""
        pass  # Just a definition, no action during execution
    
    def cmd_title(self, data: str) -> None:
        """Handle *title command."""
        self.stats['choice_title'] = data
    
    def cmd_author(self, data: str) -> None:
        """Handle *author command."""
        self.stats['choice_author'] = data
    
    def cmd_ifid(self, data: str) -> None:
        """Handle *ifid command."""
        self.stats['choice_ifid'] = data
    
    def cmd_description(self, data: str) -> None:
        """Handle *description command."""
        self.stats['choice_description'] = data
    
    def cmd_short_description(self, data: str) -> None:
        """Handle *short_description command."""
        self.stats['choice_short_description'] = data
    
    def cmd_scene_list(self, data: str) -> None:
        """Handle *scene_list command."""
        # This is handled during startup parsing
        # Skip the indented block
        block_indent = self.indent
        self.line_num += 1
        
        while self.line_num < len(self.lines):
            line = self.lines[self.line_num]
            if not line.strip():
                self.line_num += 1
                continue
            
            if get_indent(line) <= block_indent:
                self.line_num -= 1
                break
            
            self.line_num += 1
    
    def cmd_delete(self, data: str) -> None:
        """Handle *delete command."""
        var_name = data.strip().lower()
        
        if var_name in self.temps:
            del self.temps[var_name]
        elif var_name in self.stats:
            del self.stats[var_name]
        else:
            raise VariableError(f"Cannot delete non-existent variable '{var_name}'", self.name, self.line_num)
    
    def cmd_allow_reuse(self, data: str) -> None:
        """Handle *allow_reuse command."""
        self.temps['choice_reuse'] = 'allow'
    
    def cmd_disable_reuse(self, data: str) -> None:
        """Handle *disable_reuse command."""
        self.temps['choice_reuse'] = 'disable'
    
    def cmd_hide_reuse(self, data: str) -> None:
        """Handle *hide_reuse command."""
        self.temps['choice_reuse'] = 'hide'
    
    def cmd_selectable_if(self, data: str) -> None:
        """Handle *selectable_if command (should be handled in choice parsing)."""
        pass
    
    def cmd_ending(self, data: str) -> None:
        """Handle *ending command (marks the end of the game)."""
        self._flush_paragraph()
        
        if self.debug_mode:
            print("  === GAME ENDING ===")
        
        # Trigger a page break first so the player can see the final text
        # Use special marker so the game knows this is the final page
        self.on_page_break("__ENDING__")
        
        # Now actually end the game
        self.finished = True
        self.on_finish("__ENDING__")
    
    def cmd_restart(self, data: str) -> None:
        """Handle *restart command."""
        self._flush_paragraph()
        self.finished = True
        self.on_finish("__RESTART__")
    
    def cmd_reset(self, data: str) -> None:
        """Handle *reset command (reset all stats to starting values)."""
        # This would need cooperation with the Game class to work properly
        if self.debug_mode:
            print("  RESET stats")
