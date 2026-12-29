"""Headless check of a pinned Hollow when no session manager is present."""

import importlib.util
import os
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
READY = 'BOUGH launch ready'
FOCUS = 'BOUGH launch retained ordinary focus'
DONE = 'BOUGH launch status expired'


def crop(path, left, right, top=6, bottom=26):
    """Decode only a bounded part of the screenshot, never expand an entire frame."""
    rows = []
    with path.open(encoding='ascii') as source:
        if source.readline().strip() != 'px 1024 769':
            raise ValueError(f'{path.name} has unexpected dimensions')
        for y in range(bottom):
            data = source.readline().split()
            if y < top:
                continue
            row = []
            x = 0
            for run in data:
                count, colour = run.split('*', 1) if '*' in run else ('1', run)
                n = int(count)
                if n < 1 or x + n > 1024 or len(colour) != 6:
                    raise ValueError(f'{path.name} has an invalid pixel run')
                overlap = min(x + n, right) - max(x, left)
                if overlap > 0:
                    row.extend([colour] * overlap)
                x += n
            if x != 1024:
                raise ValueError(f'{path.name} has an incomplete row')
            rows.append(tuple(row))
    return tuple(rows)


def run(server, canopy, ordinary, work):
    spec = importlib.util.spec_from_file_location('bough_first_light', HERE / 'run.py')
    rig = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(rig)
    display = work / 'display'
    if len(os.fsencode(display / 'mem' / ('x' * 32))) > 108:
        raise ValueError('launch scratch path is too long for the display socket or pool')
    catalogue, home = work / 'apps', work / 'home'
    catalogue.mkdir()
    home.mkdir()
    (catalogue / 'hollow.aurora-app').write_text('aurora-app 1\nunit = hollow\nname = Hollow\n', encoding='ascii')
    scenario = work / 'scenario'
    gate = work / 'open-fixture'
    before, outside, rejected, settled = (work / name for name in ('before', 'outside', 'rejected', 'settled'))
    scenario.write_text(f'''limit 5000
wait shell 1
wait panels 1
say {READY}
wait windows 1
type before
wait title before
screen 400 350
save {before}
screen 128 16
press left
screen 130 60
pause 90
release left
screen 400 350
pause 150
save {outside}
screen 128 16
press left
screen 130 60
pause 90
screen 128 16
pause 90
release left
screen 400 350
pause 250
save {rejected}
type still
wait title beforestill
wait windows 1
say {FOCUS}
pause 4300
save {settled}
wait shell 1
say {DONE}
close 1
wait windows 0
''', encoding='ascii')
    if any(c.isspace() for path in (canopy, catalogue) for c in str(path)):
        raise ValueError('headless shell arguments cannot have whitespace')
    trace, stdout, stderr = (work / name for name in ('trace', 'stdout', 'stderr'))
    env = dict(os.environ, HOME=str(home), SHELL='/bin/sh', LC_ALL='C', CANOPY_CLOCK='off',
               CANOPY_FIRST_LIGHT_TRACE=str(trace))
    env.pop('HORIZON_FD', None)
    env.pop('HORIZON_SOCKET', None)
    command = [str(server), '--screen', '1024x769', '--scenario', str(scenario),
               '--shell', f'{canopy} --catalogue {catalogue}', str(display), '--',
               sys.executable, '-I', '-B', str(HERE / 'gate.py'), str(gate), str(ordinary)]
    with stdout.open('x') as out, stderr.open('x') as err:
        proc = subprocess.Popen(command, cwd=work, env=env, stdin=subprocess.DEVNULL, stdout=out, stderr=err)
        try:
            rig.wait_for_stage(proc, stdout, READY)
            identity = rig.owned_shutdown.capture(trace)
            gate.touch(exist_ok=False)
            status = proc.wait(timeout=20)
            seen = rig.read(stdout)
            if FOCUS not in seen:
                raise ValueError('focus-unchanged: typing after the click did not remain with the ordinary window')
            if status != 0 or DONE not in seen:
                raise ValueError('unavailable: the headless scenario did not reach the expired status')
            lines, _reaped = rig.owned_shutdown.finish(trace, identity)
            kinds = [line.split()[2] for line in lines[1:]]
            if 'keyboard' in kinds:
                raise ValueError('focus-unchanged: a keyboard event reached Bough')
            if crop(before, 96, 184) != crop(rejected, 96, 184):
                raise ValueError('unavailable: the pin did not return to its resting picture')
            rule = crop(before, 95, 184, 4, 5)[0]
            if rule[0] == rule[1] or any(colour != rule[1] for colour in rule[1:]):
                raise ValueError('unavailable: no pin border was drawn before launch')
            if crop(before, 190, 438) != crop(outside, 190, 438):
                raise ValueError('release-outside: releasing outside the button changed launch feedback')
            if kinds.count('launch-request') != 1:
                raise ValueError('drag-back: expected exactly one request after returning to the button')
            if crop(before, 350, 415) == crop(rejected, 350, 415):
                raise ValueError('unavailable: the rejected click showed no status')
            if crop(before, 350, 415) != crop(settled, 350, 415):
                raise ValueError('unavailable: the status did not go away')
            if kinds.count('timer') != 1:
                raise ValueError('idle-wakes: clock off requires exactly one status expiry wake')
        except (OSError, ValueError, subprocess.SubprocessError):
            rig.diagnostics(stdout, stderr, trace)
            raise
        finally:
            rig.finish(proc)
    print('PASS launch-headless.release-outside')
    print('PASS launch-headless.drag-back-one-request')
    print('PASS launch-headless.focus-unchanged')
    print('PASS launch-headless.unavailable')
    print('PASS launch-headless.idle-wakes')


def main():
    server, canopy, ordinary, scratch = (Path(p).resolve() for p in sys.argv[1:5])
    with tempfile.TemporaryDirectory(prefix='bl-', dir=scratch) as directory:
        run(server, canopy, ordinary, Path(directory))


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        raise SystemExit(f'FAIL launch-headless.{exc}') from exc
