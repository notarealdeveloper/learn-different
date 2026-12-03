#!/usr/bin/env python3
"""Set Radicalize's selected text files in TeX without rewriting their prose."""

from pathlib import Path
import re
import sys
from textwrap import dedent
from unicodedata import combining, east_asian_width


TEX_CHARACTERS = str.maketrans({
    "\\": r"\textbackslash{}", "{": r"\{", "}": r"\}", "$": r"\$",
    "&": r"\&", "#": r"\#", "%": r"\%", "_": r"\_",
    "~": r"\textasciitilde{}", "^": r"\textasciicircum{}",
})
AUTHOR = re.compile(r"\b(?:jason(?:\s+wilkes)?|wilkes)\b", re.IGNORECASE)
REDACTIONS = re.compile(r"\[[A-Z0-9' -]+-REDACTED\]")
INLINE = re.compile(
    r"(https?://[^\s<>\[\]{}]+[A-Za-z0-9/#]"
    r"|~~[^~\n]+~~|\\sout\{[^{}]+\}"
    r"|(?<![\w*\\])\*(?![\s*])[^*]+?(?<!\s)\*(?![\w*])"
    r"|(?<![\w_\\])_(?![\s_])[^_]+?(?<!\s)_(?![\w_]))"
)
OPENING_QUOTE = re.compile(r'(?<![^\s(\[*_])"(?=[^\s")\]])')
CJK_BREAK = re.compile(r"(?<=[\u3041-\u30fe\u3400-\u9fff、。])(?=[\u3041-\u30fe\u3400-\u9fff])")
RTL = re.compile(r"[\u0590-\u06ff]+(?: +[\u0590-\u06ff]+)*")
RULE = re.compile(r"---+|===+")
FENCE_END = "```"
FENCES = {FENCE_END + kind: kind for kind in ("literal", "lines", "columns")}
ITEM = re.compile(r"(\d{1,2}\.|\(\d{1,2}\))\s+")
HEADWORD = re.compile(
    r"^.{1,36}?\s\((?:noun|verb|adjective|adverb|preposition)\b[^)]*\)\.?"
)
ATTRIBUTION = re.compile(r"~[^~\s]|-[A-Z]")
GOAL = re.compile(r"^GOAL #\d+: ")


def escaped(text):
    text = CJK_BREAK.sub(lambda _: r"\allowbreak{}", text.translate(TEX_CHARACTERS))
    return RTL.sub(lambda match: rf"\DocumentRTL{{{match[0]}}}", text)


def tex(text):
    """Escape prose and typeset its original inline marks."""
    parts = []
    for index, part in enumerate(INLINE.split(OPENING_QUOTE.sub("“", text))):
        if index % 2 == 0:
            parts.append(REDACTIONS.sub(
                lambda match: r"\RedactionMarker{" + match[0].replace("-", r"-\allowbreak{}") + "}",
                escaped(part),
            ))
        elif part.startswith("~~"):
            parts.append(r"\sout{" + escaped(part[2:-2]) + "}")
        elif part.startswith(r"\sout{"):
            parts.append(r"\sout{" + escaped(part[6:-1]) + "}")
        elif part.startswith(("*", "_")):
            parts.append(r"\emph{" + escaped(part[1:-1]) + "}")
        else:
            parts.append(r"\url{" + part + "}")
    return "".join(parts)


def source_lines(source):
    lines = AUTHOR.sub("J[AUTHOR-REDACTED]", source.read_text(encoding="utf-8")).splitlines()
    return [line.expandtabs(4).rstrip() for line in lines]


def indent(line):
    return len(line) - len(line.lstrip(" "))


def blocks(lines, *, markdown):
    """Read paragraphs, manuscript headings, and explicitly delimited displays."""
    lines = iter(lines)
    block = []
    for line in lines:
        stripped = line.strip()
        rule = RULE.fullmatch(stripped)
        if (
            rule and len(block) == 1 and len(block[0].strip()) < 90
            and indent(block[0]) == indent(line)
        ):
            yield "heading", [block[0].strip()]
            block = []
            continue
        heading = markdown and line.startswith("## ")
        goal = GOAL.match(line)
        fence = FENCES.get(stripped)
        if line and not (rule or heading or goal or fence):
            block.append(line)
            continue
        if block:
            yield "text", block
            block = []
        if rule:
            yield "rule", []
        elif heading:
            yield "heading", [line[3:]]
        elif goal:
            yield "goal", [line]
        elif fence:
            for display_line in lines:
                if display_line.strip() == FENCE_END:
                    break
                block.append(display_line)
            else:
                raise ValueError(f"Unclosed {fence} block")
            if not any(block):
                raise ValueError(f"Empty {fence} block")
            yield fence, block
            block = []
    if block:
        yield "text", block


def as_literal(lines):
    source = dedent("\n".join(lines))
    width = max(
        sum(2 if east_asian_width(char) in {"W", "F"} else 1
            for char in line if not combining(char))
        for line in source.splitlines()
    )
    begin = r"\begin{DocumentBlock}"
    if width > 73:
        begin += r"[fontsize=\DocumentCompact]"
    display = [begin, source, r"\end{DocumentBlock}"]
    if len(lines) <= 45 and width <= 73:
        display = [r"\noindent\begin{minipage}{\linewidth}", *display, r"\end{minipage}\par"]
    return "\n".join(display)


def as_lines(lines):
    groups = []
    for stanza in re.split(r"\n{2,}", dedent("\n".join(lines)).strip("\n")):
        rows = stanza.splitlines()
        result = []
        for index, line in enumerate(rows):
            text = line.lstrip()
            headword = HEADWORD.match(text)
            if ATTRIBUTION.match(text):
                result.append(rf"\DocumentAttribution{{{tex(text)}}}")
            else:
                if headword:
                    content = rf"\textbf{{{tex(headword[0])}}}" + tex(text[headword.end():])
                else:
                    content = tex(text)
                result.append(rf"\DocumentLine{{{indent(line)}}}{{{content}}}")
            if index < len(rows) - 1 and (headword or len(rows) <= 4):
                result.append(r"\nopagebreak")
        groups.append("\n".join(result))
    return "\n\\smallskip\n".join(groups)


def as_quote(lines):
    quote = "\n".join(line[1:].strip() for line in lines)
    # Carry Markdown emphasis across the source's marked quote lines.
    quote = re.sub(r"_[^_]+_", lambda match: match[0].replace("\n", "_\n_"), quote)
    return as_lines(quote.splitlines())


def as_columns(lines):
    rows = [r"\begin{DocumentColumns}"]
    for line in lines:
        label, answer = re.split(r" {3,}", line, maxsplit=1)
        rows.append(rf"\textcolor{{DossierMuted}}{{{tex(label)}}} & {tex(answer)}\tabularnewline")
    rows.append(r"\end{DocumentColumns}")
    return "\n".join(rows)


def as_prose(lines):
    """Reflow wrapped prose and keep original labels on list items."""
    groups = []
    for line in map(str.strip, lines):
        if not groups or ITEM.match(line) or ATTRIBUTION.match(line):
            groups.append([line])
        else:
            groups[-1].append(line)

    result = []
    for group in groups:
        paragraph = " ".join(group)
        item = ITEM.match(paragraph)
        headword = HEADWORD.match(paragraph)
        if item:
            result.append(rf"\DocumentItem{{{tex(item[1])}}}{{{tex(paragraph[item.end():])}}}")
        elif ATTRIBUTION.match(paragraph):
            result.append(rf"\DocumentAttribution{{{tex(paragraph)}}}")
        elif headword:
            label = tex(headword[0])
            tail = tex(paragraph[headword.end():].lstrip())
            result.append(rf"\textbf{{{label}}}" + "\n" + tail)
        else:
            result.append(tex(paragraph))
    return "\n\n".join(result)


def chapter_tex(lines, *, markdown):
    result = []
    in_inset = False
    for kind, block in blocks(lines, markdown=markdown):
        quote = markdown and kind == "text" and all(line.startswith(">") for line in block)
        inset = kind == "lines" or quote or (kind == "text" and all(map(indent, block)))
        if inset != in_inset:
            result.append(r"\begin{DocumentInset}" if inset else r"\end{DocumentInset}")
            in_inset = inset

        if kind == "heading":
            command = r"\section*" if result else r"\OpeningHeading"
            result.append(command + "{" + tex(block[0]) + "}")
        elif kind == "goal":
            result.append(r"\DocumentGoal{" + tex(block[0]) + "}")
        elif kind == "rule":
            if result and result[-1] != r"\DocumentRule":
                result.append(r"\DocumentRule")
        elif kind == "literal":
            result.append(as_literal(block))
        elif kind == "lines":
            result.append(as_lines(block))
        elif kind == "columns":
            result.append(as_columns(block))
        elif quote:
            result.append(as_quote(block))
        else:
            result.append(as_prose(block))

    if in_inset:
        result.append(r"\end{DocumentInset}")
    return "\n\n".join(result) + "\n"


def convert(source, output):
    text = chapter_tex(source_lines(source), markdown=source.suffix == ".md")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(text, encoding="utf-8")


if __name__ == "__main__":
    assembly, build = map(Path, sys.argv[1:])
    for path in sorted([*assembly.glob("*.txt"), *assembly.glob("*.md")]):
        convert(path, build / path.with_suffix(".tex").name)
