import sys, tokenize, io; # do not edit this line or add imports;
# add your code below, but NO IMPORTS; some code is there as a start, feel free to edit or remove it if you want:

srcFile=sys.argv[1];
try:
    with tokenize._builtin_open(srcFile, 'rb') as f: tokList=list(tokenize.tokenize(f.readline))
except tokenize.TokenError: # tokenizer hit end of file with brackets not balanced
    print("Error: brackets are not balanced: a '(' or '{' is never closed, or a ')' or '}' has no opening partner")
    sys.exit(1)
except SyntaxError as e: # e.g. IndentationError from inconsistent indentation
    print("Error on line", str(e.lineno) + ":", e.msg)
    sys.exit(1)

# should be runnable with: python3 solution.py sourceCode.txt

# abort exactly on the input strings which are not in the language. When the input is a sentence, the program should print ‘ok’.
# Otherwise, it should print useful error messages about why an input string is not a sentence or a
# sentential form.

# Cutting blank spaces from tokens, and adding an end to easily know when a file is done
tokens = []
lines = [] # line number of each token, same index as in tokens
for t in tokList:
    if t.type != tokenize.ENCODING and t.string.strip() != "":
        tokens.append(t.string)
        lines.append(t.start[0]) # t.start is (line, column)
tokens.append("end of file")
lines.append(lines[-1] if lines else 1) # end of file sits on the last line

# helper functions

position = 0

def peek():
    return tokens[position]

def advance():
    global position
    position += 1
    
# prints error and stops
def fail(wanted):
    line = lines[position]
    # the tokenizer splits a nonterminal like <Stmt> into '<', 'Stmt', '>'
    if peek() == "<" and position + 2 < len(tokens) and tokens[position + 1].isidentifier() and tokens[position + 2] == ">":
        print("Error on line", str(line) + ": found nonterminal <" + tokens[position + 1] + ">, so this is a sentential form, not a sentence")
    else:
        print("Error on line", str(line) + ": expected", wanted, "but found", peek())
    sys.exit(1)
    
# if token is here move on, if not fail
def expect(wanted):
    if peek() == wanted:
        advance()
    else:
        fail(wanted)
     
# Grammar rules

def parseAssignment(): # whole line
    parseIdentifier()
    expect("=")
    parseExpr()
    expect(";")
    
def parseIdentifier(): # identify name of variable
    if peek()[0] == "_" and peek()[1:].isalnum():
        advance()
    else:
        fail("a name starting with _")
        
def parseFactor(): # calculations to get value
    if peek()[0] == "_": # if its a var name
        parseIdentifier()
    elif peek().replace(".", "", 1).isdigit(): # if its a number
        advance()
    elif peek() == "(": # bracketed expression, e.g. (_a + _b)
        advance()
        parseExpr()
        expect(")")
    elif peek() in ("+", "-"): # sign in front of a number, e.g. -111 or +10.3 (grammar: <Number> ::= <Sign> <Digits>)
        advance()
        if peek().replace(".", "", 1).isdigit(): # only one sign, and only before a number
            advance()
        else:
            fail("a number after the sign")
    else: # if its not a number, a name or a bracket, it fails
        fail("a name, a number or '('")
        
def parseExpr(): # To parse a whole expression.
    parseTerm()
    while peek() in ("+", "-"):
        advance()
        parseTerm()
        
def parseTerm():
    parseFactor()
    while peek() in ("*", "/"):
        advance()
        parseFactor()
        
# chooses the statement type from the next token
def parseStmt():
    if peek()[0] == '_':
        parseAssignment()
    elif peek() == 'while':
        parseWhileLoop()
    elif peek() == 'break':
        expect('break')
        expect(';')
    else:
        fail("a statement")
        
        
def parseStmtList():
    while peek() != 'end of file' and peek() != "}":
        parseStmt()
        
def parseRelOp():
    if peek() in ('==', '!=', '<', '<='):
        advance()
    else:
        fail('==, !=, < or <=')
        
def parseCondition(): 
    parseExpr()
    parseRelOp()
    parseExpr()

def parseWhileLoop():
    expect("while")
    expect("(")
    parseCondition()
    expect(")")
    expect("{")
    parseStmtList()
    expect("}")


# before parsing, scan every token for a nonterminal like <Stmt> (split by the tokenizer into '<', 'Stmt', '>')
# this has to happen first: during parsing, the '<' could be read as the less-than operator and the nonterminal missed
NONTERMINALS = ("StmtList", "Stmt", "Assignment", "WhileLoop", "Condition", "RelOp", "Expr", "Term", "Factor", "Identifier", "Number")
for i in range(len(tokens) - 2):
    if tokens[i] == "<" and tokens[i + 1] in NONTERMINALS and tokens[i + 2] == ">":
        print("Error on line", str(lines[i]) + ": found nonterminal <" + tokens[i + 1] + ">, so this is a sentential form, not a sentence")
        sys.exit(1)

parseStmtList()
expect("end of file")
print("ok")

    
