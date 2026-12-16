# Predictive-Recursive-Descent-Parser

A predictive recursive descent parser, written in Python, for a small language of assignments and `while` loops. It was written for the LZSCC.321 Languages and Compilation coursework.

Given a source file, the parser either:

- prints `ok` if the file is a **sentence** of the language, or
- prints an error message giving the line number and the reason the file isn't a sentence, then exits with status 1.

It only recognises the input: it doesn't build a parse tree or run the program.

## How to run

```
python3 solution.py <sourceFile>
```

For example:

```
python3 solution.py testCases/s/p00.txt
```

To run all the test cases:

```
for f in testCases/s/*.txt testCases/e/*.txt; do echo "== $f"; python3 solution.py "$f"; done
```

No packages need to be installed. The file only uses `sys` and `tokenize` from the standard library.

## Grammar

The coursework grammar, in BNF:

```
<StmtList>   ::= <Stmt> <StmtList> | ""
<Stmt>       ::= <Assignment> | <WhileLoop> | "break" ";"
<Assignment> ::= <Identifier> "=" <Expr> ";"
<WhileLoop>  ::= "while" "(" <Condition> ")" "{" <StmtList> "}"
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

- **AlphaNum**: a non-empty string of letters and/or digits, so identifiers look like `_count` or `_x1`.
- **Digits**: an unsigned number, e.g. `10`, `10.3`.

### How the code implements it

The tail rules (`ExprTail`, `TermTail`) and `StmtList` repeat, so the code writes them as `while` loops. In EBNF, where `{ ... }` means "zero or more times" and `[ ... ]` means "optional":

```
StmtList -> { Stmt }
Expr     -> Term { ('+' | '-') Term }
Term     -> Factor { ('*' | '/') Factor }
Factor   -> Identifier | Number | '(' Expr ')'
Number   -> [ '+' | '-' ] Digits
```

`ExprTail` has two alternatives that both start with `+` (`"+" <Term> <ExprTail>` and `"+" <Expr>`), so the grammar isn't LL(1) as written. Both alternatives produce the same strings, so they are merged into a single loop in `parseExpr`.

A sign is only allowed directly before a number, so `-111` and `1 - -1` are valid but `--5`, `-_x` and `-(1)` are not.

Operator precedence comes from the layering. `Term` handles `*` and `/` before `Expr` sees `+` and `-`, so `_x * _y + 5` is read as `(_x * _y) + 5`.

## How it works

1. **Tokenizing.** Python's `tokenize` module splits the file into tokens. Whitespace, newline and indentation tokens are dropped. The line number of each token is kept for error messages, and an `end of file` marker is added at the end.
2. **Nonterminal scan.** Before parsing, every token is checked for a `<`, a nonterminal name and a `>` (the tokenizer splits `<Stmt>` into those three tokens). If one is found, the input is reported as a sentential form. This has to happen before parsing, because during parsing the `<` could be read as the less-than operator.
3. **Parsing.** Each grammar rule has its own function (`parseStmt`, `parseWhileLoop`, `parseExpr`, …). Each function reads its rule from left to right:
   - for a terminal, it calls `expect(...)`, which checks the token and moves past it;
   - for a nonterminal, it calls that rule's function.
4. **Prediction.** The parser chooses which rule to apply by looking only at the next token (one token of lookahead), so it never backtracks. For example, in `parseStmt`:
   - `_` starts an assignment;
   - `while` starts a loop;
   - `break` starts a break statement.

## Error messages

The parser stops at the first error it finds.

| Problem | Example message |
|---|---|
| Unexpected token | `Error on line 4: expected ==, !=, < or <= but found >` |
| Missing `;` at the end of the file | `Error on line 1: expected ; but found end of file` |
| Sign not followed by a number | `Error on line 1: expected a number after the sign but found -` |
| Nonterminal in the input (a sentential form) | `Error on line 1: found nonterminal <Condition>, so this is a sentential form, not a sentence` |
| Unbalanced brackets | `Error: brackets are not balanced: a '(' or '{' is never closed, or a ')' or '}' has no opening partner` |

## Test cases

| Folder | Expected result | Files |
|---|---|---|
| `testCases/s/` | `ok` | `p00.txt`, `p01.txt`, `p02.txt` |
| `testCases/e/` | an error message | `E00.txt`, `E01.txt`, `E02.txt` |

Expected errors:

- **E00, E01**: contain nonterminals (`<Condition>`, `<Stmt>`), so they are sentential forms, not sentences.
- **E02**: uses `>` on line 4, which isn't a relational operator in this grammar.

Tested on Python 3.9.6 (macOS) and Python 3.10.12 (Linux), with the same results.

## Known limitations

Most of these come from using Python's tokenizer for a language that isn't Python.

- **Indentation outside `{ }`.** Python's tokenizer applies Python's indentation rules to statements that aren't inside brackets. So a file whose top-level lines are indented inconsistently is rejected with an indentation error, even though this grammar ignores whitespace. Indentation inside `{ }` isn't affected.
- **Bracket errors have no line number.** Unbalanced brackets are found by the tokenizer before parsing starts, so the message can't say which bracket is wrong. An unclosed `"""` also gets this message.
- **Backslash at the end of a line.** The tokenizer treats it as a line continuation and drops it, so it is accepted.
- **Numbers.** `.5` and `1.` are accepted. `1e5` and numbers with leading zeros, such as `05`, are rejected.
- **Names.** `_a_b` is rejected, because `_` isn't a letter or digit. Non-English letters and digits are accepted.
- **Only the first error is reported.** There is no error recovery.
- **Very deep nesting.** Around 330 nested brackets exceed Python's recursion limit.
- **`break` outside a loop.** `break` is accepted anywhere a statement can appear, including outside a loop. The grammar allows this, and rejecting it would be a check on meaning rather than on syntax.
- **Python 3.12+.** Not tested. `tokenize` was rewritten in 3.12, so the tokenizer-level messages may differ there.
