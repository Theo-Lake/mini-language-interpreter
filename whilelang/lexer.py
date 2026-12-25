"""The lexer: turns source text into a list of tokens."""

from dataclasses import dataclass

from .errors import LangSyntaxError

DIGITS = "0123456789"
LETTERS_AND_DIGITS = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ" + DIGITS
KEYWORDS = ("while", "break", "print")
TWO_CHAR_SYMBOLS = ("==", "!=", "<=")
ONE_CHAR_SYMBOLS = "+-*/=<(){};"


@dataclass
class Token:
    """One token, with the position of its first character (both start at 1).

    `kind` is "name", "number" or "eof"; for keywords and symbols the kind is
    the text itself, e.g. "while" or "<=". This lets the parser compare kinds
    directly with what the grammar expects.
    """

    kind: str
    text: str
    line: int
    column: int


def skip_while(source: str, pos: int, allowed: str) -> int:
    """Return the index of the first character from `pos` that is not in `allowed`."""
    while pos < len(source) and source[pos] in allowed:
        pos += 1
    return pos


def tokenize(source: str) -> list[Token]:
    """Split `source` into tokens, ending with an "eof" token.

    Whitespace, including newlines and indentation, only separates tokens.
    """
    tokens: list[Token] = []
    pos = 0  # index of the next character to read
    line = 1
    line_start = 0  # index where the current line begins, used for columns

    while pos < len(source):
        char = source[pos]
        column = pos - line_start + 1

        if char == "\n":
            pos += 1
            line += 1
            line_start = pos

        elif char in " \t\r":
            pos += 1

        elif char == "_":  # a variable name: "_" then letters or digits
            end = skip_while(source, pos + 1, LETTERS_AND_DIGITS)
            if end == pos + 1:
                raise LangSyntaxError("expected a letter or digit after '_'", line, column)
            tokens.append(Token("name", source[pos:end], line, column))
            pos = end

        elif char in DIGITS:  # a number: digits, then optionally "." and digits
            end = skip_while(source, pos, DIGITS)
            if end < len(source) and source[end] == ".":
                after_dot = skip_while(source, end + 1, DIGITS)
                if after_dot == end + 1:
                    raise LangSyntaxError(
                        "expected a digit after '.'", line, end - line_start + 1
                    )
                end = after_dot
            tokens.append(Token("number", source[pos:end], line, column))
            pos = end

        elif char in LETTERS_AND_DIGITS:  # a word without "_" must be a keyword
            end = skip_while(source, pos, LETTERS_AND_DIGITS)
            word = source[pos:end]
            if source[pos - 1 : pos] == "<" and source[end : end + 1] == ">":
                raise LangSyntaxError(  # e.g. <Stmt>, copied from the grammar
                    f"found the grammar symbol <{word}>, which is not code", line, column - 1
                )
            if word not in KEYWORDS:
                raise LangSyntaxError(
                    f"unknown word '{word}' (variable names start with '_')", line, column
                )
            tokens.append(Token(word, word, line, column))
            pos = end

        elif source[pos : pos + 2] in TWO_CHAR_SYMBOLS:
            symbol = source[pos : pos + 2]
            tokens.append(Token(symbol, symbol, line, column))
            pos += 2

        elif char in ONE_CHAR_SYMBOLS:
            tokens.append(Token(char, char, line, column))
            pos += 1

        else:
            raise LangSyntaxError(f"unexpected character {char!r}", line, column)

    tokens.append(Token("eof", "", line, pos - line_start + 1))
    return tokens
