"""End Session with the mouse alone, against the pinned server: no key is pressed.

The wolf at the right end of the bar opens and closes the sheet, two clicks in
one place never end the session, and neither does a press that is let go
elsewhere."""

from pathlib import Path
import shlex
import subprocess
import sys
import tempfile

# The screen is 1024 by 769 points. The bar keeps 32 of it and the dock 80, so
# the sheet of 340 by 104 stands at 342, 308 and its answers at a height of 380.
WOLF = '1002 16'
ITEM = CANCEL = '432 380'
END = '592 380'
BESIDE = '512 380'

SCENARIO = f'''limit 8000
wait shell 1
wait panels 2
pause 500
say bar
screen {WOLF}
press left
screen 700 200
release left
pause 300
wait panels 2
screen {WOLF}
click left
wait panels 3
say opened
pause 300
click left
wait panels 2
pause 300
wait panels 2
say closed-by-the-wolf
click left
wait panels 3
pause 300
screen {ITEM}
click left
pause 300
wait panels 3
say asked
click left
wait panels 2
say second-click-cancels
screen {WOLF}
click left
wait panels 3
pause 300
screen {ITEM}
click left
pause 300
screen {END}
press left
screen {BESIDE}
release left
pause 200
press left
screen {END}
release left
pause 200
wait panels 3
say let-go-elsewhere
click left
pause 4000
say not-ended
'''

STAGES = ('bar', 'opened', 'closed-by-the-wolf', 'asked', 'second-click-cancels', 'let-go-elsewhere')


def executable(path, *args):
    path.write_text('#!/bin/sh\nexec ' + shlex.join(map(str, args)) + '\n')
    path.chmod(0o700)


def run(server, canopy, manager, work):
    home, apps, programs = (work / name for name in ('home', 'apps', 'programs'))
    for directory in (home, apps, programs):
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
    scenario = work / 'scenario'
    scenario.write_text(SCENARIO)
    env = {'HOME': str(home), 'SHELL': '/bin/sh', 'LC_ALL': 'C', 'PATH': '/usr/bin:/bin', 'CANOPY_CLOCK': 'off'}
    command = [str(server), '--screen', '1024x769', '--scenario', str(scenario), '--manager', str(wrapper),
               '--shell', str(shell), str(work / 'd')]
    with output.open('w') as log:
        got = subprocess.run(command, cwd=work, env=env, stdin=subprocess.DEVNULL, stdout=log,
                             stderr=subprocess.STDOUT, timeout=120)
    said = output.read_text(errors='replace')
    lines = said.splitlines()
    for stage in STAGES:
        if stage not in lines:
            raise ValueError(f'{stage}: not reached: status {got.returncode}: {said[-3000:]}')
    if got.returncode != 0 or 'not-ended' in lines:
        raise ValueError(f'ends: status {got.returncode}: {said[-3000:]}')
    for stage in STAGES[1:]:
        print(f'PASS mouse-headless.{stage}')
    print('PASS mouse-headless.ends')


def main():
    server, canopy, manager, scratch = (Path(p).resolve() for p in sys.argv[1:5])
    with tempfile.TemporaryDirectory(prefix='bm-', dir=scratch) as directory:
        run(server, canopy, manager, Path(directory))


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        raise SystemExit(f'FAIL mouse-headless.{exc}') from exc
