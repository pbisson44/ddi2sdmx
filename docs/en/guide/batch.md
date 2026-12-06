# Many conversions

Convert many surveys at once, and never read the same file twice.

`--cache-dir DIR` keeps each document read under the BLAKE3 hash of the input
bytes, the reading settings, the limits and the ddi2sdmx version. While the
input is unchanged, a conversion skips reading, which is most of its time: on
the 66 MB demo series, 0.2 s instead of 1.8 s (0.8 s with the Rust reader),
whatever the dimensions, the format or the other languages chosen. The first
language is a reading setting: changing it reads the file again. Cached
documents are
rebuilt through the model's constructors only, so a tampered cache cannot run
code.

`ddi2sdmx batch a.toml b.toml c.toml --cache-dir cache --workers 4` runs one
conversion per config side by side, prints one line per config in the order
given, and exits with 1 if any failed (the others still run). When the GIL is
off it uses threads, otherwise processes (`--executor` chooses); its first
line says which, e.g. `3 conversions (auto: processes).` On a
free-threaded Python (3.14t, 3.15t), lxml turns the GIL back on when it loads, because
it has not yet declared it can run without it, so processes are used unless you
force the GIL off with `python -X gil=0`, at your own risk. ddi2sdmx installs
and runs on free-threaded Python; there, install `ddi2sdmx` and `ddi2sdmx-core`
without the `fast` extra, whose orjson has no free-threaded build.
