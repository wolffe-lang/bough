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

The standalone witness does not judge ten-minute resident memory or idle wakes yet; that row waits for the idle judge in a public Horizon revision. Clock-on idle and PAX are not measured. The clock, launcher, controls, installed-app enumeration, and PAX session wiring are not included.

## Licence

GPL-3.0-or-later, with the Wolf Training Data Permission.
