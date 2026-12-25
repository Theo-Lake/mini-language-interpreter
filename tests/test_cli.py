import subprocess
import sys
from pathlib import Path

import pytest

from whilelang.cli import main

ROOT = Path(__file__).parent.parent
EXAMPLES = ROOT / "examples"
TEST_CASES = ROOT / "testCases"


def write(tmp_path: Path, source: str) -> str:
    path = tmp_path / "program.wl"
    path.write_text(source, encoding="utf-8")
    return str(path)


def test_run_prints_output(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main([write(tmp_path, "print(1 + 1);")]) == 0
    assert capsys.readouterr().out == "2\n"


def test_check_prints_ok_and_does_not_run(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # _y is undefined, but --check only looks at the syntax
    assert main(["--check", write(tmp_path, "print(_y);")]) == 0
    assert capsys.readouterr().out == "ok\n"


def test_check_reports_syntax_error(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["--check", write(tmp_path, "_x = 1")]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == "Syntax error on line 1, column 7: expected ';' but found end of file\n"


def test_ast_prints_the_tree(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["--ast", write(tmp_path, "_x = -2;")]) == 0
    assert capsys.readouterr().out == "Program\n  Assign _x\n    Number -2\n"


def test_runtime_error_keeps_earlier_output(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert main([write(tmp_path, "print(1);\nprint(1 / 0);")]) == 1
    captured = capsys.readouterr()
    assert captured.out == "1\n"
    assert captured.err == "Runtime error on line 2, column 9: division by zero\n"


def test_missing_file(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    missing = str(tmp_path / "missing.wl")
    assert main([missing]) == 1
    assert capsys.readouterr().err == f"Error: cannot read {missing}: No such file or directory\n"


def test_file_that_is_not_utf8(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    path = tmp_path / "binary.wl"
    path.write_bytes(b"\xff\xfe")
    assert main([str(path)]) == 1
    assert "is not UTF-8 text" in capsys.readouterr().err


def test_very_deep_nesting_is_a_clean_error(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    source = "_x = " + "(" * 5000 + "1" + ")" * 5000 + ";"
    assert main([write(tmp_path, source)]) == 1
    assert capsys.readouterr().err == "Error: the program is nested too deeply\n"


def test_check_and_ast_cannot_be_combined(tmp_path: Path) -> None:
    with pytest.raises(SystemExit) as caught:
        main(["--check", "--ast", write(tmp_path, "")])
    assert caught.value.code == 2  # argparse's status for bad usage


@pytest.mark.parametrize("path", sorted((TEST_CASES / "s").glob("*.txt")), ids=lambda p: p.name)
def test_coursework_sentences_are_ok(path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["--check", str(path)]) == 0
    assert capsys.readouterr().out == "ok\n"


@pytest.mark.parametrize(
    "name, error",
    [
        ("E00.txt", "Syntax error on line 1, column 7: found the grammar symbol <Condition>, "
                    "which is not code"),
        ("E01.txt", "Syntax error on line 1, column 8: found the grammar symbol <Stmt>, "
                    "which is not code"),
        ("E02.txt", "Syntax error on line 4, column 13: unexpected character '>'"),
    ],
)
def test_coursework_errors_are_reported(
    name: str, error: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert main(["--check", str(TEST_CASES / "e" / name)]) == 1
    assert capsys.readouterr().err == error + "\n"


@pytest.mark.parametrize(
    "name, output",
    [
        ("factorial.wl", "2432902008176640000\n"),
        ("fibonacci.wl", "0\n1\n1\n2\n3\n5\n8\n13\n21\n34\n"),
        ("primes.wl", "2\n3\n5\n7\n11\n13\n17\n19\n23\n29\n"),
    ],
)
def test_examples(name: str, output: str, capsys: pytest.CaptureFixture[str]) -> None:
    assert main([str(EXAMPLES / name)]) == 0
    assert capsys.readouterr().out == output


def test_readme_demo_runtime_error(capsys: pytest.CaptureFixture[str]) -> None:
    path = str(EXAMPLES / "undefined_variable.wl")
    assert main([path]) == 1
    assert capsys.readouterr().err == (
        "Runtime error on line 7, column 16: variable '_zero' is used before it is assigned\n"
    )
    assert main(["--check", path]) == 0
    assert capsys.readouterr().out == "ok\n"


def test_readme_demo_precedence(capsys: pytest.CaptureFixture[str]) -> None:
    path = str(EXAMPLES / "precedence.wl")
    assert main([path]) == 0
    assert capsys.readouterr().out == "7\n"
    assert main(["--ast", path]) == 0
    assert capsys.readouterr().out == (
        "Program\n  Assign _x\n    BinaryOp +\n      Number 1\n      BinaryOp *\n"
        "        Number 2\n        Number 3\n  Print\n    Variable _x\n"
    )


def test_python_dash_m_runs_the_package() -> None:
    result = subprocess.run(
        [sys.executable, "-m", "whilelang", str(EXAMPLES / "factorial.wl")],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    assert (result.returncode, result.stdout, result.stderr) == (0, "2432902008176640000\n", "")
