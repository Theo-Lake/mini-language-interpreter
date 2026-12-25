"""The syntax tree: one dataclass per kind of node, and a printer for --ast.

Every node records the line and column it came from, for error messages.
Positions are left out of == comparisons, so tests can compare trees by
their shape alone.
"""

from __future__ import annotations

from dataclasses import dataclass, field


def position() -> int:
    """A line or column field that is ignored by == and repr()."""
    return field(default=0, compare=False, repr=False)


# Expressions


@dataclass
class Number:
    value: int | float
    line: int = position()
    column: int = position()


@dataclass
class Variable:
    name: str
    line: int = position()
    column: int = position()


@dataclass
class BinaryOp:
    """`left op right` where op is + - * or /. The position is the operator's."""

    op: str
    left: Expr
    right: Expr
    line: int = position()
    column: int = position()


Expr = Number | Variable | BinaryOp


# The condition of a while loop. It is not an Expr: the grammar only allows
# comparisons in conditions, and a comparison cannot be used as a value.


@dataclass
class Compare:
    op: str  # == != < or <=
    left: Expr
    right: Expr
    line: int = position()
    column: int = position()


# Statements


@dataclass
class Assign:
    name: str
    value: Expr
    line: int = position()
    column: int = position()


@dataclass
class While:
    condition: Compare
    body: list[Stmt]
    line: int = position()
    column: int = position()


@dataclass
class Break:
    line: int = position()
    column: int = position()


@dataclass
class Print:
    value: Expr
    line: int = position()
    column: int = position()


Stmt = Assign | While | Break | Print


@dataclass
class Program:
    body: list[Stmt]


Node = Program | Stmt | Compare | Expr


def format_tree(node: Node, indent: str = "") -> str:
    """Return the tree as text, one node per line, children indented."""
    label, children = label_and_children(node)
    lines = [indent + label]
    for child in children:
        lines.append(format_tree(child, indent + "  "))
    return "\n".join(lines)


def label_and_children(node: Node) -> tuple[str, list[Node]]:
    if isinstance(node, Program):
        return "Program", list(node.body)
    if isinstance(node, Assign):
        return f"Assign {node.name}", [node.value]
    if isinstance(node, While):
        return "While", [node.condition, *node.body]
    if isinstance(node, Break):
        return "Break", []
    if isinstance(node, Print):
        return "Print", [node.value]
    if isinstance(node, Compare):
        return f"Compare {node.op}", [node.left, node.right]
    if isinstance(node, BinaryOp):
        return f"BinaryOp {node.op}", [node.left, node.right]
    if isinstance(node, Variable):
        return f"Variable {node.name}", []
    return f"Number {node.value}", []
