"""Command line interface for saved identifiers."""

import json
import os
import sys

from . import evaluate


def main(argv=None):
    if argv is None:
        argv = sys.argv[1:]
    if len(argv) != 1 or (argv[0].startswith("-") and argv[0] not in ("-", "-h", "--help")):
        sys.stderr.write("usage: s10-check <file>\n")
        return 2
    if argv[0] in ("-h", "--help"):
        sys.stdout.write("s10-check: check one saved S10 identifier\nusage: s10-check <file>\n")
        return 0
    path = argv[0]
    try:
        mode = os.lstat(path).st_mode
        if (mode & 0o170000) == 0o120000:
            sys.stdout.write("symlink: " + json.dumps(path)[1:-1] + "\n")
            return 1
        with open(path, "rb") as source:
            line = evaluate(source.read(65))
    except OSError:
        line = "error unreadable\n"
    sys.stdout.write(line)
    return 0 if line.startswith("s10 ") else 1


if __name__ == "__main__":
    sys.exit(main())
