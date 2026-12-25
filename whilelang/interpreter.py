"""A tree-walking interpreter: runs a program by visiting its syntax tree."""

import operator
from typing import Callable

from .errors import LangRuntimeError
from .nodes import (
    Assign,
    BinaryOp,
    Break,
    Compare,
    Expr,
    Number,
    Print,
    Program,
    Stmt,
    Variable,
    While,
)

Value = int | float

ARITHMETIC: dict[str, Callable[[Value, Value], Value]] = {
    "+": operator.add,
    "-": operator.sub,
    "*": operator.mul,
    "/": operator.truediv,
}

COMPARISONS: dict[str, Callable[[Value, Value], bool]] = {
    "==": operator.eq,
    "!=": operator.ne,
    "<": operator.lt,
    "<=": operator.le,
}


class Interpreter:
    def __init__(self, output: Callable[[str], None] = print) -> None:
        self.variables: dict[str, Value] = {}  # one global scope
        self.output = output  # where print() sends its text; tests pass a list's append

    def run(self, program: Program) -> None:
        self.execute_block(program.body)

    def execute_block(self, statements: list[Stmt]) -> bool:
        """Run statements in order. Return True if a break was reached."""
        for statement in statements:
            if self.execute(statement):
                return True
        return False

    def execute(self, statement: Stmt) -> bool:
        """Run one statement. Return True only for break."""
        if isinstance(statement, Assign):
            self.variables[statement.name] = self.evaluate(statement.value)
        elif isinstance(statement, Print):
            self.output(self.format_value(statement))
        elif isinstance(statement, While):
            while self.is_true(statement.condition):
                if self.execute_block(statement.body):
                    break  # the break belongs to this loop, so it stops here
        elif isinstance(statement, Break):
            return True
        return False

    def is_true(self, condition: Compare) -> bool:
        left = self.evaluate(condition.left)
        right = self.evaluate(condition.right)
        return COMPARISONS[condition.op](left, right)

    def evaluate(self, expr: Expr) -> Value:
        if isinstance(expr, Number):
            return expr.value
        if isinstance(expr, Variable):
            if expr.name not in self.variables:
                raise LangRuntimeError(
                    f"variable '{expr.name}' is used before it is assigned",
                    expr.line,
                    expr.column,
                )
            return self.variables[expr.name]
        left = self.evaluate(expr.left)
        right = self.evaluate(expr.right)
        if expr.op == "/" and right == 0:
            raise LangRuntimeError("division by zero", expr.line, expr.column)
        try:
            return ARITHMETIC[expr.op](left, right)
        except OverflowError:  # e.g. a huge int divided or mixed with a float
            raise LangRuntimeError("number too large", expr.line, expr.column) from None

    def format_value(self, statement: Print) -> str:
        value = self.evaluate(statement.value)
        try:
            return str(value)
        except ValueError:  # Python 3.11+ refuses to print ints over 4300 digits
            raise LangRuntimeError(
                "number too large to print", statement.line, statement.column
            ) from None
