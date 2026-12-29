"""Headless named row for real Bough title-strip activation on the #93 server."""

import importlib.util
import os
from pathlib import Path
import subprocess
import sys
import tempfile


HERE = Path(__file__).resolve().parent


def main():
    server, canopy, steady, scratch = (Path(p).resolve() for p in sys.argv[1:5])
    spec = importlib.util.spec_from_file_location('first_light_run', HERE / 'run.py')
    rig = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(rig)
    first = 'BOUGH window-list start-rear'
    second = 'BOUGH window-list start-front'
    seen = 'BOUGH window-list focused-and-raised'
    with tempfile.TemporaryDirectory(prefix='w-', dir=scratch) as path:
        work = Path(path)
        display = work / 'display'
        if len(os.fsencode(display / 'mem' / ('x' * 32))) > 108:
            raise ValueError('window-list scratch path is too long for the display socket or pool')
        marks = [work / 'rear', work / 'front']
        scenario = work / 'scenario'
        # The first tile starts between x=100 and x=160 at scale 1. Window
        # contents overlap at (400,350). The second click independently
        # checks who was raised, rather than only who had the keyboard.
        scenario.write_text(f'''limit 8000
wait shell 1
wait panels 1
say {first}
wait windows 1
type rear
wait title rear
say {second}
wait windows 2
type front
wait title front
wait picture
pause 150
screen 160 16
click left
pause 150
type picked
wait title rearpicked
screen 400 350
click left
pause 150
type raised
wait title rearpickedraised
say {seen}
close 1
close 2
wait windows 0
''', encoding='utf-8')
        stdout = work / 'stdout'
        stderr = work / 'stderr'
        trace = work / 'trace'
        env = dict(os.environ, HOME=path, SHELL='/bin/sh', CANOPY_CLOCK='off', CANOPY_FIRST_LIGHT_TRACE=str(trace))
        env.pop('HORIZON_FD', None)
        env.pop('HORIZON_SOCKET', None)
        command = [str(server), '--screen', '1024x769', '--scenario', str(scenario),
                   '--shell', str(canopy), str(display), '--', sys.executable, '-I', '-B',
                   str(HERE / 'window-list-echo-pair.py'), *(str(m) for m in marks), str(steady)]
        with stdout.open('x') as out, stderr.open('x') as err:
            proc = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=out, stderr=err, env=env)
            try:
                rig.wait_for_stage(proc, stdout, first)
                identity = rig.owned_shutdown.capture(trace)
                marks[0].touch(exist_ok=False)
                rig.wait_for_stage(proc, stdout, second)
                marks[1].touch(exist_ok=False)
                if proc.wait(timeout=30) != 0 or seen not in rig.read(stdout):
                    raise ValueError('clicking the rear tile did not focus and raise its window')
                lines, reaped = rig.owned_shutdown.finish(trace, identity)
                reader_spec = importlib.util.spec_from_file_location('strip_trace', HERE / 'trace.py')
                reader = importlib.util.module_from_spec(reader_spec)
                reader_spec.loader.exec_module(reader)
                _, records = reader.first_light(lines, owner_reaped=reaped)
                if not any(kind == 'list-commit' for _, kind in records):
                    raise ValueError('the window strip never drew a visible change')
            except (ValueError, OSError, subprocess.SubprocessError):
                rig.diagnostics(stdout, stderr, trace)
                raise
            finally:
                rig.finish(proc)
    print('PASS window-list.focus-and-stack')


if __name__ == '__main__':
    try:
        main()
    except (ValueError, OSError, subprocess.SubprocessError) as exc:
        raise SystemExit(f'FAIL window-list.focus-and-stack: {exc}') from exc
