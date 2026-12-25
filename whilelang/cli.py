"""The command line: run, check or print the tree of a program file."""

import argparse
import sys

from .errors import LangError
from .interpreter import Interpreter
from .nodes import format_tree
from .parser import parse


def main(argv: list[str] | None = None) -> int:
    """Run the command line and return the exit status (0 = success)."""
    arguments = argparse.ArgumentParser(
        prog="whilelang", description="Run a program written in the while language."
    )
    mode = arguments.add_mutually_exclusive_group()
    mode.add_argument(
        "--check", action="store_true", help="only check the program: print 'ok' or an error"
    )
    mode.add_argument("--ast", action="store_true", help="print the syntax tree, do not run")
    arguments.add_argument("file", help="the program to run")
    args = arguments.parse_args(argv)

    try:
        with open(args.file, encoding="utf-8") as file:
            source = file.read()
        program = parse(source)
        if args.check:
            print("ok")
        elif args.ast:
            print(format_tree(program))
        else:
            Interpreter().run(program)
    except LangError as error:
        return fail(str(error))
    except OSError as error:  # missing file, a directory, no permission
        return fail(f"Error: cannot read {args.file}: {error.strerror}")
    except UnicodeDecodeError:
        return fail(f"Error: {args.file} is not UTF-8 text")
    except RecursionError:  # Python's call stack is full
        return fail("Error: the program is nested too deeply")
    except KeyboardInterrupt:  # Ctrl+C, e.g. to stop an endless loop
        return fail("Interrupted", status=130)
    return 0


def fail(message: str, status: int = 1) -> int:
    print(message, file=sys.stderr)
    return status
