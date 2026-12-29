"""Track the real Canopy identity across a session owner's bounded shutdown."""

from pathlib import Path
import platform
import re
import subprocess
import time


def process(pid):
    """Return the process state and start identity, or None when already reaped."""
    if platform.system() == 'Linux':
        try:
            stat = (Path('/proc') / str(pid) / 'stat').read_text(encoding='ascii')
        except FileNotFoundError:
            return None
        fields = stat.rsplit(')', 1)[1].split()
        return fields[0], fields[19]
    if platform.system() == 'Darwin':
        result = subprocess.run(['/bin/ps', '-p', str(pid), '-o', 'state=', '-o', 'lstart='],
                                capture_output=True, text=True, timeout=3)
        if result.returncode == 1 and not result.stdout.strip():
            return None
        result.check_returncode()
        state, started = result.stdout.strip().split(maxsplit=1)
        return state, started
    raise ValueError('no Canopy identity check for this host')


def capture(path):
    lines = path.read_text(encoding='utf-8').splitlines()
    header = re.fullmatch(r'BOUGH_TRACE 1 ([1-9][0-9]*)', lines[0]) if lines else None
    if not header:
        raise ValueError('invalid Canopy trace header')
    pid = int(header[1])
    state = process(pid)
    if state is None or state[0][0] in 'ZXx':
        raise ValueError('Canopy was no longer live when the bar mapped')
    return pid, state[1]


def finish(path, identity):
    """Use a real trailer, or verify the sampled panel exited and the raw log is complete."""
    pid, started = identity
    stop = time.monotonic() + 8
    while time.monotonic() < stop:
        raw = path.read_bytes()
        if raw.endswith(b'\n'):
            lines = raw.decode('utf-8').splitlines()
            if lines and lines[-1].endswith(' end 0 0'):
                return lines, False
            now = process(pid)
            if now is None or now[1] != started or now[0][0] in 'ZXx':
                # Read again after observing exit, so no bytes can still arrive.
                raw = path.read_bytes()
                if not raw.endswith(b'\n'):
                    raise ValueError('the killed panel left an incomplete trace record')
                return raw.decode('utf-8').splitlines(), True
        time.sleep(0.05)
    raise ValueError('Bough did not finish its trace or exit after Horizon ended')
