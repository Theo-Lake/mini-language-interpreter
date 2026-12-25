"""Errors in the user's program, each reported with a line and column."""


class LangError(Exception):
    """Base class for every error the user's program can cause."""

    kind = "Error"

    def __init__(self, message: str, line: int, column: int) -> None:
        super().__init__(message)
        self.message = message
        self.line = line
        self.column = column

    def __str__(self) -> str:
        return f"{self.kind} on line {self.line}, column {self.column}: {self.message}"


class LangSyntaxError(LangError):
    """The program is not valid: found by the lexer or the parser."""

    kind = "Syntax error"


class LangRuntimeError(LangError):
    """The program is valid but fails while running."""

    kind = "Runtime error"
