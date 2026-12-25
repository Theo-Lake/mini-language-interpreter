import pytest

from whilelang.errors import LangSyntaxError
from whilelang.nodes import (
    Assign,
    BinaryOp,
    Break,
    Compare,
    Number,
    Print,
    Program,
    Variable,
    While,
    format_tree,
)
from whilelang.parser import parse


def parse_expr(source: str) -> object:
    """Parse `_r = <source>;` and return the expression on the right."""
    statement = parse(f"_r = {source};").body[0]
    assert isinstance(statement, Assign)
    return statement.value


def test_assignment() -> None:
    assert parse("_x = 5;") == Program([Assign("_x", Number(5))])


def test_empty_program() -> None:
    assert parse("") == Program([])


def test_numbers_are_int_or_float() -> None:
    assert parse_expr("10") == Number(10)
    assert parse_expr("10.3") == Number(10.3)
    assert isinstance(parse_expr("10").value, int)  # type: ignore[attr-defined]


def test_signed_numbers() -> None:
    assert parse_expr("-111") == Number(-111)
    assert parse_expr("+10.3") == Number(10.3)
    assert parse_expr("1 - -1") == BinaryOp("-", Number(1), Number(-1))


def test_multiplication_binds_tighter_than_addition() -> None:
    assert parse_expr("_x * _y + 5") == BinaryOp(
        "+", BinaryOp("*", Variable("_x"), Variable("_y")), Number(5)
    )


def test_operators_are_left_associative() -> None:
    assert parse_expr("1 - 2 - 3") == BinaryOp(
        "-", BinaryOp("-", Number(1), Number(2)), Number(3)
    )


def test_brackets_override_precedence() -> None:
    assert parse_expr("(_a + _b) * 3") == BinaryOp(
        "*", BinaryOp("+", Variable("_a"), Variable("_b")), Number(3)
    )


def test_while_with_break_and_print() -> None:
    program = parse("while (_i <= 3) { print(_i); break; }")
    assert program == Program(
        [
            While(
                Compare("<=", Variable("_i"), Number(3)),
                [Print(Variable("_i")), Break()],
            )
        ]
    )


def test_nested_loops() -> None:
    program = parse("while (1 < 2) { while (1 < 2) { break; } break; }")
    outer = program.body[0]
    assert isinstance(outer, While)
    assert isinstance(outer.body[0], While)
    assert outer.body[1] == Break()


def test_nodes_record_their_position() -> None:
    loop = parse("_a = 1;\nwhile (_a < 2) {\n  _a = _a / 0;\n}").body[1]
    assert isinstance(loop, While)
    assert (loop.line, loop.column) == (2, 1)
    assert (loop.condition.line, loop.condition.column) == (2, 11)
    assign = loop.body[0]
    assert isinstance(assign, Assign)
    assert (assign.line, assign.column) == (3, 3)
    assert (assign.value.line, assign.value.column) == (3, 11)  # the '/'


def test_format_tree() -> None:
    tree = parse("_x = 1 + 2; while (_x != 0) { print(_x); break; }")
    assert format_tree(tree) == "\n".join(
        [
            "Program",
            "  Assign _x",
            "    BinaryOp +",
            "      Number 1",
            "      Number 2",
            "  While",
            "    Compare !=",
            "      Variable _x",
            "      Number 0",
            "    Print",
            "      Variable _x",
            "    Break",
        ]
    )


@pytest.mark.parametrize(
    "source, message, line, column",
    [
        # grammar errors
        ("_x = 1", "expected ';' but found end of file", 1, 7),
        ("_x = 3 _y = 4;", "expected ';' but found '_y'", 1, 8),
        ("_x 1;", "expected '=' but found '1'", 1, 4),
        ("5;", "expected a statement (a variable, 'while', 'break' or 'print') but found '5'", 1, 1),
        ("_x = ;", "expected a variable, a number or '(' but found ';'", 1, 6),
        ("while (_x) {}", "expected '==', '!=', '<' or '<=' but found ')'", 1, 10),
        ("print _x;", "expected '(' but found '_x'", 1, 7),
        # a sign is only valid directly before a number
        ("_x = --5;", "expected a number after the sign '-' but found '-'", 1, 7),
        ("_x = -_y;", "expected a number after the sign '-' but found '_y'", 1, 7),
        ("_x = -(1);", "expected a number after the sign '-' but found '('", 1, 7),
        # break outside a loop
        ("break;", "'break' outside a loop", 1, 1),
        ("while (1 < 2) {} break;", "'break' outside a loop", 1, 18),
        # unbalanced brackets
        ("_x = (1 + 2;", "'(' is never closed", 1, 6),
        ("_x = 1 + 2);", "')' has no matching opening bracket", 1, 11),
        ("while (1 < 2) {\n_x = 1;", "'{' is never closed", 1, 15),
        ("}", "'}' has no matching opening bracket", 1, 1),
        ("while (_a < 1 } ", "'}' does not match '(' from line 1, column 7", 1, 15),
    ],
)
def test_parse_errors(source: str, message: str, line: int, column: int) -> None:
    with pytest.raises(LangSyntaxError) as caught:
        parse(source)
    assert (caught.value.message, caught.value.line, caught.value.column) == (
        message, line, column,
    )
