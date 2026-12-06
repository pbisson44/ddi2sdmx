"""Draw the documentation's figures from real conversions.

    uv run python scripts/gen_figures.py           # rewrite the figures
    uv run python scripts/gen_figures.py --check   # fail if one is stale

A diagram drawn by hand drifts from what the program does. These are drawn
from what it does: the script writes the course files with
``ddi2sdmx demo --with-inputs`` in a temporary folder, converts them, and
reads back the DDI-L input and the SDMX-ML and PROV-O the conversions wrote.
It writes, for each language:

- ``docs/figures/<lang>/*.mmd``: Mermaid diagrams. A page includes one inside
  a ``mermaid`` fence with ``--8<-- "docs/figures/<lang>/NAME.mmd"``.
- ``docs/<lang>/assets/figures/terminal-lfs.svg``: a terminal window with
  ``inspect`` and ``convert`` run on the Labour Force Survey example.

The program's own output is English in both languages; the words the figures
add around it are translated. ``tests/test_docs_site.py`` fails when a figure
no longer matches what the program writes.

---

Dessine les figures de la documentation à partir de vraies conversions des
fichiers du cours ; ``--check`` échoue si l'une n'est plus à jour.
"""

from __future__ import annotations

import argparse
import functools
import math
import re
import sys
import tempfile
from collections.abc import Iterator
from contextlib import chdir
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from xml.sax.saxutils import escape

from click.testing import CliRunner
from lxml import etree
from rdflib import Graph, Namespace, URIRef
from rdflib.namespace import PROV

from ddi2sdmx.cli import main as cli
from ddi2sdmx.inspection import inspect_file

ROOT = Path(__file__).resolve().parents[1]
LANGS = ("en", "fr")
EPOCH = "1793102400"  # 2026-10-27T12:00:00Z, the course's prepared time
_STR = "{http://www.sdmx.org/resources/sdmxml/schemas/v3_0/structure}"
_COM = "{http://www.sdmx.org/resources/sdmxml/schemas/v3_0/common}"
_D2S = Namespace("https://ddi2sdmx.example.org/prov#")
_PARSER = etree.XMLParser(resolve_entities=False, no_network=True, load_dtd=False)

# The terminal figure shows this conversion; the LFS diagrams read what it
# writes, plus the provenance that --output-prov adds.
_SHOWN = [
    "convert --physical LFS.xml --questionnaire Ireland_LabourSurvey.xml \\",
    "    --agency IE_CSO --dimension SEX --dimension REGION \\",
    "    --validate --output-sdmx LFS_DSD.xml",
]
_EXTRA = ["--output-prov", "LFS_prov.ttl"]
_SERIES = "Survey_series.xml"

WORDS: dict[str, dict[str, str]] = {
    "en": {
        "Dimension": "Dimension",
        "Attribute": "Attribute",
        "Measure": "Measure",
        "key": "Key: {product} = {n} combinations",
        "attributes": "Attributes",
        "added": "added: SDMX needs a measure",
        "codes": "{n} codes",
        "where": "line {line}, bytes {start}\u2013{end}",
        "conversion": "Conversion",
        "agency": "Agency {id}",
        "software": "Software ddi2sdmx",
        "term_title": "ddi2sdmx inspect and convert on the Labour Force Survey example",
        "term_desc": (
            "A terminal window. ddi2sdmx inspect lists the wave and the five "
            "variables of LFS.xml. ddi2sdmx convert then writes a DSD with SEX "
            "and REGION as its dimensions, validates it, and prints a summary."
        ),
    },
    "fr": {
        "Dimension": "Dimension",
        "Attribute": "Attribut",
        "Measure": "Mesure",
        "key": "Clé : {product} = {n} combinaisons",
        "attributes": "Attributs",
        "added": "ajoutée : SDMX exige une mesure",
        "codes": "{n} codes",
        "where": "ligne {line}, octets {start}\u2013{end}",
        "conversion": "Conversion",
        "agency": "Agence {id}",
        "software": "Logiciel ddi2sdmx",
        "term_title": (
            "ddi2sdmx inspect et convert sur l'exemple de l'Enquête sur la "
            "population active"
        ),
        "term_desc": (
            "Une fenêtre de terminal. ddi2sdmx inspect liste la vague et les cinq "
            "variables de LFS.xml. ddi2sdmx convert écrit ensuite une DSD dont les "
            "dimensions sont SEX et REGION, la valide et affiche un résumé."
        ),
    },
}

# Dark text on light fills reads in the light and the dark theme. The
# provenance colours are PROV-O's own: entities yellow, activities blue,
# agents orange.
_STYLES = {
    "dim": "fill:#ccfbf1,stroke:#0f766e,color:#0f172a",
    "attr": "fill:#e0e7ff,stroke:#4f46e5,color:#0f172a",
    "measure": "fill:#fef3c7,stroke:#b45309,color:#0f172a",
    "ddi": "fill:#f1f5f9,stroke:#64748b,color:#0f172a",
    "sdmx": "fill:#f0fdfa,stroke:#0f766e,color:#0f172a",
    "entity": "fill:#fffc87,stroke:#808000,color:#0f172a",
    "activity": "fill:#9fb1fc,stroke:#0000ff,color:#0f172a",
    "agent": "fill:#fed37f,stroke:#ff8c00,color:#0f172a",
}
_CLASS = {"Dimension": "dim", "Attribute": "attr", "Measure": "measure"}


_URN = {
    "Dimension": "datastructure.Dimension",
    "Attribute": "datastructure.DataAttribute",
    "Measure": "datastructure.Measure",
}


@dataclass(frozen=True)
class Component:
    """One component of a DSD."""

    kind: str
    id: str
    urn: str
    codelist: str
    codelist_urn: str
    text_type: str


@dataclass(frozen=True)
class Structure:
    """What a conversion wrote: the DSD, its components and its codelists."""

    urn: str
    components: tuple[Component, ...]
    codes: dict[str, tuple[tuple[str, str], ...]]


@dataclass(frozen=True)
class Variable:
    """A DDI-L variable, as the input file holds it."""

    id: str
    name: str
    codelist: str
    question: str


@dataclass(frozen=True)
class Origin:
    """The DDI-L object an SDMX artefact came from, as the provenance says."""

    ddi_type: str
    ddi_id: str
    line: str
    start: str
    end: str


@dataclass(frozen=True)
class Wave:
    """One wave of the series file, and the DSD its conversion wrote."""

    id: str
    labels: dict[str, str]
    variables: tuple[str, ...]
    structure: Structure


@dataclass(frozen=True)
class Facts:
    """Everything the figures show, read from real runs."""

    terminal: tuple[str, ...]
    ddi_version: str
    lfs: Structure
    variables: tuple[Variable, ...]
    ddi_codes: dict[str, int]
    questions: dict[str, str]
    wave: tuple[str, str, str]
    origins: dict[str, Origin]
    source: tuple[str, str]
    activity: tuple[str, str]
    waves: tuple[Wave, ...]


# ------------------------------------------------------------------ reading


def _named(element: etree._Element, name: str) -> Iterator[etree._Element]:
    """Yield every element under ELEMENT whose local name is NAME."""
    for child in element.iter():
        if isinstance(child.tag, str) and etree.QName(child).localname == name:
            yield child


def _text(element: etree._Element | None, name: str) -> str:
    """Return the text of the first NAME under ELEMENT, or ''."""
    found = None if element is None else next(_named(element, name), None)
    return "" if found is None else "".join(map(str, found.itertext())).strip()


def _ddi_id(element: etree._Element) -> str:
    """Return the ID of a DDI-L object: its own r:ID child, or its id attribute."""
    for child in element:
        if isinstance(child.tag, str) and etree.QName(child).localname == "ID":
            return (child.text or "").strip()
    return element.get("id", "")


def _run(runner: CliRunner, args: list[str]) -> str:
    """Run ddi2sdmx with ARGS at the course's prepared time; return its output."""
    result = runner.invoke(
        cli, args, prog_name="ddi2sdmx", env={"SOURCE_DATE_EPOCH": EPOCH}
    )
    if result.exit_code != 0:
        raise RuntimeError(f"ddi2sdmx {' '.join(args)} failed:\n{result.output}")
    return result.output.rstrip()


def _read_structure(sdmx: Path) -> Structure:
    """Read the DSD and the codelists of an SDMX-ML 3.0 file."""
    root = etree.parse(str(sdmx), _PARSER).getroot()
    dsd = next(root.iter(f"{_STR}DataStructure"))
    urn = f"{dsd.get('agencyID')}:{dsd.get('id')}({dsd.get('version')})"
    components = []
    for kind, urn_class in _URN.items():
        for element in dsd.iter(f"{_STR}{kind}"):
            enum = element.findtext(f".//{_STR}Enumeration") or ""
            fmt = element.find(f".//{_STR}TextFormat")
            components.append(
                Component(
                    kind=kind,
                    id=element.get("id", ""),
                    urn=f"urn:sdmx:org.sdmx.infomodel.{urn_class}={urn}.{element.get('id')}",
                    codelist=enum.rsplit(":", 1)[-1].split("(")[0],
                    codelist_urn=enum,
                    text_type="" if fmt is None else fmt.get("textType", ""),
                )
            )
    codes = {
        cl.get("id", ""): tuple(
            (code.get("id", ""), code.findtext(f"{_COM}Name") or "")
            for code in cl.iter(f"{_STR}Code")
        )
        for cl in root.iter(f"{_STR}Codelist")
    }
    return Structure(urn=urn, components=tuple(components), codes=codes)


def _read_ddi(
    path: Path,
) -> tuple[tuple[Variable, ...], dict[str, int], tuple[str, str, str]]:
    """Read the variables, the codelists and the wave of a DDI-L file."""
    root = etree.parse(str(path), _PARSER).getroot()
    variables = tuple(
        Variable(
            id=_ddi_id(v),
            name=_text(v, "VariableName"),
            codelist=_text(next(_named(v, "CodeListReference"), None), "ID"),
            question=_text(next(_named(v, "QuestionReference"), None), "ID"),
        )
        for v in _named(root, "Variable")
    )
    codes = {
        _ddi_id(cl): len(list(_named(cl, "Code"))) for cl in _named(root, "CodeList")
    }
    pi = next(_named(root, "PhysicalInstance"))
    return (
        variables,
        codes,
        (
            _ddi_id(pi),
            _text(pi, "Title"),
            _text(next(_named(pi, "DataRelationshipReference"), None), "ID"),
        ),
    )


def _read_prov(
    graph: Graph,
) -> tuple[dict[str, Origin], tuple[str, str], tuple[str, str]]:
    """Read what each SDMX artefact came from, the input file and the activity."""
    origins = {}
    for sdmx, ddi in graph.subject_objects(PROV.wasDerivedFrom):
        if str(ddi).startswith("urn:ddi:"):
            origins[str(sdmx)] = Origin(
                ddi_type=str(graph.value(ddi, _D2S.ddiType)),
                ddi_id=str(graph.value(ddi, _D2S.ddiId)),
                line=str(graph.value(ddi, _D2S.line)),
                start=str(graph.value(ddi, _D2S.byteStart)),
                end=str(graph.value(ddi, _D2S.byteEnd)),
            )
    source = URIRef(f"{_D2S}source_LFS")
    activity = URIRef(f"{_D2S}conversion_activity")
    started = datetime.fromisoformat(str(graph.value(activity, PROV.startedAtTime)))
    agency = next(
        str(agent).rsplit("agent_", 1)[1]
        for agent in graph.objects(activity, PROV.wasAssociatedWith)
        if "agent_" in str(agent)
    )
    return (
        origins,
        (str(graph.value(source, PROV.value)), str(graph.value(source, _D2S.sha256))),
        (started.strftime("%Y-%m-%d %H:%M UTC"), agency),
    )


def _read_waves(runner: CliRunner, folder: Path) -> tuple[Wave, ...]:
    """Convert each wave of the series file on its own."""
    series = folder / _SERIES
    reports = {lang: inspect_file(series, lang) for lang in LANGS}
    waves = []
    for wave in reports["en"].waves:
        out = f"{wave.id}.xml"
        _run(
            runner,
            [
                "convert",
                "--physical",
                _SERIES,
                "--physical-instance",
                wave.id,
                "--agency",
                "EXAMPLE",
                "--output-sdmx",
                out,
            ],
        )
        waves.append(
            Wave(
                id=wave.id,
                labels={
                    lang: next(w.label for w in report.waves if w.id == wave.id)
                    for lang, report in reports.items()
                },
                variables=tuple(
                    c.name
                    for c in inspect_file(series, physical_instance=wave.id).components
                ),
                structure=_read_structure(folder / out),
            )
        )
    return tuple(waves)


@functools.cache
def facts() -> Facts:
    """Run the conversions once, in a temporary folder, and read what they wrote."""
    runner = CliRunner()
    with tempfile.TemporaryDirectory() as where, chdir(where):
        folder = Path(where)
        _run(runner, ["demo", "--with-inputs"])
        shown = " ".join(line.strip(" \\") for line in _SHOWN).split()
        terminal = (
            "$ ddi2sdmx inspect LFS.xml",
            *_run(runner, ["inspect", "LFS.xml"]).splitlines(),
            "",
            f"$ ddi2sdmx {_SHOWN[0]}",
            *_SHOWN[1:],
            *_run(runner, shown).splitlines(),
        )
        _run(runner, [*shown, *_EXTRA])
        graph = Graph().parse(folder / "LFS_prov.ttl")
        variables, ddi_codes, wave = _read_ddi(folder / "LFS.xml")
        questionnaire = etree.parse(str(folder / "Ireland_LabourSurvey.xml"), _PARSER)
        origins, source, activity = _read_prov(graph)
        return Facts(
            terminal=terminal,
            ddi_version=inspect_file(folder / "LFS.xml").ddi_version,
            lfs=_read_structure(folder / "LFS_DSD.xml"),
            variables=variables,
            ddi_codes=ddi_codes,
            questions={
                _ddi_id(q): _text(q, "Text")
                for q in _named(questionnaire.getroot(), "QuestionItem")
            },
            wave=wave,
            origins=origins,
            source=source,
            activity=activity,
            waves=_read_waves(runner, folder),
        )


# ----------------------------------------------------------------- drawing


def _label(*lines: str) -> str:
    """Quote LINES as one Mermaid label, one line each."""
    safe = (
        line.replace('"', "#quot;").replace("<", "#lt;").replace(">", "#gt;")
        for line in lines
        if line
    )
    return '"' + "<br>".join(safe) + '"'


def _id(*parts: str) -> str:
    """Return a Mermaid node ID made of PARTS."""
    return re.sub(r"\W", "_", "_".join(parts))


def _short(text: str, width: int = 34) -> str:
    """Cut TEXT at a word before WIDTH characters, marking the cut."""
    if len(text) <= width:
        return text
    return text[:width].rsplit(" ", 1)[0].rstrip(",.;:?") + "…"


def _diagram(body: list[str], classes: dict[str, list[str]]) -> str:
    """Return a left-to-right Mermaid flowchart with BODY and node CLASSES."""
    lines = ["flowchart LR", *body]
    for name, nodes in classes.items():
        if nodes:
            lines += [
                f"  classDef {name} {_STYLES[name]}",
                f"  class {','.join(nodes)} {name}",
            ]
    return "\n".join(lines) + "\n"


def lfs_ddi(f: Facts, lang: str) -> str:
    """Draw how the objects of LFS.xml point to each other."""
    w = WORDS[lang]
    pi, title, relationship = f.wave
    body = [
        f"  subgraph lfs[{_label('LFS.xml')}]",
        f"    pi[{_label(f'PhysicalInstance {pi}', title)}]",
        f"    dr[{_label(f'DataRelationship {relationship}')}]",
    ]
    links = ["  pi --> dr"]
    for v in f.variables:
        node = _id("v", v.id)
        body.append(f"    {node}[{_label(f'Variable {v.id}', v.name)}]")
        links.append(f"  dr --> {node}")
        if v.codelist:
            codes = w["codes"].format(n=f.ddi_codes[v.codelist])
            label = _label(f"CodeList {v.codelist}", codes)
            body.append(f"    {_id('cl', v.codelist)}[{label}]")
            links.append(f"  {node} --> {_id('cl', v.codelist)}")
    body.append("  end")
    body.append(f"  subgraph questions[{_label('Ireland_LabourSurvey.xml')}]")
    for v in f.variables:
        if v.question:
            text = _short(f.questions[v.question])
            label = _label(f"QuestionItem {v.question}", text)
            body.append(f"    {_id('q', v.question)}[{label}]")
            links.append(f"  {_id('v', v.id)} -.-> {_id('q', v.question)}")
    body.append("  end")
    nodes = [line.split("[", 1)[0].strip() for line in body if "[" in line]
    return _diagram(
        body + links, {"ddi": [n for n in nodes if not n.startswith("subgraph")]}
    )


def _codes(f: Facts, codelist: str) -> list[str]:
    return [f"{code} {name}" for code, name in f.lfs.codes[codelist]]


def lfs_dsd(f: Facts, lang: str) -> str:
    """Draw the DSD the LFS conversion wrote, with every code."""
    w = WORDS[lang]
    dims = [c for c in f.lfs.components if c.kind == "Dimension"]
    sizes = [len(f.lfs.codes[c.codelist]) for c in dims]
    key = w["key"].format(product=" \u00d7 ".join(map(str, sizes)), n=math.prod(sizes))
    body = [f"  dsd[[{_label(f'DataStructure {f.lfs.urn}')}]]"]
    links = []
    groups = {"Dimension": ("key", key), "Attribute": ("attrs", w["attributes"])}
    for kind, (group, title) in groups.items():
        body.append(f"  subgraph {group}[{_label(title)}]")
        for c in (c for c in f.lfs.components if c.kind == kind):
            body.append(
                f"    {_id('c', c.id)}[{_label(f'{w[kind]} {c.id}', c.text_type)}]"
            )
        body.append("  end")
        links.append(f"  dsd --> {group}")
    for c in f.lfs.components:
        if c.kind == "Measure":
            body.append(f"  {_id('c', c.id)}[{_label(f'{w[c.kind]} {c.id}')}]")
            links.append(f"  dsd --> {_id('c', c.id)}")
        if c.codelist:
            node = _id("cl", c.codelist)
            body.append(
                f"  {node}[{_label(f'Codelist {c.codelist}', *_codes(f, c.codelist))}]"
            )
            links.append(f"  {_id('c', c.id)} --> {node}")
    return _diagram(
        body + links,
        _classes(
            f.lfs,
            extra={
                "sdmx": ["dsd"]
                + [_id("cl", c.codelist) for c in f.lfs.components if c.codelist]
            },
        ),
    )


def _classes(structure: Structure, extra: dict[str, list[str]]) -> dict[str, list[str]]:
    classes: dict[str, list[str]] = {name: [] for name in _STYLES}
    for c in structure.components:
        classes[_CLASS[c.kind]].append(_id("c", c.id))
    for name, nodes in extra.items():
        classes[name] += nodes
    return classes


def lfs_mapping(f: Facts, lang: str) -> str:
    """Draw which DDI-L variable became which SDMX component."""
    w = WORDS[lang]
    variables = {v.id: v for v in f.variables}
    ddi = [f"  subgraph ddi[{_label(f'LFS.xml · DDI-L {f.ddi_version}')}]"]
    sdmx = [f"  subgraph sdmx[{_label(f'{f.lfs.urn} · SDMX-ML 3.0')}]"]
    links = []
    for c in f.lfs.components:
        origin = f.origins.get(c.urn)
        detail = f"Codelist {c.codelist}" if c.codelist else c.text_type or w["added"]
        sdmx.append(f"    {_id('c', c.id)}[{_label(f'{w[c.kind]} {c.id}', detail)}]")
        if origin is None:
            continue
        v = variables[origin.ddi_id]
        cl = f"CodeList {v.codelist}" if v.codelist else ""
        ddi.append(f"    {_id('v', v.id)}[{_label(f'Variable {v.id}', v.name, cl)}]")
        links.append(f"  {_id('v', v.id)} --> {_id('c', c.id)}")
    body = [*ddi, "  end", *sdmx, "  end", *links]
    return _diagram(
        body, _classes(f.lfs, extra={"ddi": [_id("v", v.id) for v in f.variables]})
    )


def lfs_provenance(f: Facts, lang: str) -> str:
    """Draw the provenance of the SEX dimension and its codelist."""
    w = WORDS[lang]
    dim = next(c for c in f.lfs.components if c.id == "SEX")
    var, ddi_cl = f.origins[dim.urn], f.origins[dim.codelist_urn]
    codelist = dim.codelist_urn.split("=", 1)[1]
    file, sha = f.source
    time, agency = f.activity

    def where(o: Origin) -> str:
        return w["where"].format(line=o.line, start=o.start, end=o.end)

    body = [
        f"  dim([{_label(f'Dimension {dim.id}', f.lfs.urn)}])",
        f"  cl([{_label(f'Codelist {dim.codelist}', codelist)}])",
        f"  var([{_label(f'{var.ddi_type} {var.ddi_id}', where(var))}])",
        f"  ddicl([{_label(f'{ddi_cl.ddi_type} {ddi_cl.ddi_id}', where(ddi_cl))}])",
        f"  file([{_label(file, f'sha256 {sha[:12]}…')}])",
        f"  act[{_label(w['conversion'], time)}]",
        f"  agency{{{{{_label(w['agency'].format(id=agency))}}}}}",
        f"  software{{{{{_label(w['software'])}}}}}",
        '  dim -->|"prov:wasDerivedFrom"| var',
        '  cl -->|"prov:wasDerivedFrom"| ddicl',
        '  var -->|"ddi2sdmx:inFile"| file',
        '  ddicl -->|"ddi2sdmx:inFile"| file',
        '  dim -->|"prov:wasGeneratedBy"| act',
        '  cl -->|"prov:wasGeneratedBy"| act',
        '  act -->|"prov:wasAssociatedWith"| agency',
        '  act -->|"prov:wasAssociatedWith"| software',
    ]
    classes = {
        "entity": ["dim", "cl", "var", "ddicl", "file"],
        "activity": ["act"],
        "agent": ["agency", "software"],
    }
    return _diagram(body, classes)


def series_waves(f: Facts, lang: str) -> str:
    """Draw the two waves of the series file and the DSD each one gives."""
    w = WORDS[lang]
    body = [f"  subgraph series[{_label(_SERIES)}]"]
    links = []
    for wave in f.waves:
        node = _id("w", wave.id)
        names = ", ".join(wave.variables)
        label = _label(f"PhysicalInstance {wave.id}", wave.labels[lang], names)
        body.append(f"    {node}[{label}]")
        parts = [f"{w[c.kind]} {c.id}" for c in wave.structure.components]
        dsd = _id("d", wave.id)
        links.append(
            f"  {dsd}[{_label(f'DataStructure {wave.structure.urn}', *parts)}]"
        )
        links.append(f'  {node} -->|"--physical-instance {wave.id}"| {dsd}')
    body.append("  end")
    classes = {
        "ddi": [_id("w", wave.id) for wave in f.waves],
        "sdmx": [_id("d", wave.id) for wave in f.waves],
    }
    return _diagram(body + links, classes)


def terminal(f: Facts, lang: str) -> str:
    """Draw the terminal session as an SVG picture."""
    w = WORDS[lang]
    size, char, height, pad, bar = 14, 8.4, 20, 18, 34
    width = math.ceil(2 * pad + char * max(len(line) for line in f.terminal))
    total = bar + 2 * pad + height * len(f.terminal)
    rows = []
    for n, line in enumerate(f.terminal):
        y = bar + pad + height * n + size
        if line.startswith("$ "):
            command = escape(line[2:])
            text = f'<tspan class="p">$</tspan> <tspan class="c">{command}</tspan>'
        elif line.startswith("    ") and f.terminal[n - 1].endswith("\\"):
            text = f'<tspan class="c">{escape(line)}</tspan>'
        elif "passed" in line:
            text = f'<tspan class="ok">{escape(line)}</tspan>'
        elif line.startswith(("Waves", "Components", "---")):
            text = f'<tspan class="h">{escape(line)}</tspan>'
        else:
            text = escape(line)
        rows.append(f'  <text x="{pad}" y="{y}">{text}</text>')
    dots = "".join(
        f'<circle cx="{20 + 20 * i}" cy="17" r="6" fill="{c}"/>'
        for i, c in enumerate(("#ef4444", "#f59e0b", "#22c55e"))
    )
    return "\n".join(
        [
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {total}" '
            f'width="{width}" height="{total}" role="img" aria-labelledby="title desc" '
            'xml:space="preserve">',
            f'  <title id="title">{escape(w["term_title"])}</title>',
            f'  <desc id="desc">{escape(w["term_desc"])}</desc>',
            "  <style>text{font:14px ui-monospace,SFMono-Regular,Menlo,Consolas,"
            "'Liberation Mono',monospace;fill:#cbd5e1;white-space:pre}"
            ".p{fill:#5eead4}.c{fill:#f8fafc;font-weight:600}.ok{fill:#86efac}"
            ".h{fill:#93c5fd}</style>",
            f'  <rect width="{width}" height="{total}" rx="10" fill="#0f172a"/>',
            f'  <path d="M0 10a10 10 0 0 1 10-10h{width - 20}'
            f'a10 10 0 0 1 10 10v{bar - 10}h-{width}z" fill="#1e293b"/>',
            f"  {dots}",
            f'  <text x="{width / 2}" y="22" text-anchor="middle" '
            'style="fill:#94a3b8;font-size:13px">ddi2sdmx</text>',
            *rows,
            "</svg>",
            "",
        ]
    )


FIGURES = {
    "lfs-ddi": lfs_ddi,
    "lfs-dsd": lfs_dsd,
    "lfs-mapping": lfs_mapping,
    "lfs-provenance": lfs_provenance,
    "series-waves": series_waves,
}


def outputs(lang: str) -> dict[Path, str]:
    """Return every figure file of LANG, by path, with its content."""
    f = facts()
    files = {
        ROOT / "docs" / "figures" / lang / f"{name}.mmd": draw(f, lang)
        for name, draw in FIGURES.items()
    }
    files[ROOT / "docs" / lang / "assets" / "figures" / "terminal-lfs.svg"] = terminal(
        f, lang
    )
    return files


def main(argv: list[str] | None = None) -> int:
    """Rewrite the figures, or with ``--check`` report the stale ones."""
    parser = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    parser.add_argument("--check", action="store_true", help="fail if stale")
    args = parser.parse_args(argv)
    stale = []
    for lang in LANGS:
        for path, text in outputs(lang).items():
            current = path.read_text(encoding="utf-8") if path.exists() else ""
            if current == text:
                continue
            if args.check:
                stale.append(path)
            else:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(text, encoding="utf-8")
                print(f"wrote {path.relative_to(ROOT)}")
    for path in stale:
        print(
            f"{path.relative_to(ROOT)} is stale: "
            "run uv run python scripts/gen_figures.py",
            file=sys.stderr,
        )
    return 1 if stale else 0


if __name__ == "__main__":
    sys.exit(main())
