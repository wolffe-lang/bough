"""Actually open one Hollow process and its window from the Bough launcher."""

import importlib.util
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
START = 'BOUGH launcher ready for its manager'
MAPPED = 'BOUGH launcher mapped Hollow with its own title'


def fixture_script(path, commands):
    path.write_text('#!/bin/sh\nset -eu\n' + '\n'.join(commands) + '\n', encoding='utf-8')
    path.chmod(0o700)


def main(server, canopy, manager, hollow, descriptor, scratch):
    uid = os.getuid()
    if uid == 0 or uid != os.geteuid():
        raise ValueError('this witness must run as the designated non-root session account')
    spec = importlib.util.spec_from_file_location('bough_first_light', HERE / 'run.py')
    rig = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(rig)
    pixels_spec = importlib.util.spec_from_file_location('bough_launch_pixels', HERE / 'launch-headless.py')
    pixels = importlib.util.module_from_spec(pixels_spec)
    pixels_spec.loader.exec_module(pixels)
    with tempfile.TemporaryDirectory(prefix='bh-', dir=scratch) as directory:
        work = Path(directory)
        display, apps, programs, home = (work / word for word in ('d', 'apps', 'programs', 'home'))
        if len(os.fsencode(display / 'mem' / ('x' * 32))) > 108:
            raise ValueError('launch scratch path is too long for a socket or pool')
        if any(c.isspace() for path in (canopy, apps) for c in str(path)):
            raise ValueError('the headless shell arguments cannot contain whitespace')
        for path in (apps, programs, home):
            path.mkdir()
        shutil.copyfile(descriptor, apps / 'hollow.aurora-app')
        children = work / 'children'
        fixture_script(programs / 'hollow', [
            f'printf "%s %s\\n" "$$" "$(id -u)" >> {shlex.quote(str(children))}',
            'exec ' + shlex.join([str(hollow), '--history', 'none', '-e', '/bin/cat']),
        ])
        manager_command = work / 'manager'
        fixture_script(manager_command, [
            'exec ' + shlex.join([str(manager), '--catalogue', str(apps), '--programs', str(programs)]),
        ])
        # Give the authenticated manager its own start turn before any clicks. A deliberately
        # absent Glade gets a click first; that cannot cause a start.
        scenario = work / 'scenario'
        empty, titled = (work / name for name in ('before-hollow', 'titled-hollow'))
        scenario.write_text(f'''limit 6000
wait shell 1
wait panels 1
say {START}
pause 350
screen 210 16
click left
pause 100
wait windows 0
screen 400 350
save {empty}
screen 128 16
click left
wait app hollow
wait title hollow
wait windows 1
screen 400 350
pause 300
save {titled}
say {MAPPED}
wait windows 1
close 1
wait windows 0
''', encoding='utf-8')
        trace, stdout, stderr = (work / name for name in ('trace', 'stdout', 'stderr'))
        env = dict(os.environ, HOME=str(home), SHELL='/bin/sh', LC_ALL='C', CANOPY_CLOCK='off',
                   CANOPY_FIRST_LIGHT_TRACE=str(trace))
        env.pop('HORIZON_FD', None)
        env.pop('HORIZON_SOCKET', None)
        command = [str(server), '--screen', '1024x769', '--scenario', str(scenario),
                   '--manager', str(manager_command), '--shell', f'{canopy} --catalogue {apps}', str(display)]
        with stdout.open('x') as out, stderr.open('x') as err:
            proc = subprocess.Popen(command, cwd=work, env=env, stdin=subprocess.DEVNULL, stdout=out, stderr=err)
            try:
                rig.wait_for_stage(proc, stdout, START)
                identity = rig.owned_shutdown.capture(trace)
                rig.wait_for_stage(proc, stdout, 'horizon-manager: ready')
                rig.wait_for_stage(proc, stdout, MAPPED)
                if proc.wait(timeout=20) != 0:
                    raise ValueError('Hollow did not stay open as one window and close normally')
                rows = children.read_text(encoding='ascii').splitlines()
                if len(rows) != 1:
                    raise ValueError(f'expected exactly one owned Hollow process, saw {len(rows)}')
                pid, child_uid = map(int, rows[0].split())
                if pid <= 1 or child_uid != uid:
                    raise ValueError('Hollow did not start under the designated account')
                lines, _reaped = rig.owned_shutdown.finish(trace, identity)
                kinds = [line.split()[2] for line in lines[1:]]
                if 'keyboard' in kinds:
                    raise ValueError('a keyboard event reached Bough')
                if kinds.count('launch-request') != 1:
                    raise ValueError('no single outbound start request was observed')
                # The only window is genuinely titled hollow. Its focused title tile uses the
                # fixture theme's blue fill and white ink, unlike a launch status or the bar's name.
                # The title lane can still be in either position if the independent receipt lags.
                def title_tile_in(picture):
                    for left in (214, 462):
                        colours = {pixel for row in pixels.crop(picture, left, left + 48, 7, 24) for pixel in row}
                        if {'2476d8', 'ffffff'} <= colours:
                            return True
                    return False

                if title_tile_in(empty) or not title_tile_in(titled):
                    raise ValueError('the only window had title hollow but its focused title tile did not appear')
                if kinds.count('launch-started') != 1:
                    raise ValueError('no single matching successful launch receipt was observed')
            except (OSError, ValueError, subprocess.SubprocessError):
                rig.diagnostics(stdout, stderr, trace)
                raise
            finally:
                rig.finish(proc)
    print('PASS launch-headless.hollow-one-process-and-window')
    print('PASS launch-headless.hollow-real-title')


if __name__ == '__main__':
    try:
        main(*(Path(name).resolve() for name in sys.argv[1:7]))
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        raise SystemExit(f'FAIL launch-headless.hollow-one-process-and-window: {exc}') from exc
