"""The dock on a headless screen at one and two pixels a point: the bar has no
program button beside it, resting on an icon shows its name, a click starts
its program, and the keyboard alone starts the other one. Settings stands in
it where it is installed, and a click starts it."""

import importlib.util
import os
from pathlib import Path
import shlex
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent

SCENARIO = r'''limit 20000
wait shell 1
wait panels 2
pause 800
save {before}
screen {x} {y}
pause 1500
save {named}
press left
release left
wait windows 1
pause 500
key super+space
pause 800
type \t\n
wait windows 2
say started
'''


SETTINGS = '''limit 20000
wait shell 1
wait panels 2
pause 800
screen 512 724
pause 300
press left
release left
wait windows 1
say started
'''


def executable(path, *args):
    path.write_text('#!/bin/sh\nexec ' + shlex.join(map(str, args)) + '\n')
    path.chmod(0o700)


def pixels(path, left, right, top, bottom):
    """The colours of a part of a saved screen, row by row."""
    rows = []
    with path.open(encoding='ascii') as source:
        source.readline()
        for y in range(bottom):
            runs = source.readline().split()
            if y < top:
                continue
            row, x = [], 0
            for run in runs:
                count, colour = run.split('*', 1) if '*' in run else ('1', run)
                n = int(count)
                row.extend([colour] * max(0, min(x + n, right) - max(x, left)))
                x += n
            rows.append(tuple(row))
    return tuple(rows)


def settings(server, canopy, manager, probe, work):
    """The only program there is Settings: its icon is in the middle."""
    home, apps, programs, state = (work / name for name in ('home', 'apps', 'programs', 'state'))
    for directory in (home, apps, programs, state):
        directory.mkdir()
    (apps / 'settings.aurora-app').write_text('aurora-app 1\nunit = settings\nname = Settings\n', encoding='ascii')
    executable(programs / 'settings', probe, 'app', state, 'decline')
    wrapper, output, shell, scenario = (work / name for name in ('manager', 'output', 'shell', 'scenario'))
    executable(wrapper, manager, '--catalogue', apps, '--programs', programs)
    shell.write_text('#!/bin/sh\n'
                     f'until grep -qs "horizon-manager: ready" {shlex.quote(str(output))}; do sleep 0.05; done\n'
                     'exec ' + shlex.join([str(canopy), '--catalogue', str(apps)]) + '\n')
    shell.chmod(0o700)
    scenario.write_text(SETTINGS)
    env = {'HOME': str(home), 'SHELL': '/bin/sh', 'LC_ALL': 'C', 'PATH': '/usr/bin:/bin', 'CANOPY_CLOCK': 'off'}
    command = [str(server), '--screen', '1024x769', '--scenario', str(scenario), '--manager', str(wrapper),
               '--shell', str(shell), str(work / 'd')]
    with output.open('w') as log:
        got = subprocess.run(command, cwd=work, env=env, stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT, timeout=120)
    said = output.read_text(errors='replace')
    if got.returncode != 0 or 'started' not in said:
        raise ValueError(f'settings: the click started nothing: status {got.returncode}: {said[-3000:]}')
    print('PASS dock-headless.settings')


def run(server, canopy, manager, probe, scale, work):
    home, apps, programs, state, other = (work / name for name in ('home', 'apps', 'programs', 'state', 'other'))
    for directory in (home, apps, programs, state, other):
        directory.mkdir()
    for unit, name in (('hollow', 'Hollow'), ('glade', 'Glade')):
        (apps / f'{unit}.aurora-app').write_text(f'aurora-app 1\nunit = {unit}\nname = {name}\n', encoding='ascii')
    wrapper = work / 'manager'
    executable(wrapper, manager, '--catalogue', apps, '--programs', programs)
    output = work / 'output'
    shell = work / 'shell'
    # The bar is started once the manager is ready, so that the click is heard.
    shell.write_text('#!/bin/sh\n'
                     f'until grep -qs "horizon-manager: ready" {shlex.quote(str(output))}; do sleep 0.05; done\n'
                     'exec ' + shlex.join([str(canopy), '--catalogue', str(apps)]) + '\n')
    shell.chmod(0o700)
    # Each program notes that it was started before it becomes the probe, so the
    # note is there once its window is. The probe's own note comes after it.
    ran = {name: work / f'ran-{name}' for name in ('hollow', 'glade')}
    for name, store in (('hollow', state), ('glade', other)):
        script = programs / name
        script.write_text(f'#!/bin/sh\necho started >>{shlex.quote(str(ran[name]))}\n'
                          'exec ' + shlex.join([str(probe), 'app', str(store), 'decline']) + '\n')
        script.chmod(0o700)
    before, named = work / 'before', work / 'named'
    # The middle of the first of two icons on a screen of 1024 by 769 points.
    scenario = work / 'scenario'
    scenario.write_text(SCENARIO.format(before=before, named=named, x=486 * scale, y=724 * scale))
    env = {'HOME': str(home), 'SHELL': '/bin/sh', 'LC_ALL': 'C', 'PATH': '/usr/bin:/bin', 'CANOPY_CLOCK': 'off',
           'CANOPY_FIRST_LIGHT_TRACE': str(work / 'trace')}
    command = [str(server), '--screen', f'{1024 * scale}x{769 * scale}', '--scale', f'{scale}/1',
               '--scenario', str(scenario), '--manager', str(wrapper), '--shell', str(shell), str(work / 'd')]
    with output.open('w') as log:
        got = subprocess.run(command, cwd=work, env=env, stdin=subprocess.DEVNULL, stdout=log,
                             stderr=subprocess.STDOUT, timeout=120)
    said = output.read_text(errors='replace')
    if got.returncode != 0 or 'started' not in said:
        raise ValueError(f'scale-{scale}: the click started nothing: status {got.returncode}: {said[-3000:]}')
    starts = {name: len(path.read_text().split()) if path.exists() else 0 for name, path in ran.items()}
    if starts != {'hollow': 1, 'glade': 1}:
        raise ValueError(f'scale-{scale}: the click and the keyboard did not start one of each: {starts}: {said[-3000:]}')
    # Where the bar had its first button, and its border, is bare.
    button = pixels(before, 96 * scale, 184 * scale, 4 * scale, 28 * scale)
    if len({colour for row in button for colour in row}) != 1:
        raise ValueError(f'scale-{scale}: the bar has a program button beside the dock')
    # The room over the plate, where the name of the icon stands.
    part = (434 * scale, 538 * scale, 668 * scale, 692 * scale)
    if pixels(before, *part) == pixels(named, *part):
        raise ValueError(f'scale-{scale}: no name over the icon the pointer rests on')
    print(f'PASS dock-headless.no-button-in-the-bar-{scale}x')
    print(f'PASS dock-headless.name-on-rest-{scale}x')
    print(f'PASS dock-headless.click-starts-{scale}x')
    print(f'PASS dock-headless.keyboard-starts-{scale}x')


def main():
    server, canopy, manager, probe, scratch = (Path(p).resolve() for p in sys.argv[1:6])
    for scale in (1, 2):
        with tempfile.TemporaryDirectory(prefix='bd-', dir=scratch) as directory:
            run(server, canopy, manager, probe, scale, Path(directory))
    with tempfile.TemporaryDirectory(prefix='bd-', dir=scratch) as directory:
        settings(server, canopy, manager, probe, Path(directory))


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        raise SystemExit(f'FAIL dock-headless.{exc}') from exc
