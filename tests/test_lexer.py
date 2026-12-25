import pytest

from whilelang.errors import LangSyntaxError
from whilelang.lexer import Token, tokenize


def kinds(source: str) -> list[str]:
    return [token.kind for token in tokenize(source)]


def test_assignment_tokens() -> None:
    assert tokenize("_x = 10;") == [
        Token("name", "_x", 1, 1),
        Token("=", "=", 1, 4),
        Token("number", "10", 1, 6),
        Token(";", ";", 1, 8),
        Token("eof", "", 1, 9),
    ]


def test_keywords_and_symbols() -> None:
    assert kinds("while ( ) { } break ; print") == [
        "while", "(", ")", "{", "}", "break", ";", "print", "eof",
    ]


def test_two_character_operators_are_one_token() -> None:
    assert kinds("== != <= < =") == ["==", "!=", "<=", "<", "=", "eof"]


def test_decimal_number() -> None:
    assert tokenize("10.3")[0] == Token("number", "10.3", 1, 1)


def test_sign_is_a_separate_token() -> None:
    assert kinds("-5") == ["-", "number", "eof"]


def test_whitespace_and_indentation_are_ignored() -> None:
    assert kinds("  _a\t=\n\n      1 ;") == kinds("_a=1;")


def test_line_and_column_after_newlines() -> None:
    tokens = tokenize("_a = 1;\n\n  _b = 2;")
    b = tokens[4]
    assert (b.text, b.line, b.column) == ("_b", 3, 3)


def test_eof_position() -> None:
    eof = tokenize("_a = 1;\n")[-1]
    assert (eof.kind, eof.line, eof.column) == ("eof", 2, 1)


def test_empty_source_gives_only_eof() -> None:
    assert kinds("") == ["eof"]


def test_underscore_inside_name_starts_a_new_name() -> None:
    assert [t.text for t in tokenize("_a_b")] == ["_a", "_b", ""]


@pytest.mark.parametrize(
    "source, message, line, column",
    [
        ("_ = 1;", "expected a letter or digit after '_'", 1, 1),
        ("_x = 1.;", "expected a digit after '.'", 1, 7),
        ("_x = .5;", "unexpected character '.'", 1, 6),
        ("_x = 1;\n_y > 2", "unexpected character '>'", 2, 4),
        ("_x = 1 ! 2;", "unexpected character '!'", 1, 8),
        ("if (_x < 1)", "unknown word 'if' (variable names start with '_')", 1, 1),
        ("_café = 1;", "unexpected character 'é'", 1, 5),
        ("while (<Condition>)", "found the grammar symbol <Condition>, which is not code", 1, 8),
    ],
)
def test_lexer_errors(source: str, message: str, line: int, column: int) -> None:
    with pytest.raises(LangSyntaxError) as caught:
        tokenize(source)
    assert (caught.value.message, caught.value.line, caught.value.column) == (
        message, line, column,
    )
