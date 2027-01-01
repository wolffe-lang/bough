# Bough

Bough is Aurora’s top panel, built in Wolf on Horizon’s shell protocol. It reserves the top edge of the primary output, paints with the shared palette and text renderer, and never takes keyboard focus. Clickable window titles and offered program buttons take pointer input only inside their drawn bounds. The test client acts as Canopy’s shell for a headless session; it is not a second production shell process.

## Build and check

```sh
tools/fetch-deps
tools/build
tools/test
```

`horizon.rev` pins the public Horizon checkout. The toolchain file pins Wolf, its standard library, the interpreter, and Pigment; Horizon carries the text and palette code at that revision. `tools/fetch-deps` checks those pins. An already staged copy of the pinned toolchain can be supplied with `BOUGH_TOOLCHAIN`; the tools still check its compiler version and library revisions. The default is to fetch and verify the pinned releases.

`tools/test` runs native geometry, placement, wire, state, and trace-parser rows. For headless checks, build the two fixture programs with `tools/build --witness` and run `tools/test --headless`. The scratch session checks the 1024×32 bar, its 1024×737 work area through the ordinary window’s 678×447 content, and that the ordinary window still receives typing after bar clicks. Launcher rows also check that a missing manager is reported without taking keyboard focus or leaving a timer running. The opt-in trace verifies that no keyboard event went to Bough. The Linux and macOS CI jobs run these checks.

On Linux, `tools/build --static` links `target/static/canopy` for the PAX image. It checks the ELF program headers, refuses an interpreter segment, and reports the file size in bytes. This checks the executable’s form, not that it runs on PAX.

## Historical integration evidence

An integration build showed the same work area and keyboard behavior on Linux x86-64 and macOS arm64. In ten aligned clock-off minutes, all 600 RSS samples were 3,368 KiB (3.29 MiB) on Linux and 2,960 KiB (2.89 MiB) on macOS. Both traces recorded zero self-caused wakes, zero protocol wakes, and zero commits in that interval. Linux judged the budget; macOS was diagnostic. These figures are not measurements from this standalone repository.

## Clock

Bough shows local `HH:MM` in 24-hour form, with an explicit `UTC` suffix if local-time conversion is unavailable. There are no seconds, blink, or clock controls. One deadline serves the next minute. A wall-clock or time-zone change can take up to one minute to appear. Each minute update redraws only the clock and only when its label changes. When there is no bar, the clock does not fit, or `CANOPY_CLOCK=off` is set, no clock timer is armed.

A fullscreen window can cover Bough, but Horizon does not yet tell a passive bar when it is covered. The clock can still wake while covered. A future visibility event on the shell protocol can remove that wait.

The optional `desktop/first_light/run.py --idle on|off` witness takes the three built programs, a scratch directory, and the pinned Horizon judge via `--judge` and a fresh `--report` directory. It records ten quiet minutes and separates timer wakes from protocol-driven wakes. With the clock on, the strict check requires one timer return and one clock-only commit per minute and no other self-caused wakes. Linux supplies the budget verdict; macOS reports correctness and diagnostics only.

Clock-on idle and PAX remain unmeasured.

## Program buttons

The buttons stand in the bar only where the dock does not: with `CANOPY_DOCK=off` in the environment, or when the dock could not be shown. The line that says a start failed, or which program keeps the session open, is drawn either way.

Bough shows Hollow and Glade in that order when the session offers their units. Canopy reads the `.aurora-app` descriptors in `/usr/share/aurora/apps` once at startup. `canopy --catalogue DIRECTORY` selects an explicit fixture directory. An image must install those descriptors together with a launch-capable Horizon server and its session manager; a session with no catalogue displays no program buttons.

Press and release the same button to ask the manager to start that program. The waiting mark means the request was accepted, not that it started. A matching completion clears it; a failure leaves a brief message without taking focus. The launcher does not run commands itself, retry starts, or poll the catalogue. A successful start does not promise a window. A searchable app list and installed-app discovery are not included.

## The wolf's menu and End Session

A press on the wolf at the right end of the bar opens a menu under it: About Aurora and End Session. Choose with a click, by letting go of the same press on an item, or with the arrows and Return. Escape, a press elsewhere, or one more press on the wolf closes it. About says which kernel the system has and when it was made, from `/etc/pax-release`, or that the system does not say.

End Session asks on a sheet over the desktop, with Cancel in focus. Super+M opens that sheet from the keyboard, with one item before the question. A click on an answer counts when the button went down and up on it. The item stands where the question has Cancel, so a second click in the same place ends nothing. A press on the wolf closes the sheet. With the keyboard, Tab or the arrows move the focus, Return answers, Escape leaves. A held or repeated Return never answers. While Horizon asks programs to close, the bar names the one being asked, and Super+M or the wolf offers Cancel and End now, again with Cancel in focus. A program that refuses stops the end and the bar says which. Once every window has agreed, the bar says that the session is closing, and the sheet offers Wait and End now: nothing takes the end back. The bar itself never takes the keyboard; the menu and the sheet do while they are open. The line in the bar needs at least one program button.

## Dock

Canopy also draws the dock, a second panel in the middle of the bottom edge and above the windows. It holds the programs that the session offers and, once the server says which unit a window belongs to, those that run besides. A click starts a program or brings its window forward, a dot marks a running one, and resting the pointer on an icon shows its name. The pictures are read from `/usr/share/timber/icons`; `canopy --icons DIRECTORY` names another place. Super+Space gives the dock the keyboard: Left, Right and Tab move, Enter starts or raises, Escape leaves. A tiled workspace is to have no dock until the pointer rests at the bottom edge or Super+Space calls it; horizon has no tiled mode yet.

## Licence

GPL-3.0-or-later, with the Wolf Training Data Permission.
