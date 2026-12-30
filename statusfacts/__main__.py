"""python -m statusfacts: read stdin, write the output, exit with the code."""

import sys

from statusfacts.cli import run


def _main():
    code, output = run(sys.stdin.read())
    sys.stdout.write(output)
    sys.exit(code)


if __name__ == '__main__':
    _main()
