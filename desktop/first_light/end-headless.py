"""End Session by keyboard against the pinned server, with one program that refuses once."""

import importlib.util
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent

SCENARIO = r'''limit 8000
wait shell 1
wait panels 2
pause 300
save {baseline}
key super+m
wait panels 3
type \e
wait panels 2
key super+m
wait panels 3
type \n\n
wait panels 2
screen 512 724
press left
release left
wait windows 1
pause 500
key super+m
wait panels 3
type \n\t\n
wait panels 2
pause 500
save {refused}
key super+m
wait panels 3
type \n\t\n
wait panels 2
pause 500
key super+m
wait panels 3
type \n
wait panels 2
pause 500
save {stayed}
key super+m
wait panels 3
type \n\t\n
wait panels 2
pause 500
key super+m
wait panels 3
say ending-now
type \t\n
pause 4000
say not-ended
'''


def executable(path, *args):
    path.write_text('#!/bin/sh\nexec ' + shlex.join(map(str, args)) + '\n')
    path.chmod(0o700)


def run(server, canopy, manager, probe, work):
    spec = importlib.util.spec_from_file_location('bough_launch', HERE / 'launch-headless.py')
    launch = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(launch)
    home, apps, programs, state = (work / name for name in ('home', 'apps', 'programs', 'state'))
    for directory in (home, apps, programs, state):
        directory.mkdir()
    (apps / 'hollow.aurora-app').write_text('aurora-app 1\nunit = hollow\nname = Hollow\n', encoding='ascii')
    wrapper = work / 'manager'
    executable(wrapper, manager, '--catalogue', apps, '--programs', programs)
    # A button pressed before the manager has connected is refused, as it should
    # be. The bar is started only once the manager says it is ready, so that the
    # scenario's `wait panels 2`, the bar and the dock, covers both.
    output = work / 'output'
    shell = work / 'shell'
    shell.write_text('#!/bin/sh\n'
                     f'until grep -qs "horizon-manager: ready" {shlex.quote(str(output))}; do sleep 0.05; done\n'
                     'exec ' + shlex.join([str(canopy), '--catalogue', str(apps)]) + '\n')
    shell.chmod(0o700)
    executable(programs / 'hollow', probe, 'app', state, 'decline')
    pictures = {name: work / name for name in ('baseline', 'refused', 'stayed')}
    scenario = work / 'scenario'
    scenario.write_text(SCENARIO.format(**pictures))
    env = {'HOME': str(home), 'SHELL': '/bin/sh', 'LC_ALL': 'C', 'PATH': '/usr/bin:/bin', 'CANOPY_CLOCK': 'off',
           'CANOPY_FIRST_LIGHT_TRACE': str(work / 'trace')}
    command = [str(server), '--screen', '1024x769', '--scenario', str(scenario), '--manager', str(wrapper),
               '--shell', str(shell), str(work / 'display')]
    # One file for both streams: the shell's wrapper reads it while the server runs.
    with output.open('w') as log:
        got = subprocess.run(command, cwd=work, env=env, stdin=subprocess.DEVNULL, stdout=log,
                             stderr=subprocess.STDOUT, timeout=150)
    said = output.read_text(errors='replace')
    # What the bar saw and what the program printed, for a failure.
    for extra in (work / 'trace', home / '.local/state/aurora/programs/hollow.log'):
        if extra.exists():
            said += f'\n--- {extra.name} ---\n{extra.read_text(errors="replace")[-1500:]}'
    if got.returncode != 0 or 'ending-now' not in said or 'not-ended' in said:
        raise ValueError(f'keyboard: status {got.returncode}: {said[-4000:]}')
    if not (state / 'app-ready').exists():
        raise ValueError(f'keyboard: the program never ran: {said[-4000:]}')
    bar = {name: launch.crop(path, 96, 600, 4, 28) for name, path in pictures.items()}
    if bar['refused'] == bar['baseline']:
        raise ValueError('refused: the bar did not say that a program kept the session open')
    if bar['stayed'] == bar['refused'] or bar['stayed'] == bar['baseline']:
        raise ValueError('cancelled: the bar did not say that the session stays open')
    print('PASS end-headless.refusal-then-cancel-then-end-now')


def main():
    server, canopy, manager, probe, scratch = (Path(p).resolve() for p in sys.argv[1:6])
    with tempfile.TemporaryDirectory(prefix='be-', dir=scratch) as directory:
        run(server, canopy, manager, probe, Path(directory))


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        raise SystemExit(f'FAIL end-headless.{exc}') from exc
