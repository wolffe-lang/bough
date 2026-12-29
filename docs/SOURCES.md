# Sources

Bough is written from its own design. This page records what may be read while working here, and what may not.

**Not read:** the source or protocol files of any other panel, launcher, display server, compositor, toolkit, or graphics or font library, and no kernel's source for how it does display or input.

**Read:** public standards and manuals, and the source of this organisation's own projects. The pinned Horizon revision supplies the client protocol and the test server. It also carries the copies of the Toolkit text code and theme used here. The drawing code uses the Pigment revision in the toolchain pins.

| Source | Used for |
|---|---|
| Horizon protocol and generated shell binding | Grant, output, panel, and buffer messages |
| Timber text and theme, through Horizon's pinned copy | Letter drawing and palette |
| Pigment, at the pinned revision | Pixels and drawing |
