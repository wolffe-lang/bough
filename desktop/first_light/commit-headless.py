"""End Session against the pinned server with a program that is asked first: once it has agreed, the bar says that it is
closing and has no Cancel."""

import importlib.util
import os
from pathlib import Path
import shlex
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent

# The probe agrees 1.8 s after it is asked: one picture before that, one after.
SCENARIO = r'''limit 8000
wait shell 1
wait panels 2
pause 300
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
save {asked}
pause 3000
save {committed}
key super+m
wait panels 3
type \n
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
    output = work / 'output'
    shell = work / 'shell'
    shell.write_text('#!/bin/sh\n'
                     f'until grep -qs "horizon-manager: ready" {shlex.quote(str(output))}; do sleep 0.05; done\n'
                     'exec ' + shlex.join([str(canopy), '--catalogue', str(apps)]) + '\n')
    shell.chmod(0o700)
    executable(programs / 'hollow', probe, state)
    pictures = {name: work / name for name in ('asked', 'committed')}
    scenario = work / 'scenario'
    scenario.write_text(SCENARIO.format(**pictures))
    env = {'HOME': str(home), 'SHELL': '/bin/sh', 'LC_ALL': 'C', 'PATH': '/usr/bin:/bin', 'CANOPY_CLOCK': 'off',
           'CANOPY_FIRST_LIGHT_TRACE': str(work / 'trace')}
    command = [str(server), '--screen', '1024x769', '--scenario', str(scenario), '--manager', str(wrapper),
               '--shell', str(shell), str(work / 'display')]
    with output.open('w') as log:
        got = subprocess.run(command, cwd=work, env=env, stdin=subprocess.DEVNULL, stdout=log,
                             stderr=subprocess.STDOUT, timeout=150)
    said = output.read_text(errors='replace')
    for extra in (work / 'trace', home / '.local/state/aurora/programs/hollow.log'):
        if extra.exists():
            said += f'\n--- {extra.name} ---\n{extra.read_text(errors="replace")[-1500:]}'
    if got.returncode != 0 or 'ending-now' not in said or 'not-ended' in said:
        raise ValueError(f'end-now: status {got.returncode}: {said[-4000:]}')
    if not (state / 'told').exists():
        raise ValueError(f'commit: the program was never told to close: {said[-4000:]}')
    bar = {name: launch.crop(path, 96, 600, 4, 28) for name, path in pictures.items()}
    if bar['asked'] == bar['committed']:
        raise ValueError('commit: the bar says the same after every window agreed as before')
    print('PASS commit-headless.closing-is-said-and-end-now-ends')


def main():
    server, canopy, manager, probe, scratch = (Path(p).resolve() for p in sys.argv[1:6])
    with tempfile.TemporaryDirectory(prefix='bc-', dir=scratch) as directory:
        run(server, canopy, manager, probe, Path(directory))


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        raise SystemExit(f'FAIL commit-headless.{exc}') from exc
