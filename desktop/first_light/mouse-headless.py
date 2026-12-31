"""The wolf's menu and End Session with the mouse alone, against the pinned
server. The one key that is pressed is Escape in the open menu.

The wolf opens and closes its menu. About opens and closes. A press on the
wolf that is let go on an item chooses it. Two clicks in one place never end
the session, and neither does a press that is let go elsewhere."""

from pathlib import Path
import shlex
import subprocess
import sys
import tempfile

# The screen is 1024 by 769 points. The bar keeps 32 of it and the dock 80, so
# the sheet of 340 by 104 stands at 342, 308 and its answers at a height of 380.
# The menu of 184 by 64 stands under the bar and ends with the wolf at 1016.
WOLF = '1002 16'
ABOUT = '920 51'
ENDS = '920 77'
CLOSE = CANCEL = '432 380'
END = '592 380'
BESIDE = '512 380'

SCENARIO = f'''limit 8000
wait shell 1
wait panels 2
pause 500
save {{bare}}
say bar
screen {WOLF}
press left
wait popups 1
release left
pause 300
wait popups 1
save {{menu}}
say opened
click left
wait popups 0
pause 300
wait popups 0
wait panels 2
say closed-by-the-wolf
click left
wait popups 1
pause 200
screen 300 300
click left
wait popups 0
say closed-beside-it
screen {WOLF}
click left
wait popups 1
pause 200
screen {ABOUT}
pause 200
click left
wait popups 0
wait panels 3
pause 300
save {{about}}
screen {CLOSE}
click left
wait panels 2
say about-and-closed
screen {WOLF}
press left
wait popups 1
pause 200
screen {ENDS}
pause 200
release left
wait popups 0
wait panels 3
pause 300
click left
wait panels 2
say asked-by-one-drag-and-a-second-click-cancels
screen {WOLF}
click left
wait popups 1
pause 200
type \\e
wait popups 0
screen {WOLF}
click left
wait popups 1
pause 200
screen {ENDS}
click left
wait panels 3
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

STAGES = ('bar', 'opened', 'closed-by-the-wolf', 'closed-beside-it', 'about-and-closed',
          'asked-by-one-drag-and-a-second-click-cancels', 'let-go-elsewhere')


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
    pictures = {name: work / name for name in ('bare', 'menu', 'about')}
    scenario.write_text(SCENARIO.format(**pictures))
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
    shown = {name: path.read_text().splitlines() for name, path in pictures.items()}
    if shown['menu'][40:90] == shown['bare'][40:90]:
        raise ValueError('opened: there is no menu under the wolf')
    if shown['about'][300:420] == shown['bare'][300:420]:
        raise ValueError('about: there is no sheet')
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
