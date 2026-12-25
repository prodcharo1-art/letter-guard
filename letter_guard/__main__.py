"""Command line: python -m letter_guard letters.json

letters.json is a list of letter bodies (strings). Prints one line per letter
and a summary; exits 1 if any letter fails, so it can gate a print or send step.
"""
import json
import sys

from .check import check_letter


def main(argv=None) -> int:
    argv = argv if argv is not None else sys.argv[1:]
    if not argv:
        print(__doc__.strip())
        return 2
    bodies = json.load(open(argv[0], encoding="utf-8"))
    bad = 0
    for i, body in enumerate(bodies):
        why = check_letter(body)
        if why:
            bad += 1
        print(f"{i + 1:>3}  {'FAIL ' + why if why else 'ok'}")
    print(f"\n{len(bodies) - bad}/{len(bodies)} clean")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
