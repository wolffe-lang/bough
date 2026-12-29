"""Ordinary fixture: the scenario opens each echo client in order."""

import subprocess
import sys
from pathlib import Path
import time


def main():
    first, second, binary = sys.argv[1:4]
    children = []
    try:
        for marker in (first, second):
            deadline = time.monotonic() + 20
            while not Path(marker).is_file():
                if time.monotonic() >= deadline:
                    raise SystemExit(f'window fixture did not receive {Path(marker).name}')
                time.sleep(0.02)
            children.append(subprocess.Popen([binary, 'echo'], stdin=subprocess.DEVNULL))
        for child in children:
            child.wait(timeout=45)
    finally:
        for child in children:
            if child.poll() is None:
                child.terminate()
                try:
                    child.wait(timeout=2)
                except subprocess.TimeoutExpired:
                    child.kill()
                    child.wait()


if __name__ == '__main__':
    main()
