# Programming Language Interpreter in Python

[![tests](https://github.com/Theo-Lake/Predictive-Recursive-Descent-Parser/actions/workflows/tests.yml/badge.svg)](https://github.com/Theo-Lake/Predictive-Recursive-Descent-Parser/actions/workflows/tests.yml)

A small programming language and its interpreter, written from scratch in Python. Programs have variables, arithmetic, `while` loops and `print`, and the interpreter reads a program file, checks it and runs it.

Under the hood it has a hand-written lexer, a predictive recursive descent parser that builds a syntax tree, and a tree-walking interpreter. Every error in a program is reported with its line and column.

It began as a parser that I wrote for the LZSCC.321 Languages and Compilation coursework at university. That parser only said whether a file was valid. I then extended it into this interpreter. The original submission is the `coursework-submission` tag.

It needs only the Python standard library (3.10 or newer). The tests use pytest.

## Demo

```console
$ cat examples/fibonacci.wl
_a = 0;
_b = 1;
_count = 0;
while (_count < 10) {
    print(_a);
    _next = _a + _b;
    _a = _b;
    _b = _next;
    _count = _count + 1;
}

$ python3 -m whilelang examples/fibonacci.wl
0
1
1
2
3
5
8
13
21
34
```

Errors point to the exact place in the program:

```console
$ cat examples/undefined_variable.wl
_total = 0;
_i = 1;
while (_i <= 4) {
    _total = _total + _i;
    _i = _i + 1;
}
print(_total / _zero);

$ python3 -m whilelang examples/undefined_variable.wl
Runtime error on line 7, column 16: variable '_zero' is used before it is assigned

$ python3 -m whilelang --check examples/undefined_variable.wl
ok

$ python3 -m whilelang --check testCases/e/E02.txt
Syntax error on line 4, column 13: unexpected character '>'
```

`--ast` prints the syntax tree. The tree shows that `*` is applied before `+`:

```console
$ cat examples/precedence.wl
_x = 1 + 2 * 3;
print(_x);

$ python3 -m whilelang --ast examples/precedence.wl
Program
  Assign _x
    BinaryOp +
      Number 1
      BinaryOp *
        Number 2
        Number 3
  Print
    Variable _x
```

## Usage

```
python3 -m whilelang program.wl           # run the program
python3 -m whilelang --check program.wl   # only check it: prints "ok" or an error
python3 -m whilelang --ast program.wl     # print the syntax tree
```

The exit status is 0 on success and 1 on any error. Error messages go to standard error. Pressing Ctrl+C stops an endless loop with the message `Interrupted` (exit status 130).

`pip install .` also installs a `whilelang` command that does the same thing.

The [`examples`](examples) folder has three programs: `factorial.wl` (20!), `fibonacci.wl` (the first 10 Fibonacci numbers) and `primes.wl` (the primes below 30). It also has the two demo programs above: `undefined_variable.wl` and `precedence.wl`.

To run the tests:

```
python3 -m pip install pytest
python3 -m pytest
```

GitHub Actions runs the tests on Python 3.10, 3.11, 3.12 and 3.13.

## The language

```
_n = 5;                      variables start with "_" and need no declaration
_x = (_n + 1) * -2.5;        + - * /, brackets, signed and decimal numbers
while (_x < 0) {             conditions compare with == != < <=
    _x = _x + 1;
    print(_x);
}
while (0 < 1) { break; }     break leaves the innermost loop
```

Whitespace and indentation are ignored. Numbers are written like `10` or `10.3`. A `+` or `-` sign is only allowed directly before a number, so `-5` and `1 - -5` are valid, but `-_x` and `--5` are not.

### Grammar

This is the coursework grammar in BNF. The only addition is the `<Print>` statement.

```
<StmtList>   ::= <Stmt> <StmtList> | ""
<Stmt>       ::= <Assignment> | <WhileLoop> | "break" ";" | <Print>
<Assignment> ::= <Identifier> "=" <Expr> ";"
<WhileLoop>  ::= "while" "(" <Condition> ")" "{" <StmtList> "}"
<Print>      ::= "print" "(" <Expr> ")" ";"
<Condition>  ::= <Expr> <RelOp> <Expr>
<RelOp>      ::= "==" | "!=" | "<" | "<="
<Expr>       ::= <Term> <ExprTail>
<ExprTail>   ::= "+" <Term> <ExprTail> | "-" <Term> <ExprTail> | "+" <Expr> | ""
<Term>       ::= <Factor> <TermTail>
<TermTail>   ::= "*" <Factor> <TermTail> | "/" <Factor> <TermTail> | ""
<Factor>     ::= <Identifier> | <Number> | "(" <Expr> ")"
<Identifier> ::= "_" <AlphaNum>
<Number>     ::= <Sign> <Digits> | <Digits>
<Sign>       ::= "+" | "-"
```

`<AlphaNum>` is one or more ASCII letters or digits. `<Digits>` is a number such as `10` or `10.3`.

## Design

The program goes through four stages:

```
source text --lexer--> tokens --parser--> syntax tree --interpreter--> output
```

| File | Role |
|---|---|
| [`whilelang/lexer.py`](whilelang/lexer.py) | Reads the text one character at a time and makes a list of tokens. Each token records its line and column. |
| [`whilelang/parser.py`](whilelang/parser.py) | Checks that brackets are balanced, then parses the tokens into a tree, with one method per grammar rule. |
| [`whilelang/nodes.py`](whilelang/nodes.py) | Defines the tree's node types as dataclasses, and the `--ast` printer. |
| [`whilelang/interpreter.py`](whilelang/interpreter.py) | Runs the tree by walking it recursively. |
| [`whilelang/errors.py`](whilelang/errors.py) | Defines the error classes, which carry a line and column. |
| [`whilelang/cli.py`](whilelang/cli.py) | Handles the command line. It is the only place that catches errors and prints them. |

The main design decisions:

- **A hand-written lexer.** The coursework used Python's `tokenize` module. It applied Python's indentation rules to this language, and it could not say where an unbalanced bracket was. The new lexer is a short loop with no such problems.
- **One token of lookahead, no backtracking.** Every alternative in the grammar starts with a different token, so the parser always knows which rule to use by looking at the next token. `ExprTail` has two alternatives that both start with `+`, but they produce the same strings. So `Expr` and `Term` are written as loops, which also makes `1 - 2 - 3` mean `(1 - 2) - 3`.
- **Precedence comes from the grammar.** `Term` handles `*` and `/` before `Expr` sees `+` and `-`.
- **Errors are found as early as possible.** `break` outside a loop is rejected by the parser, so `--check` reports it without running the program. Undefined variables and division by zero can only be found while the program runs.
- **`break` is a return value, not an exception.** Running a statement returns `True` when it reaches `break`. The loop that runs the statements stops there, and the nearest `while` loop ends.
- **No Python tracebacks.** All errors in a program are `LangError` exceptions. The command line catches them, as well as unreadable files, programs nested too deeply and Ctrl+C, and prints a single line.

## Limitations

- **Small language.** There is no `if`, no `>` or `>=`, no `and`/`or`, no strings and no functions. An `if` can be written as a loop that ends with `break`, as in [`examples/primes.wl`](examples/primes.wl).
- **Only the first error is reported.** The parser stops at the first mistake and does not try to recover. A bad character is reported before any grammar error, because the whole file is turned into tokens before parsing starts.
- **Numbers are Python numbers.** Integers have no size limit, but `/` always gives a float (`7 / 2` is `3.5`, `6 / 3` is `2.0`), and floats have rounding errors (`0.1 + 0.2` prints `0.30000000000000004`).
- **Nesting depth.** The parser and the interpreter use recursion, so about 330 levels of nested brackets or loops reach Python's recursion limit. This is reported as `Error: the program is nested too deeply` rather than crashing.
