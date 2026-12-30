import sys

from statuswork.cli import run

code, output = run(sys.stdin.read())
sys.stdout.write(output)
sys.exit(code)
