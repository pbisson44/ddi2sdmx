---
description: >-
  Module 14 of the ddi2sdmx course: what ddi2sdmx does with a DDI file it
  cannot trust, how to set its input limits and its sandbox, how to check a
  file against the DDI schema, and which exit codes a script should check.
---

# Module 14: Files you did not write

!!! info "Learning objectives"
    By the end of this module, you can:

    - **O1.** Say what `ddi2sdmx` always does with the XML it reads, and show
      that a file with an external entity or an entity bomb is refused
      without harm.
    - **O2.** Set the input limits on the command line (`--max-input-mb`,
      `--max-objects`), in a config file, and with `InputLimits` from Python,
      and read the message of a refused file.
    - **O3.** Read a file in the sandbox with `--sandbox`, cap its memory and
      CPU time, and say what the sandbox protects against.
    - **O4.** Check a file against the official DDI schema with
      `--validate-input` or `input_errors()`, and read the problems listed.
    - **O5.** Tell a success, a refused file and a wrong command apart by the
      exit code (0, 1 or 2), and catch `Ddi2SdmxError` in Python.

**Prerequisites:** [Module 4](module-04-first-conversion.md)

**Time:** 30 min self-paced / 40 min instructor-led.

This module is optional: take it if you convert DDI files that come from
outside your team, from a partner agency or an upload form for example, or if
you run `ddi2sdmx` in a service.

**New in this module:** `--max-input-mb`, `--max-objects`, `--sandbox`,
`--sandbox-memory-mb`, `--sandbox-cpu-seconds`, `inspect --sandbox`,
`--validate-input`, the config keys `max_input_mb`, `max_objects`, `sandbox`,
`sandbox_memory_mb` and `sandbox_cpu_seconds`, `InputLimits`,
`input_errors()`, exit codes 0, 1 and 2

---

## 1. What a hostile file can do

A DDI file is XML, and XML can do more than hold text. The top of a file can
declare **entities**: short names that stand for a piece of text, for the
content of another file, or for a web address. Someone who wants to harm the
machine that converts the file can use entities, or plain size, to:

- **read your files:** an entity that points at a file on your server pastes
  that file into the output (an *external entity* attack, or XXE);
- **fill your memory:** entities that expand into each other turn a few
  kilobytes into gigabytes (an *entity bomb*);
- **wear the machine out:** a file of many gigabytes, with millions of
  objects or with elements nested thousands deep;
- **crash the parser:** a file built to hit a bug in the XML library, which
  is written in C.

`ddi2sdmx` reads every XML file the safe way, whatever options you give:

| What | What `ddi2sdmx` does |
| --- | --- |
| Entities | A file whose DOCTYPE declares any is refused; they are never expanded, and a file or web address they name is never read |
| DTDs (the rules a DOCTYPE can point to) | Never loaded; a DOCTYPE that only names one is read as if it were not there |
| The network | Never used while reading a file |
| Nesting | At most 256 levels |
| One piece of text | At most 10 MB |
| File size | At most 2048 MB, unless you change it |
| DDI objects in one file | At most 10 million, unless you change it |

The sections below attack each protection with a file written for it, then
show the options that add to them. You write these files yourself, in the
course folder: the largest is 2 MB, and none can do harm there.
[Files from untrusted sources](../guide/untrusted-files.md) sums it all up.

---

## 2. A file that tries to read your files

Make a file that stands for a secret on your server, such as a password
file, and a DDI file that asks for it. This Python writes both: it copies
`Survey_series.xml`, adds a DOCTYPE that declares an entity named `secret`
pointing at `secret.txt`, and puts `&secret;` where the English label of
`SEX` was:

```python
from pathlib import Path

Path("secret.txt").write_text("password=hunter2\n", encoding="utf-8")

series = Path("Survey_series.xml").read_text(encoding="utf-8")
declaration, rest = series.split("\n", 1)
doctype = (
    "<!DOCTYPE FragmentInstance [\n"
    '  <!ENTITY secret SYSTEM "secret.txt">\n'
    "]>\n"
)
Path("xxe.xml").write_text(
    declaration + "\n" + doctype + rest.replace("Sex of person", "&secret;"),
    encoding="utf-8",
)
```

The top of the file, and the label further down:

<!-- docs-test: excerpt xxe.xml -->

```xml
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE FragmentInstance [
  <!ENTITY secret SYSTEM "secret.txt">
]>
...
...<r:Content xml:lang="en">&secret;</r:Content>...
```

A parser that expands entities would replace `&secret;` with
`password=hunter2`, and the password would end up in the published SDMX. A
real attack names a real file, such as `file:///etc/passwd`, or a web address
inside your network. Convert it:

<!-- docs-test: exit 1 -->

```console
$ ddi2sdmx convert --physical xxe.xml --physical-instance pi-2025 \
    --output-sdmx xxe_DSD.xml
xxe.xml declares XML entities in its DOCTYPE. ddi2sdmx never expands entities, so their text would be lost; DDI files never need them. Ask for the file without its DOCTYPE.
```

The file is refused, with exit code 1, and nothing is written:

```python
print(Path("xxe_DSD.xml").exists())
```

Expected output:

```text
False
```

`ddi2sdmx` never reads what an entity names, on disk or on the network. It
could read the rest of the file and leave the entity out, but then the text
the entity stands for would be lost: here, the English label of `SEX`,
replaced without a word by the French one. A label that quietly goes missing
is worse than a refusal, and DDI exports never declare entities, so
`ddi2sdmx` refuses the file and says why. `inspect`, `--validate-input`,
`--questionnaire` and `search` refuse it the same way.

Some older exports start with a DOCTYPE that only names the DTD they were
written against. It declares nothing, so it is read as if it were not there,
and the DTD it names is never loaded, on disk or on the network:

```python
named = (
    declaration
    + '\n<!DOCTYPE FragmentInstance SYSTEM "https://example.org/ddi.dtd">\n'
    + rest
)
Path("named.xml").write_text(named, encoding="utf-8")
```

```console
$ ddi2sdmx convert --physical named.xml --physical-instance pi-2025 \
    --output-sdmx named_DSD.xml

--- Conversion summary ---
Input          : DDI-L 3.3
Variables      : 2
Codelists      : 2
Dimensions     : 2
Attributes     : 0
Questions linked: 0
```

SDMX files are stricter still. When `ddi2sdmx` reads an SDMX structure
message, such as a registry's answer in
[Module 11](module-11-batch-and-registry.md), a DOCTYPE of any kind is
refused. `snapshot()` reads a message that way:

```python
from ddi2sdmx import Ddi2SdmxError
from ddi2sdmx.registry.diff import snapshot

sdmx = Path("named_DSD.xml").read_bytes()
first_line, others = sdmx.split(b"\n", 1)
hostile = (
    first_line
    + b'\n<!DOCTYPE Structure [<!ENTITY secret SYSTEM "secret.txt">]>\n'
    + others
)
try:
    snapshot(hostile)
except Ddi2SdmxError as exc:
    print(exc.message)
```

Expected output:

```text
SDMX validation failed: the message declares a DOCTYPE, which SDMX messages never use.
```

---

## 3. A file that explodes

An entity bomb nests entities: `lol1` is ten `lol0`, `lol2` is ten `lol1`,
and so on. Nine levels make a billion copies of `lol`, 3 GB of text, from a
file of 16 kilobytes. This Python puts `&lol9;` where `LFS.xml` names the
variable `Sex`:

```python
lfs = Path("LFS.xml").read_text(encoding="utf-8")
declaration, rest = lfs.split("\n", 1)
entities = ['  <!ENTITY lol0 "lol">']
for n in range(1, 10):
    refs = f"&lol{n - 1};" * 10
    entities.append(f'  <!ENTITY lol{n} "{refs}">')
doctype = "<!DOCTYPE FragmentInstance [\n" + "\n".join(entities) + "\n]>\n"
Path("bomb.xml").write_text(
    declaration + "\n" + doctype + rest.replace(">Sex<", ">&lol9;<"),
    encoding="utf-8",
    newline="\n",  # same bytes on Windows
)
print(Path("bomb.xml").stat().st_size, "bytes")
```

Expected output:

```text
16090 bytes
```

The top of `bomb.xml`:

<!-- docs-test: excerpt bomb.xml -->

```xml
<!DOCTYPE FragmentInstance [
  <!ENTITY lol0 "lol">
  <!ENTITY lol1 "&lol0;&lol0;&lol0;&lol0;&lol0;&lol0;&lol0;&lol0;&lol0;&lol0;">
  <!ENTITY lol2 "&lol1;&lol1;&lol1;&lol1;&lol1;&lol1;&lol1;&lol1;&lol1;&lol1;">
  ...
  <!ENTITY lol9 "&lol8;&lol8;&lol8;&lol8;&lol8;&lol8;&lol8;&lol8;&lol8;&lol8;">
]>
```

`ddi2sdmx` refuses it in a fraction of a second, without using any memory to
speak of:

<!-- docs-test: exit 1 -->

```console
$ ddi2sdmx convert --physical bomb.xml --output-sdmx bomb_DSD.xml
bomb.xml declares XML entities in its DOCTYPE. ddi2sdmx never expands entities, so their text would be lost; DDI files never need them. Ask for the file without its DOCTYPE.
```

The bomb never goes off: it is refused before any entity is expanded, with
exit code 1. `inspect` refuses it the same way. Two guards meet here:
`ddi2sdmx` refuses any DOCTYPE that declares entities, and the XML library
stops past a safe *amplification factor*, how much bigger the text would get
than the file. From lxml 6.2 on, the library's guard can trip first;
`ddi2sdmx` gives the same message either way.

A file nested deeper than 256 levels is refused as not valid XML, with
`Excessive depth in document: 256`. That message adds
`use XML_PARSE_HUGE option`: the XML library's own hint, which `ddi2sdmx`
never follows.

---

## 4. Limits on size and objects

The default limits, 2048 MB and 10 million objects, are far above any real
survey: the 22 waves of the Irish Labour Force Survey make a 66 MB file of
30,000 objects. Set them close to your largest real file, and a strange file
is stopped before it costs anything.

Make a file of 2 MB: `LFS.xml` with a long comment at the end.

```python
from pathlib import Path

lfs = Path("LFS.xml").read_text(encoding="utf-8")
padding = "<!-- " + "x" * (2 * 1024 * 1024) + " -->\n"
Path("big.xml").write_text(lfs + padding, encoding="utf-8")
```

It converts with the defaults. `--max-input-mb` sets the size limit, in MB:

<!-- docs-test: exit 1 -->

```console
$ ddi2sdmx convert --physical big.xml --max-input-mb 1 --output-sdmx big_DSD.xml
big.xml is 2.0 MB, over the input limit of 1.0 MB. If the file is trusted, raise the limit: --max-input-mb, max_input_mb in a config file, or InputLimits(max_bytes=...) in Python.
```

The size is checked before the file is opened as XML: a 50 GB file is
refused as fast as this one. The limit applies to each input file, the
`--questionnaire` file too.

The number of DDI objects (variables, code lists, categories, questions,
waves...) is capped with `--max-objects`, or `max_objects` in a config file.
Put the limits in a config file when every conversion of a service should
have them. A config file is a TOML file with one setting per line, which
`convert --config` reads ([Module 5](module-05-languages-formats-config.md)).
`LFS.xml` holds 29 objects: one wave, its data relationship, five
variables, 18 categories and four code lists. An object inside another, such
as a code inside its code list, counts with it: the same content written as
separate objects counts higher. Allow 28:

```toml title="limits.toml"
physical = "LFS.xml"
agency = "IE_CSO"
max_input_mb = 1
max_objects = 28
output_sdmx = "limited_DSD.xml"
```

<!-- docs-test: exit 1 -->

```console
$ ddi2sdmx convert --config limits.toml
The input has more than 28 DDI objects, over the input limit. If the file is trusted, raise the limit: --max-objects, max_objects in a config file, or InputLimits(max_objects=...) in Python.
```

Reading stops at the 29th object: a file with millions of variables is
stopped as soon as it passes the limit, not at its end. On the command line,
the same limit is `--max-objects 28`:

<!-- docs-test: exit 1 -->

```console
$ ddi2sdmx convert --physical LFS.xml --max-objects 28 --output-sdmx limited_DSD.xml
The input has more than 28 DDI objects, over the input limit. If the file is trusted, raise the limit: --max-objects, max_objects in a config file, or InputLimits(max_objects=...) in Python.
```

`inspect` takes the same limit options, so you can look at a file from
outside with the limits you will convert it with.

From Python, the limits are an `InputLimits`. Print one to see the defaults:

```python
from ddi2sdmx import Ddi2SdmxError, InputLimits, convert

print(InputLimits())
```

Expected output:

```text
InputLimits(max_bytes=2147483648, max_objects=10000000, memory_mb=4096, cpu_seconds=600)
```

`max_bytes` is in bytes, not MB: 2147483648 bytes is 2048 MB. Give the
limits to `convert()`:

```python
limits = InputLimits(max_bytes=1024 * 1024, max_objects=1000)
try:
    convert("big.xml", limits=limits)
except Ddi2SdmxError as exc:
    print(exc.message)
```

Expected output:

```text
big.xml is 2.0 MB, over the input limit of 1.0 MB. If the file is trusted, raise the limit: --max-input-mb, max_input_mb in a config file, or InputLimits(max_bytes=...) in Python.
```

Every limit key is in the [configuration reference](../reference/configuration.md).

---

## 5. The sandbox

The limits are checked by `ddi2sdmx`. A file built to hit a bug in the XML
library itself could get past them: make it loop, use all the memory, or
crash. `--sandbox` reads the file in a separate process that:

- may use at most `sandbox_memory_mb` of memory (default 4096 MB) and
  `sandbox_cpu_seconds` of CPU time (default 600 s);
- cannot write a single byte to any file;
- sends back plain JSON, which `ddi2sdmx` rebuilds into its own objects. Even
  a parser taken over by a hostile file cannot run code in the main program
  that way.

The output is the same, and the cost is a fraction of a second:

```console
$ ddi2sdmx convert --physical LFS.xml --sandbox --output-sdmx sandboxed_DSD.xml

--- Conversion summary ---
Input          : DDI-L 3.3
Variables      : 5
Codelists      : 4
Dimensions     : 4
Attributes     : 1
Questions linked: 0
```

The caps are `--sandbox-memory-mb` and `--sandbox-cpu-seconds`, or
`sandbox_memory_mb` and `sandbox_cpu_seconds` in a config file. To see one
work in a second, set the memory cap far too low for `big.xml`, a 2 MB file:

```toml title="sandbox.toml"
physical = "big.xml"
sandbox = true
sandbox_memory_mb = 1
output_sdmx = "big_DSD.xml"
```

<!-- docs-test: skip at a cap this tight, the parser sometimes crashes before it can report -->

```console
$ ddi2sdmx convert --config sandbox.toml
The sandboxed parser reached its memory limit of 1 MB. If the file is trusted, raise the limit: --sandbox-memory-mb, sandbox_memory_mb in a config file, or InputLimits(memory_mb=...) in Python.
```

The main program carried on and reported the problem, with exit code 1. At a
cap this tight, the parser now and then crashes before it can report it, and
the message is
`The sandboxed parser was stopped by signal SIGSEGV, most likely at its memory limit of 1 MB. ...`
instead: the crash stays in the sandbox all the same. With the default cap, the same
file converts:

```console
$ ddi2sdmx convert --physical big.xml --sandbox --output-sdmx big_DSD.xml
...
Variables      : 5
...
```

The other messages the sandbox can give, all with exit code 1. A message
about a cap ends, as above, by naming the option, the config key and the
`InputLimits` field that raise it:

| Message | What happened |
| --- | --- |
| `The sandboxed parser was stopped after using its 600 s of CPU time. ...` | The CPU cap was reached |
| `The sandboxed parser was stopped by signal SIGSEGV, most likely at its memory limit of 4096 MB. ...` | The parser crashed, most likely for lack of memory (SIGSEGV, SIGABRT or SIGBUS): the crash stayed in the sandbox |
| `The sandboxed parser was stopped by signal ...` | Another signal stopped it, such as SIGTERM or SIGKILL from outside |
| `The sandboxed parser did not finish within 1230 s.` | The process hung; the wait is twice the CPU cap plus 30 s |

`inspect --sandbox` reads the file in the sandbox too, with the same caps:
look at an upload before you convert it.

```console
$ ddi2sdmx inspect LFS.xml --sandbox --sandbox-memory-mb 512
...
Variables : 5
...
```

The sandbox needs Linux or macOS. From Python, give `sandbox=True` to
`convert()` or `inspect_file()`, with an
`InputLimits(memory_mb=..., cpu_seconds=...)` for the caps. Errors from the
sandbox name the input file as you gave it, as they do outside.

---

## 6. Check the file against the DDI schema

`ddi2sdmx` is tolerant: it reads what it needs from a DDI file, even when
the file breaks the DDI schema elsewhere. For a file from outside, you may
want to know first that it is the DDI it says it is. `--validate-input`
checks the file against the official schema of its DDI version, shipped with
`ddi2sdmx`, before converting it. The course files pass:

```console
$ ddi2sdmx convert --physical LFS.xml --questionnaire Ireland_LabourSurvey.xml \
    --validate-input --output-sdmx LFS_DSD.xml

--- Conversion summary ---
Input          : DDI-L 3.3
Variables      : 5
Codelists      : 4
Dimensions     : 4
Attributes     : 1
Questions linked: 3
```

A common mistake breaks the schema. DDI wants an agency ID in the form of a
reversed domain name, such as `ie.cso`; `IE_CSO` is the form SDMX uses. Make
a copy of `LFS.xml` that uses the SDMX form:

```python
from pathlib import Path

text = Path("LFS.xml").read_text(encoding="utf-8")
Path("wrong_agency.xml").write_text(
    text.replace("ie.cso", "IE_CSO"), encoding="utf-8"
)
```

<!-- docs-test: exit 1 -->

```console
$ ddi2sdmx convert --physical wrong_agency.xml --validate-input \
    --output-sdmx wrong_DSD.xml
wrong_agency.xml is not valid DDI-L 3.3 (official DDI schema):
  line 10: Element '{ddi:reusable:3_3}Agency': [facet 'pattern'] The value 'IE_CSO' is not accepted by the pattern '[a-zA-Z0-9\-]{1,63}(\.[a-zA-Z0-9\-]{1,63})*'.
...
```

Each line gives a line number in the file and what the schema expected
there: here, an agency ID made of parts separated by dots, with no `_`.
Without `--validate-input`, `wrong_agency.xml` converts: `ddi2sdmx` reads
the agency it finds and does not check its form. The check is strict on
purpose.

Three things to know:

- The `--questionnaire` file is checked too, against the schema of its own
  version.
- The check reads the whole file into memory. Add `--sandbox`, and it runs
  in the sandbox too.
- From Python, `convert(..., validate_input=True)` does the same, and
  `input_errors()` returns the problems as a list, empty when the file is
  valid. Use it to check a file without converting it:

```python
from ddi2sdmx.input_validation import input_errors

print(input_errors(Path("LFS.xml")))
print(len(input_errors(Path("wrong_agency.xml"))))
```

Expected output:

```text
[]
80
```

`wrong_agency.xml` names its agency 80 times, and each one is a problem.

The [reading reference](../reference/api/reading.md) lists the schemas for
each DDI version.

---

## 7. Exit codes for scripts

A service or a CI job does not read messages: it reads the **exit code**.
`ddi2sdmx` gives three:

| Code | Meaning | Example in this module |
| --- | --- | --- |
| 0 | Success; warnings may be printed | `named.xml`, whose DOCTYPE only names a DTD |
| 1 | The input could not be converted, or a check failed; the message says why | `xxe.xml` and `bomb.xml`, `big.xml` over its limit, `wrong_agency.xml` with `--validate-input` |
| 2 | The command itself is wrong | an unknown option, or a value out of range |

A common code 2: a limit below 1, given to mean "no limit".

<!-- docs-test: exit 2 -->

```console
$ ddi2sdmx convert --physical LFS.xml --max-objects 0
Usage: ddi2sdmx convert [OPTIONS]
Try 'ddi2sdmx convert --help' for help.

Error: Invalid value for '--max-objects': 0 is not in the range x>=1.
```

A code 1 means the file should go back to whoever sent it; a code 2 means
the script needs fixing. A shell script can tell them apart, here on
`xxe.xml`:

<!-- docs-test: shell -->
<!-- docs-test: exit 1 -->

```bash
ddi2sdmx convert --physical xxe.xml
status=$?
if [ "$status" -eq 1 ]; then
    echo "Refused: the message above says why." >&2
elif [ "$status" -eq 2 ]; then
    echo "The command is wrong: fix this script." >&2
fi
exit "$status"
```

`ddi2sdmx batch` ([Module 11](module-11-batch-and-registry.md)) returns 1
when any of its conversions fails. From Python there is no exit code:
`convert()` raises `Ddi2SdmxError`, whose `message` is what the command line
would print. A service converts each upload in a `try`:

```python
from ddi2sdmx import Ddi2SdmxError, InputLimits, convert

limits = InputLimits(max_bytes=1024 * 1024)
for name in ["LFS.xml", "bomb.xml", "big.xml"]:
    try:
        convert(name, sandbox=True, limits=limits)
        print(name, "converted")
    except Ddi2SdmxError as exc:
        print(name, "refused:", exc.message)
```

Expected output:

```text
LFS.xml converted
bomb.xml refused: bomb.xml declares XML entities in its DOCTYPE. ddi2sdmx never expands entities, so their text would be lost; DDI files never need them. Ask for the file without its DOCTYPE.
big.xml refused: big.xml is 2.0 MB, over the input limit of 1.0 MB. If the file is trusted, raise the limit: --max-input-mb, max_input_mb in a config file, or InputLimits(max_bytes=...) in Python.
```

[Exit codes](../reference/exit-codes.md) has the table, and the
[limits and sandbox reference](../reference/api/operations.md) has the
Python details.

---

## Exercises

!!! example "Scenario"
    Your office is opening an upload form: partner agencies send a DDI file
    and get back an SDMX structure, converted by a small service on one of
    your servers. Before it goes live, the security team asks you to show
    what a hostile upload can do, to set limits close to the files partners
    really send, and to make the service tell a bad file from a bad command.

**Exercise 1 (O1).** Another kind of bomb uses one entity only: 50,000
characters, used 2,000 times, which makes 100 MB of text from a 60 KB file.
Write it as `blowup.xml`, from `Survey_series.xml`, with the entity used
where the English label of `SEX` was. Convert its 2025 wave. What happens,
and with which exit code?

??? success "Answer"
    ```python
    from pathlib import Path

    series = Path("Survey_series.xml").read_text(encoding="utf-8")
    declaration, rest = series.split("\n", 1)
    doctype = '<!DOCTYPE FragmentInstance [\n  <!ENTITY x "' + "x" * 50_000 + '">\n]>\n'
    Path("blowup.xml").write_text(
        declaration + "\n" + doctype + rest.replace("Sex of person", "&x;" * 2_000),
        encoding="utf-8",
    )
    ```

    <!-- docs-test: exit 1 -->

    ```console
    $ ddi2sdmx convert --physical blowup.xml --physical-instance pi-2025 \
        --output-sdmx blowup_DSD.xml
    blowup.xml declares XML entities in its DOCTYPE. ddi2sdmx never expands entities, so their text would be lost; DDI files never need them. Ask for the file without its DOCTYPE.
    ```

    The file is refused at once, with exit code 1: its DOCTYPE declares an
    entity, so the 100 MB of text is never made. Nothing is written.

**Exercise 2 (O2).** Your partners send files like `Survey_series.xml`.
Write `partner.toml` for its 2025 wave, owned by `EXAMPLE`, with
`max_input_mb = 1` and the smallest `max_objects` with which it still
converts. Find the number by trying. Does the 2024 wave count?

??? success "Answer"
    With 12 objects, the file is refused:

    ```toml title="partner.toml"
    physical = "Survey_series.xml"
    physical_instance = "pi-2025"
    agency = "EXAMPLE"
    max_input_mb = 1
    max_objects = 12
    output_sdmx = "partner_DSD.xml"
    ```

    <!-- docs-test: exit 1 -->

    ```console
    $ ddi2sdmx convert --config partner.toml
    The input has more than 12 DDI objects, over the input limit. If the file is trusted, raise the limit: --max-objects, max_objects in a config file, or InputLimits(max_objects=...) in Python.
    ```

    With 13, it converts:

    ```toml title="partner.toml"
    physical = "Survey_series.xml"
    physical_instance = "pi-2025"
    agency = "EXAMPLE"
    max_input_mb = 1
    max_objects = 13
    output_sdmx = "partner_DSD.xml"
    ```

    ```console
    $ ddi2sdmx convert --config partner.toml

    --- Conversion summary ---
    Input          : DDI-L 3.3
    Variables      : 2
    Codelists      : 2
    Dimensions     : 2
    Attributes     : 0
    Questions linked: 0
    ```

    The 13 objects are two waves, two data relationships, two code lists,
    four categories and three variables. The 2024 wave counts: the limit
    applies while the whole file is read, before a wave is chosen. In real
    use, leave room above your largest file.

**Exercise 3 (O3, O5).** The service must read every upload in the sandbox,
with at most 512 MB of memory and 60 s of CPU time. Write `upload.toml` for
the 2025 wave of `Survey_series.xml`, owned by `EXAMPLE`, with those
settings, and convert it. Then, from Python, convert the same wave and
`bomb.xml` with the same caps: print the number of variables of the first,
and the message of the error for the second.

??? success "Answer"
    ```toml title="upload.toml"
    physical = "Survey_series.xml"
    physical_instance = "pi-2025"
    agency = "EXAMPLE"
    sandbox = true
    sandbox_memory_mb = 512
    sandbox_cpu_seconds = 60
    output_sdmx = "upload_DSD.xml"
    ```

    ```console
    $ ddi2sdmx convert --config upload.toml

    --- Conversion summary ---
    Input          : DDI-L 3.3
    Variables      : 2
    Codelists      : 2
    Dimensions     : 2
    Attributes     : 0
    Questions linked: 0
    ```

    ```python
    from ddi2sdmx import Ddi2SdmxError, InputLimits, convert

    caps = InputLimits(memory_mb=512, cpu_seconds=60)
    result = convert(
        "Survey_series.xml", physical_instance="pi-2025", sandbox=True, limits=caps
    )
    print(result.stats.n_variables)
    try:
        convert("bomb.xml", sandbox=True, limits=caps)
    except Ddi2SdmxError as exc:
        print(exc.message)
    ```

    Expected output:

    ```text
    2
    bomb.xml declares XML entities in its DOCTYPE. ddi2sdmx never expands entities, so their text would be lost; DDI files never need them. Ask for the file without its DOCTYPE.
    ```

    The caps do not change the result for a good file: the parser needs far
    less. The bomb is refused inside the sandbox as soon as its DOCTYPE is
    read, before any cap is reached, and `convert()` raises
    `Ddi2SdmxError`, as every refusal does in Python.

**Exercise 4 (O4).** Which of these files pass the official DDI schema: the
three course files, and `wrong_agency.xml` from section 6? Check each from
Python with `input_errors()`, and print `valid` or the first problem.

??? success "Answer"
    ```python
    from pathlib import Path

    from ddi2sdmx.input_validation import input_errors

    names = [
        "LFS.xml",
        "Ireland_LabourSurvey.xml",
        "Survey_series.xml",
        "wrong_agency.xml",
    ]
    for name in names:
        problems = input_errors(Path(name))
        print(name, "valid" if not problems else problems[0])
    ```

    Expected output:

    ```text
    LFS.xml valid
    Ireland_LabourSurvey.xml valid
    Survey_series.xml valid
    wrong_agency.xml line 10: Element '{ddi:reusable:3_3}Agency': [facet 'pattern'] The value 'IE_CSO' is not accepted by the pattern '[a-zA-Z0-9\-]{1,63}(\.[a-zA-Z0-9\-]{1,63})*'.
    ```

    The three course files pass. `wrong_agency.xml` does not: its agency is
    in the SDMX form. `ddi2sdmx` converts it, but a service that converts
    with `--validate-input` refuses it.

**Exercise 5 (O5).** The service runs three commands. Give the exit code of
each, and say whether the file or the script is at fault:

1. `ddi2sdmx convert --physical LFS.xml --max-input-mb 0`
2. `ddi2sdmx convert --physical bomb.xml --sandbox`
3. `ddi2sdmx convert --config partner.toml --sandbox --validate-input`

??? success "Answer"
    The first is a wrong command: exit code 2. The script is at fault.

    <!-- docs-test: exit 2 -->

    ```console
    $ ddi2sdmx convert --physical LFS.xml --max-input-mb 0
    Usage: ddi2sdmx convert [OPTIONS]
    Try 'ddi2sdmx convert --help' for help.

    Error: Invalid value for '--max-input-mb': 0 is not in the range x>=1.
    ```

    The second is a refused file: exit code 1. The file is at fault. In the
    sandbox, the message is the same as outside it:

    <!-- docs-test: exit 1 -->

    ```console
    $ ddi2sdmx convert --physical bomb.xml --sandbox
    bomb.xml declares XML entities in its DOCTYPE. ddi2sdmx never expands entities, so their text would be lost; DDI files never need them. Ask for the file without its DOCTYPE.
    ```

    The third succeeds: exit code 0. `Survey_series.xml` passes the schema
    and stays within the limits of `partner.toml`.

    ```console
    $ ddi2sdmx convert --config partner.toml --sandbox --validate-input
    ...
    Variables      : 2
    ...
    ```

---

## Quiz

???+ question "Question 1 (O1): A DDI file declares an entity that points at `file:///etc/passwd` and uses it in a label. What ends up in the SDMX that `ddi2sdmx` writes?"
    **A.** The content of `/etc/passwd`.

    **B.** Nothing from that file: the entity is read as nothing, so the label
    is empty.

    **C.** The text `&secret;`.

    **D.** Nothing: the file is refused because its DOCTYPE declares an
    entity, and no SDMX is written.

    ??? success "Answer"
        **D.** Entities are never expanded, so the file they name is never
        read, and a file that declares any is refused with exit code 1:
        reading it without them would lose the label. B is what an older
        `ddi2sdmx` did. A DOCTYPE that only names a DTD, and declares
        nothing, is not refused.

???+ question "Question 2 (O1): Why is an 8 KB file with nested entities dangerous to a careless parser?"
    **A.** It is not valid XML.

    **B.** Its entities expand into each other, into gigabytes of text.

    **C.** It downloads a virus.

    **D.** It has too many DDI objects.

    ??? success "Answer"
        **B.** Nine levels of ten copies make a billion. The file is refused
        before any entity is expanded, with exit code 1: `ddi2sdmx` refuses
        a DOCTYPE that declares entities, and the XML library's
        amplification guard backs that check up.

???+ question "Question 3 (O2): You want to refuse files over 50 MB and files with more than 100,000 DDI objects. What do you write?"
    **A.** `--max-input-mb 50 --max-objects 100000`

    **B.** `--max-input-mb 50000000 --max-objects 100000`

    **C.** `--max-objects 100000`: the size follows from the objects.

    **D.** `InputLimits(max_bytes=50, max_objects=100000)` in Python.

    ??? success "Answer"
        **A.** The same two limits are `max_input_mb = 50` and
        `max_objects = 100000` in a config file. B counts in MB, so it allows
        50 TB. C leaves the size limit at its default, 2048 MB: the two limits
        are separate. D counts in bytes, so it refuses any file over 50 bytes.

???+ question "Question 4 (O3): What does `--sandbox` protect against that the limits do not?"
    **A.** A file over 2048 MB.

    **B.** A bug in the XML library itself, triggered by a hostile file.

    **C.** Missing French labels.

    **D.** A DSD that a registry would refuse.

    ??? success "Answer"
        **B.** The limits are checked by `ddi2sdmx`; the sandbox also
        contains what it cannot check. The parser runs in a separate process
        capped in memory and CPU time, unable to write files, and sends back
        plain JSON only.

???+ question "Question 5 (O4): `wrong_agency.xml` converts, but fails with `--validate-input`. Why?"
    **A.** `--validate-input` checks the SDMX output, and the output is wrong.

    **B.** The file breaks the official DDI schema in a place that
    `ddi2sdmx` does not check, and the check is strict on purpose.

    **C.** `--validate-input` needs the network.

    **D.** The questionnaire is missing.

    ??? success "Answer"
        **B.** `ddi2sdmx` reads what it needs and tolerates the rest.
        `--validate-input` checks the input files, the `--physical` file
        and the questionnaire, against the DDI Alliance's schemas shipped
        with `ddi2sdmx`; output checks are `--validate`.

???+ question "Question 6 (O5): A CI job stops with exit code 2 after a `ddi2sdmx convert` step. Where do you look first?"
    **A.** At the input file: it was refused.

    **B.** At the command in the job: an unknown option or a bad value.

    **C.** At the sandbox caps.

    **D.** Nowhere: 2 means success with warnings.

    ??? success "Answer"
        **B.** Exit code 2 means the command line itself is wrong. A refused
        or invalid file gives 1, and success gives 0, warnings or not.

???+ question "Question 7 (O2, O5): A script calls `convert()` from Python on a file over the size limit. What happens?"
    **A.** The script exits with code 1.

    **B.** `convert()` raises `Ddi2SdmxError`, whose `message` says the file
    is over the input limit.

    **C.** `convert()` returns a result with no variables.

    **D.** `convert()` reads the first 2048 MB only.

    ??? success "Answer"
        **B.** In Python, every refusal is a `Ddi2SdmxError`; catch it and
        read `message`. Only the command line turns it into exit code 1.

---

## Check yourself

- [ ] I can say what `ddi2sdmx` always does with the XML it reads, and show
  that a file with an external entity or an entity bomb is refused without
  harm. (O1)
- [ ] I can set the input limits with `--max-input-mb` and `--max-objects`,
  in a config file and with `InputLimits`, and read the message of a refused
  file. (O2)
- [ ] I can read a file in the sandbox, cap its memory and CPU time, and say
  what the sandbox protects against. (O3)
- [ ] I can check a file against the DDI schema with `--validate-input` or
  `input_errors()`, and read the problems listed. (O4)
- [ ] I can tell exit codes 0, 1 and 2 apart in a script, and catch
  `Ddi2SdmxError` in Python. (O5)

---

!!! tip "Instructor notes"
    - **Demo the secret.** Run section 2 live: the refusal, and no
      `xxe_DSD.xml`. Then ask what reading the file without its entity
      would have cost: the English label of `SEX`, lost without a warning.
      That is why the file is refused rather than read in part.
    - **Show that nothing goes on the network.** On Linux, change the entity
      to an `http://` address and run the conversion under
      `strace -f -e trace=connect`: there is no `connect` call.
    - **Common mistake:** `--max-objects 0` to mean "no limit". The symptom
      is exit code 2 and `0 is not in the range x>=1`. To trust a file, give
      a limit above it.
    - **Common mistake:** `InputLimits(max_bytes=50)`, meant as 50 MB. Every
      file is refused. In Python the size is in bytes; in a config file and
      on the command line it is in MB.
    - **Common mistake:** an SDMX agency ID, such as `IE_CSO`, in a DDI
      file. `ddi2sdmx` converts it and `--validate-input` refuses it. Use it
      to discuss what "valid DDI" means, and why the converter is tolerant by
      default.
    - **A crash at the 1 MB cap:** a learner who runs section 5 several
      times may see `stopped by signal SIGSEGV, most likely at its memory
      limit of 1 MB` instead of the memory message. Use it: the parser crashed, and the main program reported it
      and carried on, which is what the sandbox is for.
    - **Windows:** `--sandbox` needs Linux or macOS. Learners on Windows can
      run it in WSL, or skip section 5 and read it.
    - **Discussion:** ask each pair for the largest DDI file their office
      converts, and the limits they would set for a partner's upload. How
      much room above that file is enough?
    - **Extension activity:** fast finishers can write a file nested 300
      levels deep (300 `<Fragment>` elements inside one another) and read
      the refusal, then decide which of the protections in section 1 it hit.
