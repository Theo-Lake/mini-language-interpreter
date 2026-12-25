"""A predictive recursive descent parser that builds the syntax tree.

Each grammar rule has one method. The parser looks at the next token only
(one token of lookahead) to choose which rule to apply, so it never
backtracks. The grammar is in the README.
"""

from .errors import LangSyntaxError
from .lexer import Token, tokenize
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

CLOSING_BRACKET = {"(": ")", "{": "}"}
COMPARISON_OPERATORS = ("==", "!=", "<", "<=")


def parse(source: str) -> Program:
    """Turn source text into a syntax tree, or raise LangSyntaxError."""
    tokens = tokenize(source)
    check_brackets(tokens)
    return Parser(tokens).parse_program()


def describe(token: Token) -> str:
    """How a token is named in error messages."""
    return "end of file" if token.kind == "eof" else f"'{token.text}'"


def check_brackets(tokens: list[Token]) -> None:
    """Check that every ( and { is closed by the matching ) or }.

    This runs before parsing so that bracket mistakes get a clear message
    naming the bracket at fault, instead of a general "expected ..." error.
    """
    open_brackets: list[Token] = []  # a stack: the innermost bracket is last
    for token in tokens:
        if token.kind in CLOSING_BRACKET:
            open_brackets.append(token)
        elif token.kind in (")", "}"):
            if not open_brackets:
                raise LangSyntaxError(
                    f"'{token.kind}' has no matching opening bracket", token.line, token.column
                )
            opener = open_brackets.pop()
            if CLOSING_BRACKET[opener.kind] != token.kind:
                raise LangSyntaxError(
                    f"'{token.kind}' does not match '{opener.kind}' "
                    f"from line {opener.line}, column {opener.column}",
                    token.line,
                    token.column,
                )
    if open_brackets:
        opener = open_brackets[-1]
        raise LangSyntaxError(f"'{opener.kind}' is never closed", opener.line, opener.column)


class Parser:
    def __init__(self, tokens: list[Token]) -> None:
        self.tokens = tokens  # always ends with an "eof" token
        self.pos = 0
        self.loop_depth = 0  # how many while loops we are inside, for break

    # Helpers

    def peek(self) -> Token:
        """The next token, without consuming it (the one-token lookahead)."""
        return self.tokens[self.pos]

    def advance(self) -> Token:
        """Consume the next token and return it."""
        token = self.peek()
        if token.kind != "eof":
            self.pos += 1
        return token

    def expect(self, kind: str) -> Token:
        """Consume the next token if it is `kind`, otherwise report an error."""
        if self.peek().kind != kind:
            raise self.error(f"'{kind}'")
        return self.advance()

    def error(self, expected: str) -> LangSyntaxError:
        token = self.peek()
        return LangSyntaxError(
            f"expected {expected} but found {describe(token)}", token.line, token.column
        )

    # Grammar rules

    def parse_program(self) -> Program:
        # <Program> ::= <StmtList> end-of-file
        body = self.parse_stmt_list()
        self.expect("eof")
        return Program(body)

    def parse_stmt_list(self) -> list[Stmt]:
        # <StmtList> ::= <Stmt> <StmtList> | ""
        # A statement list ends at the end of the file or at the "}" of a loop.
        statements: list[Stmt] = []
        while self.peek().kind not in ("eof", "}"):
            statements.append(self.parse_stmt())
        return statements

    def parse_stmt(self) -> Stmt:
        # <Stmt> ::= <Assignment> | <WhileLoop> | <Break> | <Print>
        # Each alternative starts with a different token, so one token decides.
        kind = self.peek().kind
        if kind == "name":
            return self.parse_assignment()
        if kind == "while":
            return self.parse_while()
        if kind == "break":
            return self.parse_break()
        if kind == "print":
            return self.parse_print()
        raise self.error("a statement (a variable, 'while', 'break' or 'print')")

    def parse_assignment(self) -> Assign:
        # <Assignment> ::= <Identifier> "=" <Expr> ";"
        name = self.expect("name")
        self.expect("=")
        value = self.parse_expr()
        self.expect(";")
        return Assign(name.text, value, name.line, name.column)

    def parse_while(self) -> While:
        # <WhileLoop> ::= "while" "(" <Condition> ")" "{" <StmtList> "}"
        keyword = self.expect("while")
        self.expect("(")
        condition = self.parse_condition()
        self.expect(")")
        self.expect("{")
        self.loop_depth += 1
        body = self.parse_stmt_list()
        self.loop_depth -= 1
        self.expect("}")
        return While(condition, body, keyword.line, keyword.column)

    def parse_break(self) -> Break:
        # <Break> ::= "break" ";"   (only allowed inside a loop)
        keyword = self.expect("break")
        if self.loop_depth == 0:
            raise LangSyntaxError("'break' outside a loop", keyword.line, keyword.column)
        self.expect(";")
        return Break(keyword.line, keyword.column)

    def parse_print(self) -> Print:
        # <Print> ::= "print" "(" <Expr> ")" ";"
        keyword = self.expect("print")
        self.expect("(")
        value = self.parse_expr()
        self.expect(")")
        self.expect(";")
        return Print(value, keyword.line, keyword.column)

    def parse_condition(self) -> Compare:
        # <Condition> ::= <Expr> <RelOp> <Expr>
        left = self.parse_expr()
        operator = self.peek()
        if operator.kind not in COMPARISON_OPERATORS:
            raise self.error("'==', '!=', '<' or '<='")
        self.advance()
        right = self.parse_expr()
        return Compare(operator.kind, left, right, operator.line, operator.column)

    def parse_expr(self) -> Expr:
        # <Expr> ::= <Term> { ("+" | "-") <Term> }
        # The loop builds the tree to the left, so 1 - 2 - 3 means (1 - 2) - 3.
        left = self.parse_term()
        while self.peek().kind in ("+", "-"):
            operator = self.advance()
            right = self.parse_term()
            left = BinaryOp(operator.kind, left, right, operator.line, operator.column)
        return left

    def parse_term(self) -> Expr:
        # <Term> ::= <Factor> { ("*" | "/") <Factor> }
        left = self.parse_factor()
        while self.peek().kind in ("*", "/"):
            operator = self.advance()
            right = self.parse_factor()
            left = BinaryOp(operator.kind, left, right, operator.line, operator.column)
        return left

    def parse_factor(self) -> Expr:
        # <Factor> ::= <Identifier> | <Number> | "(" <Expr> ")"
        # <Number> ::= <Sign> <Digits> | <Digits>
        token = self.peek()
        if token.kind == "name":
            self.advance()
            return Variable(token.text, token.line, token.column)
        if token.kind == "number":
            self.advance()
            return Number(to_number(token.text), token.line, token.column)
        if token.kind in ("+", "-"):
            # A sign is only valid directly before a number: -5, but not -_x or -(5).
            self.advance()
            if self.peek().kind != "number":
                raise self.error(f"a number after the sign '{token.kind}'")
            value = to_number(self.advance().text)
            return Number(-value if token.kind == "-" else value, token.line, token.column)
        if token.kind == "(":
            self.advance()
            inner = self.parse_expr()
            self.expect(")")
            return inner
        raise self.error("a variable, a number or '('")


def to_number(text: str) -> int | float:
    """"10" becomes the int 10 and "10.3" the float 10.3."""
    return float(text) if "." in text else int(text)
