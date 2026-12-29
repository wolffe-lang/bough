# Bough

Bough is Aurora’s top panel, built in Wolf on Horizon’s shell protocol. This first slice is a passive bar on the primary output. It reserves its top edge, paints with the shared palette and text renderer, and takes neither keyboard focus nor pointer input. The test client acts as Canopy’s shell for a headless session; it is not a second production shell process.

## Build and check

```sh
tools/fetch-deps
tools/build
tools/test
```

`horizon.rev` pins the public Horizon checkout. The toolchain file pins Wolf, its standard library, the interpreter, and Pigment; Horizon carries the text and palette code at that revision. `tools/fetch-deps` checks those pins. An already staged copy of the pinned toolchain can be supplied with `BOUGH_TOOLCHAIN`; the tools still check its compiler version and library revisions. The default is to fetch and verify the pinned releases.

`tools/test` runs the native geometry, placement, recorded-event and trace-parser rows. To include the headless witness, build its two fixture programs with `tools/build --witness` and run `tools/test --headless`. It uses a scratch session, waits for a visible 1024×32 bar on a 1024×769 output, checks the 1024×737 work area through the ordinary window’s 678×447 content, and verifies that clicking the bar leaves typed text with that window. The opt-in recorder checks that no keyboard event also arrived at the passive bar. The Linux and macOS CI jobs run these checks.

On Linux, `tools/build --static` links `target/static/canopy` for the PAX image. It checks the ELF program headers, refuses an interpreter segment, and reports the file size in bytes. This checks the executable’s form, not that it runs on PAX.

## Historical integration evidence

An integration build showed the same work area and keyboard behavior on Linux x86-64 and macOS arm64. In ten aligned clock-off minutes, all 600 RSS samples were 3,368 KiB (3.29 MiB) on Linux and 2,960 KiB (2.89 MiB) on macOS. Both traces recorded zero self-caused wakes, zero protocol wakes, and zero commits in that interval. Linux judged the budget; macOS was diagnostic. These figures are not measurements from this standalone repository.

## Clock

Bough shows local `HH:MM` in 24-hour form, with an explicit `UTC` suffix if local-time conversion is unavailable. There are no seconds, blink, or clock controls. One deadline serves the next minute. A wall-clock or time-zone change can take up to one minute to appear. Each minute update redraws only the clock and only when its label changes. When there is no bar, the clock does not fit, or `CANOPY_CLOCK=off` is set, no clock timer is armed.

A fullscreen window can cover Bough, but Horizon does not yet tell a passive bar when it is covered. The clock can still wake while covered. A future visibility event on the shell protocol can remove that wait.

The optional `desktop/first_light/run.py --idle on|off` witness takes the three built programs, a scratch directory, and the pinned Horizon judge via `--judge` and a fresh `--report` directory. It records ten quiet minutes and separates timer wakes from protocol-driven wakes. With the clock on, the strict check requires one timer return and one clock-only commit per minute and no other self-caused wakes. Linux supplies the budget verdict; macOS reports correctness and diagnostics only.

Clock-on idle and PAX remain unmeasured. The launcher, controls, installed-app enumeration, and PAX session wiring are not included.

## Licence

GPL-3.0-or-later, with the Wolf Training Data Permission.
