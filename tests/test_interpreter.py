import pytest

from whilelang.errors import LangRuntimeError
from whilelang.interpreter import Interpreter
from whilelang.parser import parse


def run(source: str) -> list[str]:
    """Run a program and return the lines it printed."""
    printed: list[str] = []
    Interpreter(output=printed.append).run(parse(source))
    return printed


def test_print_and_assignment() -> None:
    assert run("_x = 2; _y = _x * 3; print(_y);") == ["6"]


def test_arithmetic() -> None:
    assert run("print(1 + 2 * 3); print((1 + 2) * 3); print(1 - 2 - 3);") == ["7", "9", "-4"]


def test_division_gives_a_float() -> None:
    assert run("print(7 / 2); print(6 / 3);") == ["3.5", "2.0"]


def test_signed_and_decimal_numbers() -> None:
    assert run("print(-5 * 2); print(+1.5 + 1);") == ["-10", "2.5"]


def test_big_integers_do_not_overflow() -> None:
    assert run("print(99999999999 * 99999999999);") == ["9999999999800000000001"]


def test_reassignment() -> None:
    assert run("_x = 1; _x = _x + 1; print(_x);") == ["2"]


@pytest.mark.parametrize(
    "condition, expected",
    [("1 == 1", True), ("1 == 2", False), ("1 != 2", True), ("1 != 1", False),
     ("1 < 2", True), ("2 < 1", False), ("2 <= 2", True), ("3 <= 2", False)],
)
def test_comparisons(condition: str, expected: bool) -> None:
    printed = run(f"while ({condition}) {{ print(1); break; }}")
    assert printed == (["1"] if expected else [])


def test_while_loop() -> None:
    assert run("_i = 0; while (_i < 3) { print(_i); _i = _i + 1; }") == ["0", "1", "2"]


def test_break_leaves_only_the_innermost_loop() -> None:
    source = """
    _i = 0;
    while (_i < 2) {
        while (0 < 1) {
            print(_i);
            break;
            print(999);
        }
        _i = _i + 1;
    }
    print(_i);
    """
    assert run(source) == ["0", "1", "2"]


def test_break_ends_an_endless_loop_immediately() -> None:
    assert run("_n = 0; while (0 < 1) { _n = _n + 1; break; _n = 100; } print(_n);") == ["1"]


@pytest.mark.parametrize(
    "source, message, line, column",
    [
        ("print(_missing);", "variable '_missing' is used before it is assigned", 1, 7),
        ("_x = _x + 1;", "variable '_x' is used before it is assigned", 1, 6),
        ("_x = 1 / 0;", "division by zero", 1, 8),
        ("_z = 0.0;\n_x = 5 / _z;", "division by zero", 2, 8),
        ("_i = 0;\nwhile (_i < 3) {\n  _i = _i + 1;\n  _x = 1 / (_i - 2);\n}",
         "division by zero", 4, 10),
        # 10 to the power 400 is too big to turn into a float for "/"
        ("_x = 1; _i = 0; while (_i < 400) { _x = _x * 10; _i = _i + 1; }\n_y = _x / 3;",
         "number too large", 2, 9),
    ],
)
def test_runtime_errors(source: str, message: str, line: int, column: int) -> None:
    with pytest.raises(LangRuntimeError) as caught:
        run(source)
    assert (caught.value.message, caught.value.line, caught.value.column) == (
        message, line, column,
    )


def test_output_before_an_error_is_kept() -> None:
    printed: list[str] = []
    with pytest.raises(LangRuntimeError):
        Interpreter(output=printed.append).run(parse("print(1); print(_nope);"))
    assert printed == ["1"]
