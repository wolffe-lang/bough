"""Start the ordinary fixture only after the scenario sees Bough."""

import os
from pathlib import Path
import sys
import time


gate, client = sys.argv[1:3]
end = time.monotonic() + 45
while not Path(gate).is_file():
    if time.monotonic() >= end:
        raise SystemExit("the bar never opened the ordinary-client gate")
    time.sleep(0.05)
os.execv(client, [client, "echo"])
