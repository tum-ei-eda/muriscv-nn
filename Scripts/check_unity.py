"""Run a Unity executable through its simulator and check the completion summary."""

import re
import subprocess
import sys


def main(command):
    result = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    sys.stdout.buffer.write(result.stdout)
    if result.returncode:
        print(f"Simulator exited with status {result.returncode}", file=sys.stderr)
        return 1

    output = result.stdout.replace(b"\r\n", b"\n").rstrip(b"\n")
    summary = re.search(rb"(?m)^-{23}\n([1-9][0-9]*) Tests 0 Failures ([0-9]+) Ignored *\nOK\Z", output)
    if not summary or int(summary[1]) <= int(summary[2]):
        print("Missing successful Unity completion summary with executed tests", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
