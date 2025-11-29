"""
Expression tokenizer and evaluator for ChoiceScript.

Handles parsing and evaluation of mathematical expressions, 
variable references, and string operations.
"""

import re
from dataclasses import dataclass
from typing import Any, List, Optional, Callable, Union
from enum import Enum, auto


class TokenType(Enum):
    """Types of tokens in ChoiceScript expressions."""
    NUMBER = auto()
    STRING = auto()
    VAR = auto()
    OPERATOR = auto()
    FAIRMATH = auto()
    PAREN_OPEN = auto()
    PAREN_CLOSE = auto()
    BRACKET_OPEN = auto()
    BRACKET_CLOSE = auto()
    CURLY_OPEN = auto()
    CURLY_CLOSE = auto()


@dataclass
class Token:
    """Represents a single token in an expression."""
    type: TokenType
    value: Any
    pos: int = 0
    
    def __repr__(self):
        return f"Token({self.type.name}, {self.value!r})"


class ExpressionEvaluator:
    """
    Tokenizes and evaluates ChoiceScript expressions.
    
    Supports:
    - Basic arithmetic: +, -, *, /, modulo
    - FairMath: %+, %-
    - Comparisons: =, !=, <, >, <=, >=
    - Boolean logic: and, or, not
    - String concatenation: &
    - Variable references: ${var}, {var}, var[index]
    """
    
    # Operator precedence (higher = binds tighter)
    PRECEDENCE = {
        'or': 1,
        'and': 2,
        '=': 3, '!=': 3, '<': 3, '>': 3, '<=': 3, '>=': 3,
        '+': 4, '-': 4, '&': 4,
        '*': 5, '/': 5, 'modulo': 5,
        '%+': 6, '%-': 6,
    }
    
    # Operators that work on booleans
    BOOLEAN_OPS = {'and', 'or'}
    
    # Comparison operators
    COMPARISON_OPS = {'=', '!=', '<', '>', '<=', '>='}
    
    def __init__(self, get_var: Callable[[str], Any], scene_name: str = "", line_num: int = 0):
        """
        Initialize the expression evaluator.
        
        Args:
            get_var: Function to retrieve variable values by name
            scene_name: Current scene name for error messages
            line_num: Current line number for error messages
        """
        self.get_var = get_var
        self.scene_name = scene_name
        self.line_num = line_num
    
    def error(self, message: str) -> Exception:
        """Create an error with scene/line context."""
        from .exceptions import RuntimeError
        return RuntimeError(message, self.scene_name, self.line_num)
    
    def tokenize(self, expr: str) -> List[Token]:
        """
        Tokenize an expression string into a list of tokens.
        
        Args:
            expr: The expression string to tokenize
            
        Returns:
            List of Token objects
        """
        tokens = []
        expr = expr.strip()
        pos = 0
        
        while pos < len(expr):
            # Skip whitespace
            if expr[pos].isspace():
                pos += 1
                continue
            
            # String literal
            if expr[pos] == '"':
                string_val, new_pos = self._parse_string(expr, pos)
                tokens.append(Token(TokenType.STRING, string_val, pos))
                pos = new_pos
                continue
            
            # Curly brace reference {var}
            if expr[pos] == '{':
                end = self._match_bracket(expr, pos, '{}')
                if end == -1:
                    raise self.error("Unclosed curly brace in expression")
                inner = expr[pos + 1:end]
                tokens.append(Token(TokenType.CURLY_OPEN, '{', pos))
                tokens.extend(self.tokenize(inner))
                tokens.append(Token(TokenType.CURLY_CLOSE, '}', end))
                pos = end + 1
                continue
            
            # Square bracket reference [index]
            if expr[pos] == '[':
                tokens.append(Token(TokenType.BRACKET_OPEN, '[', pos))
                pos += 1
                continue
            
            if expr[pos] == ']':
                tokens.append(Token(TokenType.BRACKET_CLOSE, ']', pos))
                pos += 1
                continue
            
            # Parentheses
            if expr[pos] == '(':
                tokens.append(Token(TokenType.PAREN_OPEN, '(', pos))
                pos += 1
                continue
            
            if expr[pos] == ')':
                tokens.append(Token(TokenType.PAREN_CLOSE, ')', pos))
                pos += 1
                continue
            
            # FairMath operators
            if expr[pos:pos + 2] in ('%+', '%-'):
                tokens.append(Token(TokenType.FAIRMATH, expr[pos:pos + 2], pos))
                pos += 2
                continue
            
            # Multi-character operators
            if expr[pos:pos + 2] in ('!=', '<=', '>='):
                tokens.append(Token(TokenType.OPERATOR, expr[pos:pos + 2], pos))
                pos += 2
                continue
            
            # Single-character operators
            if expr[pos] in '+-*/=<>&':
                tokens.append(Token(TokenType.OPERATOR, expr[pos], pos))
                pos += 1
                continue
            
            # Number (integer or decimal)
            number_match = re.match(r'-?\d+\.?\d*', expr[pos:])
            if number_match and (pos == 0 or expr[pos - 1] in ' (+-*/=<>&'):
                num_str = number_match.group()
                if '.' in num_str:
                    tokens.append(Token(TokenType.NUMBER, float(num_str), pos))
                else:
                    tokens.append(Token(TokenType.NUMBER, int(num_str), pos))
                pos += len(num_str)
                continue
            
            # Word (variable name, keyword, or operator word)
            word_match = re.match(r'[a-zA-Z_]\w*', expr[pos:])
            if word_match:
                word = word_match.group()
                lower_word = word.lower()
                
                if lower_word in ('and', 'or', 'modulo'):
                    tokens.append(Token(TokenType.OPERATOR, lower_word, pos))
                elif lower_word == 'not':
                    tokens.append(Token(TokenType.OPERATOR, 'not', pos))
                elif lower_word in ('true', 'false'):
                    tokens.append(Token(TokenType.VAR, lower_word, pos))
                else:
                    tokens.append(Token(TokenType.VAR, word.lower(), pos))
                
                pos += len(word)
                continue
            
            # Unknown character
            raise self.error(f"Unexpected character in expression: '{expr[pos]}'")
        
        return tokens
    
    def _parse_string(self, expr: str, start: int) -> tuple[str, int]:
        """Parse a quoted string literal."""
        result = []
        pos = start + 1  # Skip opening quote
        
        while pos < len(expr):
            if expr[pos] == '\\' and pos + 1 < len(expr):
                # Escape sequence
                next_char = expr[pos + 1]
                if next_char == '"':
                    result.append('"')
                elif next_char == '\\':
                    result.append('\\')
                elif next_char == 'n':
                    result.append('\n')
                else:
                    result.append(next_char)
                pos += 2
            elif expr[pos] == '"':
                return ''.join(result), pos + 1
            else:
                result.append(expr[pos])
                pos += 1
        
        raise self.error("Unclosed string literal")
    
    def _match_bracket(self, text: str, start: int, brackets: str = '()') -> int:
        """Find the matching closing bracket."""
        open_bracket, close_bracket = brackets[0], brackets[1]
        count = 0
        
        for i in range(start, len(text)):
            if text[i] == open_bracket:
                count += 1
            elif text[i] == close_bracket:
                count -= 1
                if count == 0:
                    return i
        
        return -1
    
    def evaluate(self, tokens: List[Token]) -> Any:
        """
        Evaluate a list of tokens to produce a value.
        
        Args:
            tokens: List of tokens to evaluate
            
        Returns:
            The result of the expression
        """
        if not tokens:
            return None
        
        # Make a copy to avoid modifying the original
        tokens = list(tokens)
        
        # Handle 'not' prefix operator
        if tokens and tokens[0].type == TokenType.OPERATOR and tokens[0].value == 'not':
            tokens.pop(0)
            result = self.evaluate(tokens)
            return not self._to_bool(result)
        
        # Build an expression tree using shunting-yard algorithm
        output_queue = []
        operator_stack = []
        
        i = 0
        while i < len(tokens):
            token = tokens[i]
            
            if token.type in (TokenType.NUMBER, TokenType.STRING):
                output_queue.append(token.value)
            
            elif token.type == TokenType.VAR:
                # Check for array access: var[index]
                if i + 1 < len(tokens) and tokens[i + 1].type == TokenType.BRACKET_OPEN:
                    # Find the matching close bracket
                    bracket_depth = 0
                    j = i + 1
                    while j < len(tokens):
                        if tokens[j].type == TokenType.BRACKET_OPEN:
                            bracket_depth += 1
                        elif tokens[j].type == TokenType.BRACKET_CLOSE:
                            bracket_depth -= 1
                            if bracket_depth == 0:
                                break
                        j += 1
                    
                    # Evaluate the index expression
                    index_tokens = tokens[i + 2:j]
                    index = self.evaluate(index_tokens)
                    var_name = f"{token.value}_{int(index)}"
                    output_queue.append(self.get_var(var_name))
                    i = j
                else:
                    output_queue.append(self.get_var(token.value))
            
            elif token.type == TokenType.CURLY_OPEN:
                # Find matching close
                depth = 1
                j = i + 1
                inner_tokens = []
                while j < len(tokens) and depth > 0:
                    if tokens[j].type == TokenType.CURLY_OPEN:
                        depth += 1
                    elif tokens[j].type == TokenType.CURLY_CLOSE:
                        depth -= 1
                        if depth == 0:
                            break
                    inner_tokens.append(tokens[j])
                    j += 1
                
                # Evaluate inner expression to get variable name
                var_name = str(self.evaluate(inner_tokens)).lower()
                output_queue.append(self.get_var(var_name))
                i = j
            
            elif token.type == TokenType.PAREN_OPEN:
                operator_stack.append(token)
            
            elif token.type == TokenType.PAREN_CLOSE:
                while operator_stack and operator_stack[-1].type != TokenType.PAREN_OPEN:
                    output_queue.append(operator_stack.pop())
                if operator_stack:
                    operator_stack.pop()  # Remove the open paren
            
            elif token.type in (TokenType.OPERATOR, TokenType.FAIRMATH):
                op = token.value
                while (operator_stack and 
                       operator_stack[-1].type in (TokenType.OPERATOR, TokenType.FAIRMATH) and
                       self.PRECEDENCE.get(operator_stack[-1].value, 0) >= self.PRECEDENCE.get(op, 0)):
                    output_queue.append(operator_stack.pop())
                operator_stack.append(token)
            
            i += 1
        
        # Pop remaining operators
        while operator_stack:
            output_queue.append(operator_stack.pop())
        
        # Evaluate the postfix expression
        value_stack = []
        
        for item in output_queue:
            if isinstance(item, Token):
                op = item.value
                
                if op == 'not':
                    a = value_stack.pop()
                    value_stack.append(not self._to_bool(a))
                else:
                    b = value_stack.pop()
                    a = value_stack.pop()
                    value_stack.append(self._apply_operator(op, a, b))
            else:
                value_stack.append(item)
        
        return value_stack[0] if value_stack else None
    
    def _to_bool(self, value: Any) -> bool:
        """Convert a value to boolean."""
        if isinstance(value, bool):
            return value
        if isinstance(value, str):
            return value.lower() == 'true'
        return bool(value)
    
    def _to_number(self, value: Any) -> Union[int, float]:
        """Convert a value to a number."""
        if isinstance(value, (int, float)):
            return value
        if isinstance(value, str):
            try:
                if '.' in value:
                    return float(value)
                return int(value)
            except ValueError:
                raise self.error(f"Cannot convert '{value}' to a number")
        if isinstance(value, bool):
            return 1 if value else 0
        return 0
    
    def _apply_operator(self, op: str, a: Any, b: Any) -> Any:
        """Apply a binary operator to two values."""
        # String concatenation
        if op == '&':
            return str(a) + str(b)
        
        # Boolean operators
        if op == 'and':
            return self._to_bool(a) and self._to_bool(b)
        if op == 'or':
            return self._to_bool(a) or self._to_bool(b)
        
        # Comparison operators
        if op == '=':
            # Handle case-insensitive string comparison
            if isinstance(a, str) and isinstance(b, str):
                return a.lower() == b.lower()
            return a == b
        if op == '!=':
            if isinstance(a, str) and isinstance(b, str):
                return a.lower() != b.lower()
            return a != b
        
        # Numeric comparisons
        if op in ('<', '>', '<=', '>='):
            a_num = self._to_number(a)
            b_num = self._to_number(b)
            if op == '<':
                return a_num < b_num
            if op == '>':
                return a_num > b_num
            if op == '<=':
                return a_num <= b_num
            if op == '>=':
                return a_num >= b_num
        
        # Arithmetic operators
        a_num = self._to_number(a)
        b_num = self._to_number(b)
        
        if op == '+':
            return a_num + b_num
        if op == '-':
            return a_num - b_num
        if op == '*':
            return a_num * b_num
        if op == '/':
            if b_num == 0:
                raise self.error("Division by zero")
            result = a_num / b_num
            # ChoiceScript truncates to int
            return int(result)
        if op == 'modulo':
            if b_num == 0:
                raise self.error("Modulo by zero")
            return int(a_num) % int(b_num)
        
        # FairMath operators
        if op == '%+':
            return self._fairmath_add(a_num, b_num)
        if op == '%-':
            return self._fairmath_sub(a_num, b_num)
        
        raise self.error(f"Unknown operator: {op}")
    
    def _fairmath_add(self, base: float, bonus: float) -> int:
        """
        FairMath addition: the higher the base, the smaller the gain.
        Formula: base + (100 - base) * (bonus / 100)
        """
        result = base + (100 - base) * (bonus / 100)
        return max(0, min(100, int(round(result))))
    
    def _fairmath_sub(self, base: float, penalty: float) -> int:
        """
        FairMath subtraction: the lower the base, the smaller the loss.
        Formula: base - base * (penalty / 100)
        """
        result = base - base * (penalty / 100)
        return max(0, min(100, int(round(result))))
    
    def evaluate_reference(self, tokens: List[Token]) -> str:
        """
        Evaluate tokens to get a variable reference name.
        Handles {var} syntax for indirect references.
        
        Args:
            tokens: List of tokens representing a variable reference
            
        Returns:
            The variable name as a string
        """
        if not tokens:
            raise self.error("Empty variable reference")
        
        token = tokens[0]
        
        if token.type == TokenType.CURLY_OPEN:
            # Find matching close brace
            depth = 1
            i = 1
            inner_tokens = []
            while i < len(tokens) and depth > 0:
                if tokens[i].type == TokenType.CURLY_OPEN:
                    depth += 1
                elif tokens[i].type == TokenType.CURLY_CLOSE:
                    depth -= 1
                    if depth == 0:
                        break
                inner_tokens.append(tokens[i])
                i += 1
            
            # Remove consumed tokens
            for _ in range(i + 1):
                if tokens:
                    tokens.pop(0)
            
            # Evaluate to get variable name
            return str(self.evaluate(inner_tokens)).lower()
        
        elif token.type == TokenType.VAR:
            var_name = token.value
            tokens.pop(0)
            
            # Check for array index
            if tokens and tokens[0].type == TokenType.BRACKET_OPEN:
                tokens.pop(0)  # Remove [
                
                # Find matching ]
                depth = 1
                index_tokens = []
                while tokens and depth > 0:
                    if tokens[0].type == TokenType.BRACKET_OPEN:
                        depth += 1
                    elif tokens[0].type == TokenType.BRACKET_CLOSE:
                        depth -= 1
                        if depth == 0:
                            tokens.pop(0)
                            break
                    index_tokens.append(tokens.pop(0))
                
                index = self.evaluate(index_tokens)
                return f"{var_name}_{int(index)}"
            
            return var_name
        
        raise self.error(f"Expected variable reference, got {token.type.name}")
