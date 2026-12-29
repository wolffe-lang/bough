"""Stage four independent mutations of the exact production strip."""

from pathlib import Path
import re
import sys


CASES = {
    'fence': ('test_initial_snapshot_waits_for_the_fence',
              '    if !strip.ready || tile <= 0 || room < tile then return result',
              '    if tile <= 0 || room < tile then return result'),
    'marker': ('test_the_keyboard_marker_changes_without_reordering_the_strip',
               '                focused: e.id == strip.focus,',
               '                focused: false,'),
    'stale': ('test_a_stale_press_never_activates_the_new_occupant',
              '    let saved = strip.pressed\n    strip.pressed = 0\n    if saved == id && live(strip, id) then id else 0',
              '    strip.pressed = 0\n    if live(strip, id) then id else 0'),
    'duplicate': ('test_only_a_changed_visible_picture_can_need_a_commit',
                  r'^pub fn same_picture\(before: Plan, after: Plan\) -> bool \{.*?^\}',
                  'pub fn same_picture(_before: Plan, _after: Plan) -> bool {\n    false\n}'),
}


def main():
    src, out = map(Path, sys.argv[1:3])
    fixture = (src / 'desktop/window_strip_test.lu').read_text()
    module = src / 'desktop/window_strip/window_strip.lu'
    original = module.read_text()
    for name, (row, precise, broken) in CASES.items():
        folder = out / name
        module_dir = folder / 'window_strip'
        module_dir.mkdir(parents=True)
        text = original
        if name == 'duplicate':
            text, count = re.subn(precise, broken, text, flags=re.M | re.S)
            if count != 1:
                raise ValueError(f'{name}: expected one mutation site')
        else:
            if text.count(precise) != 1:
                raise ValueError(f'{name}: expected one mutation site')
            text = text.replace(precise, broken, 1)
        (module_dir / 'window_strip.lu').write_text(text)
        match = re.search(rf'^fn {row}\(\) \{{.*?^\}}', fixture, flags=re.M | re.S)
        if not match:
            raise ValueError(f'{name}: missing test row {row}')
        (folder / 'window_strip_test.lu').write_text(f'use window_strip\n\n{match[0]}\n')
        print(f'{name} {row}')


if __name__ == '__main__':
    main()
