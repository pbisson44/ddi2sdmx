# Files from untrusted sources

How ddi2sdmx protects itself from hostile or huge input files, and how to tighten it.

A file whose DOCTYPE declares XML entities is refused with exit code 1:
ddi2sdmx never expands entities, so the text they stand for would be lost, and
DDI files never need them. A DOCTYPE that only names an external DTD is read as
if it were not there; the DTD is never loaded. Every file is parsed without
DTDs or network access, with nesting capped at 256 levels and single texts at
10 MB. On top of that:

- files over `--max-input-mb` (key `max_input_mb`, default 2048) are refused
  before parsing, and reading stops after `--max-objects` (key `max_objects`)
  DDI objects (default 10,000,000: variables, code lists, questions...);
- `--sandbox` (key `sandbox`) parses in a separate process that may use at most
  `--sandbox-memory-mb` (key `sandbox_memory_mb`, default 4096) of memory and
  `--sandbox-cpu-seconds` (key `sandbox_cpu_seconds`, default 600) of CPU
  time, cannot write to files, and sends back plain JSON (never `pickle`), so
  even a parser bug triggered by a hostile file cannot reach the main process.
  It needs Linux or macOS and costs almost nothing: the 66 MB demo series
  converts in the same 2 s.

`inspect` takes `--sandbox` and the same limit options, so a file can be looked
at under the limits it will be converted with. Each limit's error says how to
raise it: the option, the config key and the `InputLimits` field. Here, with
a limit far too low for the course's `LFS.xml`:

<!-- docs-test: exit 1 -->

```console
$ ddi2sdmx inspect LFS.xml --sandbox --max-objects 10
The input has more than 10 DDI objects, over the input limit. If the file is trusted, raise the limit: --max-objects, max_objects in a config file, or InputLimits(max_objects=...) in Python.
```

From Python: `convert(..., sandbox=True, limits=InputLimits(max_objects=...))`,
and `inspect_file(..., sandbox=True, limits=...)`.
