"""Write the command-line reference pages from the Click commands.

    uv run python scripts/gen_cli_docs.py           # rewrite the pages
    uv run python scripts/gen_cli_docs.py --check   # fail if they are stale

The pages are ``docs/en/reference/cli.md`` and ``docs/fr/reference/cli.md``.
Each command's description comes from its bilingual help text, in the page's
language; option descriptions are in English, as ``--help`` prints them
on an English system (in French, it prints them in French).
``tests/test_docs_site.py`` fails when the pages no longer match the code.

---

Écrit les pages de référence de la ligne de commande à partir des commandes
Click ; ``--check`` échoue si elles ne sont plus à jour.
"""

from __future__ import annotations

import argparse
import inspect
import re
import sys
from pathlib import Path

import click

from ddi2sdmx.cli import main as cli_main

_URL = re.compile(r"https?://[^\s)`]+")
ROOT = Path(__file__).resolve().parents[1]
PAGES = {lang: ROOT / "docs" / lang / "reference" / "cli.md" for lang in ("en", "fr")}

_TEXT = {
    "en": {
        "title": "Command line",
        "intro": (
            "Every `ddi2sdmx` command and option. Run `ddi2sdmx COMMAND --help` "
            "for the same text in the terminal."
        ),
        "usage": "Usage",
        "options": "Options",
        "head": "| Option | Type | Default | Description |",
        "commands": "Commands",
        "flag": "flag",
        "generated": (
            "This page is generated from the code by `scripts/gen_cli_docs.py`."
        ),
    },
    "fr": {
        "title": "Ligne de commande",
        "intro": (
            "Chaque commande et option de `ddi2sdmx`. `ddi2sdmx COMMANDE --help` "
            "affiche le même texte dans le terminal. Ici, les descriptions des "
            "options sont en anglais ; `--help` les affiche en français quand la "
            "langue du système est le français."
        ),
        "usage": "Utilisation",
        "options": "Options",
        "head": "| Option | Type | Défaut | Description |",
        "commands": "Commandes",
        "flag": "indicateur",
        "generated": (
            "Cette page est générée à partir du code par `scripts/gen_cli_docs.py`."
        ),
    },
}


def _half(text: str, lang: str) -> str:
    """The English or French half of a bilingual help text."""
    text = inspect.cleandoc(text or "")
    lines = text.splitlines()
    if "---" in (line.strip() for line in lines):
        cut = next(i for i, line in enumerate(lines) if line.strip() == "---")
        english, french = "\n".join(lines[:cut]), "\n".join(lines[cut + 1 :])
        text = french if lang == "fr" and french.strip() else english
    text = text.replace("\b\n", "").replace("\b", "")
    return text.strip().replace("<", "&lt;")


def _cell(text: str) -> str:
    text = " ".join(text.split()).replace("|", "\\|").replace("<", "&lt;")
    return _URL.sub(r"`\g<0>`", text)


def _options(command: click.Command, ctx: click.Context, lang: str) -> list[str]:
    rows = []
    for param in command.get_params(ctx):
        if (
            not isinstance(param, click.Option)
            or param.hidden
            or "--help" in param.opts
        ):
            continue
        names = ", ".join(f"`{name}`" for name in [*param.opts, *param.secondary_opts])
        if param.is_flag:
            kind = _TEXT[lang]["flag"]
        elif isinstance(param.type, click.Choice):
            kind = " \\| ".join(f"`{choice}`" for choice in param.type.choices)
        else:
            kind = param.type.name.lower()
        if param.multiple:
            kind += " …"
        default = param.default
        unset = (
            default is None or default is False or default == () or callable(default)
        )
        shown = "" if unset or type(default).__name__ == "Sentinel" else f"`{default}`"
        rows.append(f"| {names} | {kind} | {shown} | {_cell(param.help or '')} |")
    if not rows:
        return []
    return [
        f"{_TEXT[lang]['options']}:",
        "",
        _TEXT[lang]["head"],
        "| --- | --- | --- | --- |",
        *rows,
        "",
    ]


def _command(
    command: click.Command,
    path: list[str],
    parent: click.Context,
    lang: str,
    level: int,
) -> list[str]:
    ctx = click.Context(command, info_name=path[-1], parent=parent)
    out = [f"{'#' * level} `{' '.join(path)}`", "", _half(command.help or "", lang), ""]
    usage = " ".join(command.collect_usage_pieces(ctx))
    out += [f"```text\n{' '.join(path)} {usage}\n```", ""]
    out += _options(command, ctx, lang)
    if isinstance(command, click.Group):
        for name in sorted(command.commands):
            out += _command(command.commands[name], [*path, name], ctx, lang, level + 1)
    return out


def render(lang: str) -> str:
    """The command-line reference page in ``lang`` (``"en"`` or ``"fr"``)."""
    text = _TEXT[lang]
    root = click.Context(cli_main, info_name="ddi2sdmx")
    out = [
        f"# {text['title']}",
        "",
        text["intro"],
        "",
        _half(cli_main.help or "", lang),
        "",
    ]
    names = sorted(cli_main.commands)
    out += [
        f"**{text['commands']}:** "
        + ", ".join(f"[`{n}`](#ddi2sdmx-{n})" for n in names),
        "",
    ]
    for name in names:
        out += _command(cli_main.commands[name], ["ddi2sdmx", name], root, lang, 2)
    out += ["---", "", f"*{text['generated']}*", ""]
    body = "\n".join(out)
    while "\n\n\n" in body:
        body = body.replace("\n\n\n", "\n\n")
    return body


def main(argv: list[str] | None = None) -> int:
    """Write the pages, or with ``--check`` report whether they are stale."""
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--check", action="store_true", help="fail if a page is stale")
    args = parser.parse_args(argv)
    stale = []
    for lang, page in PAGES.items():
        text = render(lang)
        if args.check:
            if not page.exists() or page.read_text(encoding="utf-8") != text:
                stale.append(page)
        else:
            page.write_text(text, encoding="utf-8")
    for page in stale:
        print(
            f"stale: {page.relative_to(ROOT)} (run scripts/gen_cli_docs.py)",
            file=sys.stderr,
        )
    return 1 if stale else 0


if __name__ == "__main__":
    raise SystemExit(main())
