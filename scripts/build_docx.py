#!/usr/bin/env python3
"""Build a clean, proofreader-ready Microsoft Word (.docx) version of the manuscript.

Reuses BibTeX parsing, citation numbering, and table metadata from
`scripts/build_site.py`, rasterizes the SVG figures at 300 DPI via PyMuPDF,
and writes a standards-compliant OOXML `.docx` package with US English
proofing language (`en-US`), built-in Word heading styles, formatted tables,
embedded figures, and a compiled Vancouver reference list.
"""

from __future__ import annotations

import argparse
import datetime as dt
import re
import sys
import zipfile
from dataclasses import dataclass
from pathlib import Path
from xml.sax.saxutils import escape as xml_escape

import pymupdf

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from build_site import (  # noqa: E402
    BIB_PATH,
    TABLE_COL_WIDTHS,
    CitationManager,
    decode_latex,
    format_vancouver_authors,
    parse_bibtex,
    parse_table_rows,
    unescape_mdformat,
)

ROOT = SCRIPT_DIR.parent
DEFAULT_MANUSCRIPT = ROOT / "manuscript" / "manuscript.md"
DEFAULT_OUTPUT = ROOT / "manuscript" / "manuscript.docx"

# Page geometry: US Letter (8.5 x 11 in) with 1-inch margins.
PAGE_WIDTH_TWIPS = 12240
PAGE_HEIGHT_TWIPS = 15840
MARGIN_TWIPS = 1440
TEXT_WIDTH_TWIPS = PAGE_WIDTH_TWIPS - 2 * MARGIN_TWIPS  # 9360 twips = 6.5 in
TEXT_WIDTH_EMU = 5943600  # 6.5 in * 914400 EMU/in

# Wada Kujaku palette adapted for crisp print and Word proofreading.
COLOR_DEEP_TEAL = "123B3F"
COLOR_ACCENT_TEAL = "0D7372"
COLOR_BODY = "1A1A1A"
COLOR_MUTED = "4D6A74"
COLOR_BORDER = "D3DFDF"
COLOR_GROUP_BG = "E3EBEB"
COLOR_STRIPE_BG = "F5F7F7"
COLOR_WHITE = "FFFFFF"


@dataclass
class RunSpec:
    text: str
    bold: bool = False
    italic: bool = False
    vert_align: str | None = None  # "superscript" | "subscript"
    color: str | None = None
    size_half_pt: int | None = None
    no_proof: bool = False


# ---------------------------------------------------------------------------
# Citations, math, and inline Markdown -> RunSpec list
# ---------------------------------------------------------------------------


def format_citation_bracket(cites: CitationManager, keys: list[str]) -> str:
    nums = sorted({cites.register(k) for k in keys})
    groups: list[list[int]] = []
    for num in nums:
        if not groups or num != groups[-1][-1] + 1:
            groups.append([num])
        else:
            groups[-1].append(num)

    pieces: list[str] = []
    for grp in groups:
        if len(grp) >= 3:
            pieces.append(f"{grp[0]}\u2013{grp[-1]}")
        else:
            pieces.extend(str(n) for n in grp)
    return f"[{', '.join(pieces)}]"


def math_to_runs(
    expr: str,
    *,
    bold: bool = False,
    italic: bool = False,
    color: str | None = None,
    size_half_pt: int | None = None,
) -> list[RunSpec]:
    e = expr.strip()
    if e == "20^L":
        return [
            RunSpec("20", bold=bold, italic=italic, color=color, size_half_pt=size_half_pt),
            RunSpec(
                "L",
                bold=bold,
                italic=True,
                vert_align="superscript",
                color=color,
                size_half_pt=size_half_pt,
            ),
        ]
    if e == "K_D":
        return [
            RunSpec("K", bold=bold, italic=True, color=color, size_half_pt=size_half_pt),
            RunSpec(
                "D",
                bold=bold,
                italic=italic,
                vert_align="subscript",
                color=color,
                size_half_pt=size_half_pt,
            ),
        ]
    m_sup = re.fullmatch(r"([A-Za-z0-9]+)\^\{?([A-Za-z0-9+-]+)\}?", e)
    if m_sup:
        base, sup = m_sup.group(1), m_sup.group(2)
        return [
            RunSpec(
                base,
                bold=bold,
                italic=italic or base.isalpha(),
                color=color,
                size_half_pt=size_half_pt,
            ),
            RunSpec(
                sup,
                bold=bold,
                italic=italic or sup.isalpha(),
                vert_align="superscript",
                color=color,
                size_half_pt=size_half_pt,
            ),
        ]
    m_sub = re.fullmatch(r"([A-Za-z0-9]+)_\{?([A-Za-z0-9+-]+)\}?", e)
    if m_sub:
        base, sub = m_sub.group(1), m_sub.group(2)
        return [
            RunSpec(
                base,
                bold=bold,
                italic=italic or base.isalpha(),
                color=color,
                size_half_pt=size_half_pt,
            ),
            RunSpec(
                sub,
                bold=bold,
                italic=italic,
                vert_align="subscript",
                color=color,
                size_half_pt=size_half_pt,
            ),
        ]
    return [RunSpec(e, bold=bold, italic=italic, color=color, size_half_pt=size_half_pt)]


_INLINE_TOKEN_RE = re.compile(
    r"\[(@[A-Za-z0-9_:-]+(?:\s*;\s*@[A-Za-z0-9_:-]+)*)\]"
    r"|\$([^$\n]+)\$"
    r"|`([^`\n]+)`"
    r"|\*\*(.+?)\*\*"
    r"|\*([^*]+?)\*"
)


def parse_inline_runs(
    text: str,
    cites: CitationManager,
    *,
    bold: bool = False,
    italic: bool = False,
    color: str | None = None,
    size_half_pt: int | None = None,
) -> list[RunSpec]:
    s = unescape_mdformat(text)
    runs: list[RunSpec] = []
    pos = 0
    for m in _INLINE_TOKEN_RE.finditer(s):
        if m.start() > pos:
            runs.append(
                RunSpec(
                    s[pos : m.start()],
                    bold=bold,
                    italic=italic,
                    color=color,
                    size_half_pt=size_half_pt,
                )
            )
        if m.group(1) is not None:
            keys = re.findall(r"@([A-Za-z0-9_:-]+)", m.group(1))
            bracket = format_citation_bracket(cites, keys)
            runs.append(
                RunSpec(
                    bracket,
                    bold=bold,
                    italic=italic,
                    color=color,
                    size_half_pt=size_half_pt,
                )
            )
        elif m.group(2) is not None:
            runs.extend(
                math_to_runs(
                    m.group(2),
                    bold=bold,
                    italic=italic,
                    color=color,
                    size_half_pt=size_half_pt,
                )
            )
        elif m.group(3) is not None:
            runs.append(
                RunSpec(
                    m.group(3),
                    bold=bold,
                    italic=italic,
                    color=color,
                    size_half_pt=size_half_pt,
                )
            )
        elif m.group(4) is not None:
            runs.extend(
                parse_inline_runs(
                    m.group(4),
                    cites,
                    bold=True,
                    italic=italic,
                    color=color,
                    size_half_pt=size_half_pt,
                )
            )
        elif m.group(5) is not None:
            runs.extend(
                parse_inline_runs(
                    m.group(5),
                    cites,
                    bold=bold,
                    italic=True,
                    color=color,
                    size_half_pt=size_half_pt,
                )
            )
        pos = m.end()

    if pos < len(s):
        runs.append(
            RunSpec(
                s[pos:],
                bold=bold,
                italic=italic,
                color=color,
                size_half_pt=size_half_pt,
            )
        )
    return runs


def vancouver_entry_runs(num: int, entry: dict[str, str]) -> list[RunSpec]:
    authors = format_vancouver_authors(entry.get("author", "")).rstrip(".")
    title = decode_latex(entry.get("title", "")).rstrip(".")
    year = decode_latex(entry.get("year", ""))
    etype = entry.get("entry_type", "misc")
    doi = entry.get("doi", "").strip()

    runs: list[RunSpec] = [
        RunSpec(f"{num}.\t", bold=True, color=COLOR_DEEP_TEAL, no_proof=True),
        RunSpec(f"{authors}. ", no_proof=True),
        RunSpec(f"{title}. "),
    ]

    if etype == "article":
        journal = decode_latex(entry.get("journal", ""))
        vol = decode_latex(entry.get("volume", ""))
        issue = decode_latex(entry.get("number", ""))
        pages = decode_latex(entry.get("pages", ""))
        if pages and "-" in pages and "\u2013" not in pages:
            pages = pages.replace("-", "\u2013")

        bib_tail = year
        if vol:
            bib_tail += f";{vol}"
            if issue:
                bib_tail += f"({issue})"
            if pages:
                bib_tail += f":{pages}"
        elif pages:
            bib_tail += f":{pages}"
        runs.append(RunSpec(journal, italic=True, no_proof=True))
        runs.append(RunSpec(f". {bib_tail}.", no_proof=True))
    elif etype == "inproceedings":
        booktitle = decode_latex(entry.get("booktitle", ""))
        series = decode_latex(entry.get("series", ""))
        vol = decode_latex(entry.get("volume", ""))
        extra = f" ({series} {vol})" if series and vol else ""
        runs.append(RunSpec("In: ", no_proof=True))
        runs.append(RunSpec(booktitle, italic=True, no_proof=True))
        runs.append(RunSpec(f"{extra}; {year}.", no_proof=True))
    else:
        howpub = decode_latex(entry.get("howpublished", ""))
        archive = decode_latex(entry.get("archiveprefix", ""))
        eprint = decode_latex(entry.get("eprint", ""))
        if "biorxiv" in howpub.lower():
            runs.append(RunSpec("bioRxiv", italic=True, no_proof=True))
            runs.append(RunSpec(f" [Preprint]. {year}.", no_proof=True))
        elif archive.lower() == "arxiv" and eprint:
            runs.append(RunSpec("arXiv", italic=True, no_proof=True))
            runs.append(RunSpec(f":{eprint} [Preprint]. {year}.", no_proof=True))
        elif "zenodo" in howpub.lower():
            runs.append(RunSpec("Zenodo", italic=True, no_proof=True))
            runs.append(RunSpec(f" [Software]. {year}.", no_proof=True))
        elif howpub:
            runs.append(RunSpec(howpub, italic=True, no_proof=True))
            runs.append(RunSpec(f". {year}.", no_proof=True))
        else:
            runs.append(RunSpec(f"Preprint. {year}.", no_proof=True))

    if doi:
        runs.append(RunSpec(f" doi:{doi}", color=COLOR_MUTED, no_proof=True))
    return runs


# ---------------------------------------------------------------------------
# OOXML emitters
# ---------------------------------------------------------------------------


def xml_run(spec: RunSpec) -> str:
    rpr_parts: list[str] = []
    if spec.bold:
        rpr_parts.append("<w:b/>")
    if spec.italic:
        rpr_parts.append("<w:i/>")
    if spec.no_proof:
        rpr_parts.append("<w:noProof/>")
    if spec.color:
        rpr_parts.append(f'<w:color w:val="{spec.color}"/>')
    if spec.size_half_pt is not None:
        rpr_parts.append(f'<w:sz w:val="{spec.size_half_pt}"/>')
        rpr_parts.append(f'<w:szCs w:val="{spec.size_half_pt}"/>')
    if spec.vert_align:
        rpr_parts.append(f'<w:vertAlign w:val="{spec.vert_align}"/>')

    rpr = f"<w:rPr>{''.join(rpr_parts)}</w:rPr>" if rpr_parts else ""

    if "\t" in spec.text:
        parts = spec.text.split("\t")
        inner: list[str] = []
        for i, chunk in enumerate(parts):
            if chunk:
                inner.append(f'<w:t xml:space="preserve">{xml_escape(chunk)}</w:t>')
            if i < len(parts) - 1:
                inner.append("<w:tab/>")
        return f"<w:r>{rpr}{''.join(inner)}</w:r>"

    return f'<w:r>{rpr}<w:t xml:space="preserve">{xml_escape(spec.text)}</w:t></w:r>'


def xml_paragraph(
    runs: list[RunSpec],
    *,
    style: str | None = None,
    keep_next: bool = False,
    keep_lines: bool = False,
    align: str | None = None,
    space_before: int | None = None,
    space_after: int | None = None,
    line: int | None = None,
    indent_left: int | None = None,
    indent_hanging: int | None = None,
) -> str:
    ppr_parts: list[str] = []
    if style:
        ppr_parts.append(f'<w:pStyle w:val="{style}"/>')
    if keep_next:
        ppr_parts.append("<w:keepNext/>")
    if keep_lines:
        ppr_parts.append("<w:keepLines/>")
    if space_before is not None or space_after is not None or line is not None:
        attrs: list[str] = []
        if space_before is not None:
            attrs.append(f'w:before="{space_before}"')
        if space_after is not None:
            attrs.append(f'w:after="{space_after}"')
        if line is not None:
            attrs.append(f'w:line="{line}" w:lineRule="auto"')
        ppr_parts.append(f"<w:spacing {' '.join(attrs)}/>")
    if indent_left is not None or indent_hanging is not None:
        iattrs: list[str] = []
        if indent_left is not None:
            iattrs.append(f'w:left="{indent_left}"')
        if indent_hanging is not None:
            iattrs.append(f'w:hanging="{indent_hanging}"')
        ppr_parts.append(f"<w:ind {' '.join(iattrs)}/>")
    if align:
        ppr_parts.append(f'<w:jc w:val="{align}"/>')

    ppr = f"<w:pPr>{''.join(ppr_parts)}</w:pPr>" if ppr_parts else ""
    body = "".join(xml_run(r) for r in runs)
    return f"<w:p>{ppr}{body}</w:p>"


def xml_image_paragraph(
    rid: str,
    doc_pr_id: int,
    name: str,
    descr: str,
    width_px: int,
    height_px: int,
) -> str:
    cx = TEXT_WIDTH_EMU
    cy = int(round(cx * height_px / width_px))
    name_esc = xml_escape(name, {'"': "&quot;"})
    descr_esc = xml_escape(descr, {'"': "&quot;"})
    return (
        "<w:p>"
        "<w:pPr>"
        "<w:keepNext/>"
        '<w:spacing w:before="180" w:after="80" w:line="240" w:lineRule="auto"/>'
        '<w:jc w:val="center"/>'
        "</w:pPr>"
        "<w:r>"
        "<w:drawing>"
        '<wp:inline distT="0" distB="0" distL="0" distR="0">'
        f'<wp:extent cx="{cx}" cy="{cy}"/>'
        '<wp:effectExtent l="0" t="0" r="0" b="0"/>'
        f'<wp:docPr id="{doc_pr_id}" name="{name_esc}" descr="{descr_esc}"/>'
        "<wp:cNvGraphicFramePr>"
        '<a:graphicFrameLocks noChangeAspect="1"/>'
        "</wp:cNvGraphicFramePr>"
        "<a:graphic>"
        '<a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture">'
        "<pic:pic>"
        "<pic:nvPicPr>"
        f'<pic:cNvPr id="{doc_pr_id + 100}" name="{name_esc}" descr="{descr_esc}"/>'
        "<pic:cNvPicPr/>"
        "</pic:nvPicPr>"
        "<pic:blipFill>"
        f'<a:blip r:embed="{rid}"/>'
        "<a:stretch><a:fillRect/></a:stretch>"
        "</pic:blipFill>"
        "<pic:spPr>"
        "<a:xfrm>"
        '<a:off x="0" y="0"/>'
        f'<a:ext cx="{cx}" cy="{cy}"/>'
        "</a:xfrm>"
        '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom>'
        "</pic:spPr>"
        "</pic:pic>"
        "</a:graphicData>"
        "</a:graphic>"
        "</wp:inline>"
        "</w:drawing>"
        "</w:r>"
        "</w:p>"
    )


def compute_col_twips(table_idx: int, ncols: int) -> list[int]:
    pct_strings = TABLE_COL_WIDTHS.get(table_idx)
    if pct_strings and len(pct_strings) == ncols:
        pcts = [float(p.rstrip("%")) for p in pct_strings]
        total_pct = sum(pcts)
        widths = [int(round(TEXT_WIDTH_TWIPS * p / total_pct)) for p in pcts]
        widths[-1] += TEXT_WIDTH_TWIPS - sum(widths)
        return widths
    base = TEXT_WIDTH_TWIPS // ncols
    widths = [base] * ncols
    widths[-1] += TEXT_WIDTH_TWIPS - sum(widths)
    return widths


def xml_table(
    table_idx: int,
    headers: list[str],
    rows: list[list[str]],
    cites: CitationManager,
) -> str:
    ncols = len(headers)
    col_widths = compute_col_twips(table_idx, ncols)

    tbl_pr = (
        "<w:tblPr>"
        f'<w:tblW w:w="{TEXT_WIDTH_TWIPS}" w:type="dxa"/>'
        '<w:jc w:val="center"/>'
        "<w:tblBorders>"
        f'<w:top w:val="single" w:sz="12" w:space="0" w:color="{COLOR_DEEP_TEAL}"/>'
        '<w:left w:val="none"/>'
        f'<w:bottom w:val="single" w:sz="12" w:space="0" w:color="{COLOR_DEEP_TEAL}"/>'
        '<w:right w:val="none"/>'
        f'<w:insideH w:val="single" w:sz="4" w:space="0" w:color="{COLOR_BORDER}"/>'
        '<w:insideV w:val="none"/>'
        "</w:tblBorders>"
        '<w:tblLayout w:type="fixed"/>'
        "<w:tblCellMar>"
        '<w:top w:w="70" w:type="dxa"/>'
        '<w:left w:w="80" w:type="dxa"/>'
        '<w:bottom w:w="70" w:type="dxa"/>'
        '<w:right w:w="80" w:type="dxa"/>'
        "</w:tblCellMar>"
        "</w:tblPr>"
    )

    tbl_grid = (
        "<w:tblGrid>"
        + "".join(f'<w:gridCol w:w="{w}"/>' for w in col_widths)
        + "</w:tblGrid>"
    )

    tr_parts: list[str] = []

    # Header row (repeats across page breaks)
    hdr_cells: list[str] = []
    for c_idx, h_text in enumerate(headers):
        runs = parse_inline_runs(
            h_text,
            cites,
            bold=True,
            color=COLOR_WHITE,
            size_half_pt=17,  # 8.5 pt
        )
        p_xml = xml_paragraph(runs, space_before=0, space_after=0, line=240)
        hdr_cells.append(
            "<w:tc>"
            "<w:tcPr>"
            f'<w:tcW w:w="{col_widths[c_idx]}" w:type="dxa"/>'
            f'<w:shd w:val="clear" w:color="auto" w:fill="{COLOR_DEEP_TEAL}"/>'
            '<w:vAlign w:val="center"/>'
            "</w:tcPr>"
            f"{p_xml}"
            "</w:tc>"
        )
    tr_parts.append(
        "<w:tr>"
        "<w:trPr><w:cantSplit/><w:tblHeader/></w:trPr>"
        + "".join(hdr_cells)
        + "</w:tr>"
    )

    stripe_idx = 0
    for r in rows:
        cells = r + [""] * (ncols - len(r))
        if (
            cells[0].startswith("**")
            and cells[0].endswith("**")
            and all(not c.strip() for c in cells[1:])
        ):
            group_label = cells[0][2:-2].strip()
            p_xml = xml_paragraph(
                [RunSpec(group_label, bold=True, color=COLOR_DEEP_TEAL, size_half_pt=17)],
                space_before=20,
                space_after=20,
                line=240,
            )
            tr_parts.append(
                "<w:tr>"
                "<w:trPr><w:cantSplit/></w:trPr>"
                "<w:tc>"
                "<w:tcPr>"
                f'<w:tcW w:w="{TEXT_WIDTH_TWIPS}" w:type="dxa"/>'
                f'<w:gridSpan w:val="{ncols}"/>'
                f'<w:shd w:val="clear" w:color="auto" w:fill="{COLOR_GROUP_BG}"/>'
                '<w:vAlign w:val="center"/>'
                "</w:tcPr>"
                f"{p_xml}"
                "</w:tc>"
                "</w:tr>"
            )
            stripe_idx = 0
        else:
            fill = COLOR_STRIPE_BG if stripe_idx % 2 == 1 else COLOR_WHITE
            stripe_idx += 1
            td_parts: list[str] = []
            for c_idx, cell in enumerate(cells[:ncols]):
                runs = parse_inline_runs(
                    cell,
                    cites,
                    bold=(c_idx == 0),
                    color=COLOR_DEEP_TEAL if c_idx == 0 else COLOR_BODY,
                    size_half_pt=17,  # 8.5 pt
                )
                p_xml = xml_paragraph(runs, space_before=0, space_after=0, line=240)
                td_parts.append(
                    "<w:tc>"
                    "<w:tcPr>"
                    f'<w:tcW w:w="{col_widths[c_idx]}" w:type="dxa"/>'
                    f'<w:shd w:val="clear" w:color="auto" w:fill="{fill}"/>'
                    '<w:vAlign w:val="top"/>'
                    "</w:tcPr>"
                    f"{p_xml}"
                    "</w:tc>"
                )
            tr_parts.append(
                "<w:tr>"
                "<w:trPr><w:cantSplit/></w:trPr>"
                + "".join(td_parts)
                + "</w:tr>"
            )

    return f"<w:tbl>{tbl_pr}{tbl_grid}{''.join(tr_parts)}</w:tbl>"


# ---------------------------------------------------------------------------
# Static OOXML parts (styles, settings, header, footer, rels, props)
# ---------------------------------------------------------------------------


def build_styles_xml() -> str:
    return f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:styles xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
  <w:docDefaults>
    <w:rPrDefault>
      <w:rPr>
        <w:rFonts w:ascii="Calibri" w:hAnsi="Calibri" w:cs="Calibri" w:eastAsia="Calibri"/>
        <w:color w:val="{COLOR_BODY}"/>
        <w:sz w:val="22"/>
        <w:szCs w:val="22"/>
        <w:lang w:val="en-US" w:eastAsia="en-US" w:bidi="ar-SA"/>
      </w:rPr>
    </w:rPrDefault>
    <w:pPrDefault>
      <w:pPr>
        <w:spacing w:after="140" w:line="300" w:lineRule="auto"/>
      </w:pPr>
    </w:pPrDefault>
  </w:docDefaults>

  <w:style w:type="paragraph" w:default="1" w:styleId="Normal">
    <w:name w:val="Normal"/>
    <w:qFormat/>
  </w:style>

  <w:style w:type="paragraph" w:styleId="Title">
    <w:name w:val="Title"/>
    <w:basedOn w:val="Normal"/>
    <w:next w:val="Normal"/>
    <w:qFormat/>
    <w:pPr>
      <w:keepNext/>
      <w:spacing w:before="0" w:after="120" w:line="276" w:lineRule="auto"/>
    </w:pPr>
    <w:rPr>
      <w:b/>
      <w:color w:val="{COLOR_DEEP_TEAL}"/>
      <w:sz w:val="36"/>
      <w:szCs w:val="36"/>
    </w:rPr>
  </w:style>

  <w:style w:type="paragraph" w:styleId="Subtitle">
    <w:name w:val="Subtitle"/>
    <w:basedOn w:val="Normal"/>
    <w:next w:val="Normal"/>
    <w:qFormat/>
    <w:pPr>
      <w:spacing w:before="0" w:after="240" w:line="276" w:lineRule="auto"/>
    </w:pPr>
    <w:rPr>
      <w:i/>
      <w:color w:val="{COLOR_MUTED}"/>
      <w:sz w:val="20"/>
      <w:szCs w:val="20"/>
    </w:rPr>
  </w:style>

  <w:style w:type="paragraph" w:styleId="Heading1">
    <w:name w:val="heading 1"/>
    <w:basedOn w:val="Normal"/>
    <w:next w:val="Normal"/>
    <w:qFormat/>
    <w:pPr>
      <w:keepNext/>
      <w:keepLines/>
      <w:pBdr>
        <w:bottom w:val="single" w:sz="6" w:space="4" w:color="{COLOR_BORDER}"/>
      </w:pBdr>
      <w:spacing w:before="320" w:after="140" w:line="276" w:lineRule="auto"/>
      <w:outlineLvl w:val="0"/>
    </w:pPr>
    <w:rPr>
      <w:b/>
      <w:color w:val="{COLOR_DEEP_TEAL}"/>
      <w:sz w:val="28"/>
      <w:szCs w:val="28"/>
    </w:rPr>
  </w:style>

  <w:style w:type="paragraph" w:styleId="Heading2">
    <w:name w:val="heading 2"/>
    <w:basedOn w:val="Normal"/>
    <w:next w:val="Normal"/>
    <w:qFormat/>
    <w:pPr>
      <w:keepNext/>
      <w:keepLines/>
      <w:spacing w:before="240" w:after="100" w:line="276" w:lineRule="auto"/>
      <w:outlineLvl w:val="1"/>
    </w:pPr>
    <w:rPr>
      <w:b/>
      <w:color w:val="{COLOR_ACCENT_TEAL}"/>
      <w:sz w:val="24"/>
      <w:szCs w:val="24"/>
    </w:rPr>
  </w:style>

  <w:style w:type="paragraph" w:styleId="Heading3">
    <w:name w:val="heading 3"/>
    <w:basedOn w:val="Normal"/>
    <w:next w:val="Normal"/>
    <w:qFormat/>
    <w:pPr>
      <w:keepNext/>
      <w:keepLines/>
      <w:spacing w:before="180" w:after="80" w:line="276" w:lineRule="auto"/>
      <w:outlineLvl w:val="2"/>
    </w:pPr>
    <w:rPr>
      <w:b/>
      <w:color w:val="{COLOR_DEEP_TEAL}"/>
      <w:sz w:val="22"/>
      <w:szCs w:val="22"/>
    </w:rPr>
  </w:style>

  <w:style w:type="paragraph" w:styleId="Caption">
    <w:name w:val="caption"/>
    <w:basedOn w:val="Normal"/>
    <w:next w:val="Normal"/>
    <w:qFormat/>
    <w:pPr>
      <w:spacing w:before="60" w:after="220" w:line="264" w:lineRule="auto"/>
    </w:pPr>
    <w:rPr>
      <w:color w:val="{COLOR_MUTED}"/>
      <w:sz w:val="19"/>
      <w:szCs w:val="19"/>
    </w:rPr>
  </w:style>

  <w:style w:type="paragraph" w:styleId="TableCaption">
    <w:name w:val="Table Caption"/>
    <w:basedOn w:val="Normal"/>
    <w:next w:val="Normal"/>
    <w:pPr>
      <w:keepNext/>
      <w:spacing w:before="220" w:after="80" w:line="264" w:lineRule="auto"/>
    </w:pPr>
    <w:rPr>
      <w:color w:val="{COLOR_DEEP_TEAL}"/>
      <w:sz w:val="20"/>
      <w:szCs w:val="20"/>
    </w:rPr>
  </w:style>

  <w:style w:type="paragraph" w:styleId="Reference">
    <w:name w:val="Reference"/>
    <w:basedOn w:val="Normal"/>
    <w:pPr>
      <w:tabs>
        <w:tab w:val="left" w:pos="420"/>
      </w:tabs>
      <w:spacing w:before="0" w:after="80" w:line="264" w:lineRule="auto"/>
      <w:ind w:left="420" w:hanging="420"/>
    </w:pPr>
    <w:rPr>
      <w:sz w:val="19"/>
      <w:szCs w:val="19"/>
    </w:rPr>
  </w:style>

  <w:style w:type="paragraph" w:styleId="Header">
    <w:name w:val="header"/>
    <w:basedOn w:val="Normal"/>
    <w:pPr>
      <w:spacing w:before="0" w:after="0" w:line="240" w:lineRule="auto"/>
    </w:pPr>
    <w:rPr>
      <w:color w:val="{COLOR_MUTED}"/>
      <w:sz w:val="17"/>
      <w:szCs w:val="17"/>
    </w:rPr>
  </w:style>

  <w:style w:type="paragraph" w:styleId="Footer">
    <w:name w:val="footer"/>
    <w:basedOn w:val="Normal"/>
    <w:pPr>
      <w:spacing w:before="0" w:after="0" w:line="240" w:lineRule="auto"/>
    </w:pPr>
    <w:rPr>
      <w:color w:val="{COLOR_MUTED}"/>
      <w:sz w:val="17"/>
      <w:szCs w:val="17"/>
    </w:rPr>
  </w:style>
</w:styles>
"""


def build_settings_xml() -> str:
    return """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:settings xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
  <w:zoom w:percent="100"/>
  <w:proofState w:spelling="dirty" w:grammar="dirty"/>
  <w:defaultTabStop w:val="720"/>
  <w:compat>
    <w:compatSetting w:name="compatibilityMode" w:uri="http://schemas.microsoft.com/office/word" w:val="15"/>
  </w:compat>
  <w:themeFontLang w:val="en-US"/>
</w:settings>
"""


def build_header_xml(running_title: str) -> str:
    return f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:hdr xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
  <w:p>
    <w:pPr>
      <w:pStyle w:val="Header"/>
      <w:jc w:val="right"/>
    </w:pPr>
    <w:r>
      <w:t xml:space="preserve">{xml_escape(running_title)}</w:t>
    </w:r>
  </w:p>
</w:hdr>
"""


def build_footer_xml() -> str:
    return """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:ftr xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
  <w:p>
    <w:pPr>
      <w:pStyle w:val="Footer"/>
      <w:jc w:val="center"/>
    </w:pPr>
    <w:r><w:t xml:space="preserve">Page </w:t></w:r>
    <w:r><w:fldChar w:fldCharType="begin"/></w:r>
    <w:r><w:instrText xml:space="preserve"> PAGE </w:instrText></w:r>
    <w:r><w:fldChar w:fldCharType="separate"/></w:r>
    <w:r><w:t>1</w:t></w:r>
    <w:r><w:fldChar w:fldCharType="end"/></w:r>
    <w:r><w:t xml:space="preserve"> of </w:t></w:r>
    <w:r><w:fldChar w:fldCharType="begin"/></w:r>
    <w:r><w:instrText xml:space="preserve"> NUMPAGES </w:instrText></w:r>
    <w:r><w:fldChar w:fldCharType="separate"/></w:r>
    <w:r><w:t>1</w:t></w:r>
    <w:r><w:fldChar w:fldCharType="end"/></w:r>
  </w:p>
</w:ftr>
"""


def build_content_types_xml(has_png: bool) -> str:
    png_default = (
        '  <Default Extension="png" ContentType="image/png"/>\n' if has_png else ""
    )
    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">\n'
        '  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>\n'
        '  <Default Extension="xml" ContentType="application/xml"/>\n'
        f"{png_default}"
        '  <Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>\n'
        '  <Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>\n'
        '  <Override PartName="/word/settings.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.settings+xml"/>\n'
        '  <Override PartName="/word/header1.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.header+xml"/>\n'
        '  <Override PartName="/word/footer1.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.footer+xml"/>\n'
        '  <Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>\n'
        '  <Override PartName="/docProps/app.xml" ContentType="application/vnd.openxmlformats-officedocument.extended-properties+xml"/>\n'
        "</Types>\n"
    )


def build_root_rels_xml() -> str:
    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">\n'
        '  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>\n'
        '  <Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/>\n'
        '  <Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/extended-properties" Target="docProps/app.xml"/>\n'
        "</Relationships>\n"
    )


def build_document_rels_xml(image_rels: list[tuple[str, str]]) -> str:
    items = [
        '  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>',
        '  <Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/settings" Target="settings.xml"/>',
        '  <Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/header" Target="header1.xml"/>',
        '  <Relationship Id="rId4" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/footer" Target="footer1.xml"/>',
    ]
    for rid, target in image_rels:
        items.append(
            f'  <Relationship Id="{rid}" '
            f'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" '
            f'Target="{target}"/>'
        )
    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">\n'
        + "\n".join(items)
        + "\n</Relationships>\n"
    )


def build_core_props_xml(title: str) -> str:
    now = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    return f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:dcterms="http://purl.org/dc/terms/" xmlns:dcmitype="http://purl.org/dc/dcmitype/" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">
  <dc:title>{xml_escape(title)}</dc:title>
  <dc:language>en-US</dc:language>
  <dcterms:created xsi:type="dcterms:W3CDTF">{now}</dcterms:created>
  <dcterms:modified xsi:type="dcterms:W3CDTF">{now}</dcterms:modified>
</cp:coreProperties>
"""


def build_app_props_xml() -> str:
    return """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties">
  <Application>pepreview build_docx.py</Application>
</Properties>
"""


# ---------------------------------------------------------------------------
# Manuscript parsing & DOCX assembly
# ---------------------------------------------------------------------------


def rasterize_svg_to_png(svg_path: Path, dpi: int = 300) -> tuple[bytes, int, int]:
    doc = pymupdf.open(svg_path)
    try:
        pix = doc[0].get_pixmap(dpi=dpi)
        return pix.tobytes("png"), pix.width, pix.height
    finally:
        doc.close()


def parse_manuscript_blocks(raw_lines: list[str]) -> list[dict[str, object]]:
    blocks: list[dict[str, object]] = []
    i = 0
    n = len(raw_lines)
    while i < n:
        stripped = raw_lines[i].strip()
        if not stripped:
            i += 1
            continue

        hm = re.match(r"^(#{1,4})\s+(.*)$", stripped)
        if hm:
            blocks.append(
                {"type": "heading", "level": len(hm.group(1)), "text": hm.group(2).strip()}
            )
            i += 1
            continue

        im = re.match(r"^!\[(.*?)\]\((.*?)\)$", stripped)
        if im:
            blocks.append(
                {"type": "image", "alt": im.group(1).strip(), "src": im.group(2).strip()}
            )
            i += 1
            continue

        if stripped.startswith("|") and i + 1 < n and re.match(
            r"^\|[\s:|-]+\|$", raw_lines[i + 1].strip()
        ):
            tlines: list[str] = []
            while i < n and raw_lines[i].strip().startswith("|"):
                tlines.append(raw_lines[i])
                i += 1
            headers, rows = parse_table_rows(tlines)
            blocks.append({"type": "table", "headers": headers, "rows": rows})
            continue

        plines: list[str] = []
        while i < n:
            cur = raw_lines[i].strip()
            if (
                not cur
                or re.match(r"^#{1,4}\s+", cur)
                or re.match(r"^!\[.*?\]\(.*?\)$", cur)
                or cur.startswith("|")
            ):
                break
            plines.append(cur)
            i += 1
        blocks.append({"type": "paragraph", "text": " ".join(plines)})
    return blocks


def build_docx(manuscript_path: Path, output_path: Path, dpi: int = 300) -> dict[str, int]:
    bib = parse_bibtex(BIB_PATH)
    cites = CitationManager(bib)
    raw_lines = manuscript_path.read_text(encoding="utf-8").splitlines()
    blocks = parse_manuscript_blocks(raw_lines)
    asset_dir = manuscript_path.parent

    title = ""
    body_xml: list[str] = []
    media_files: dict[str, bytes] = {}
    image_rels: list[tuple[str, str]] = []
    fig_count = 0
    table_count = 0
    para_count = 0
    start_idx = 0

    if blocks and blocks[0]["type"] == "heading" and blocks[0]["level"] == 1:
        title = str(blocks[0]["text"])
        body_xml.append(xml_paragraph([RunSpec(title)], style="Title"))
        start_idx = 1
        if (
            start_idx < len(blocks)
            and blocks[start_idx]["type"] == "paragraph"
            and str(blocks[start_idx]["text"]).startswith("*")
            and str(blocks[start_idx]["text"]).endswith("*")
        ):
            sub_text = str(blocks[start_idx]["text"]).strip("*")
            body_xml.append(
                xml_paragraph(parse_inline_runs(sub_text, cites), style="Subtitle")
            )
            start_idx += 1

    current_h2 = ""
    idx = start_idx
    while idx < len(blocks):
        blk = blocks[idx]
        btype = blk["type"]

        if btype == "heading":
            level = int(blk["level"])
            htext = str(blk["text"])
            if level == 2:
                current_h2 = htext.lower()
                style = "Heading1"
            elif level == 3:
                style = "Heading2"
            else:
                style = "Heading3"
            body_xml.append(xml_paragraph([RunSpec(htext)], style=style))
            idx += 1
            continue

        if current_h2 == "references":
            idx += 1
            continue

        if btype == "image":
            fig_count += 1
            src_rel = str(blk["src"])
            alt = str(blk["alt"])
            svg_path = asset_dir / src_rel
            if not svg_path.exists():
                raise FileNotFoundError(f"Figure not found: {svg_path}")
            png_bytes, width_px, height_px = rasterize_svg_to_png(svg_path, dpi=dpi)
            media_name = f"fig{fig_count}.png"
            media_files[f"word/media/{media_name}"] = png_bytes
            rid = f"rId{4 + fig_count}"
            image_rels.append((rid, f"media/{media_name}"))

            body_xml.append(
                xml_image_paragraph(
                    rid=rid,
                    doc_pr_id=fig_count,
                    name=f"Figure {fig_count}",
                    descr=alt,
                    width_px=width_px,
                    height_px=height_px,
                )
            )
            if idx + 1 < len(blocks) and blocks[idx + 1]["type"] == "paragraph":
                next_text = str(blocks[idx + 1]["text"])
                if next_text.startswith("**Fig "):
                    body_xml.append(
                        xml_paragraph(
                            parse_inline_runs(next_text, cites),
                            style="Caption",
                        )
                    )
                    idx += 1
            idx += 1
            continue

        if (
            btype == "paragraph"
            and str(blk["text"]).startswith("**Table ")
            and idx + 1 < len(blocks)
            and blocks[idx + 1]["type"] == "table"
        ):
            table_count += 1
            body_xml.append(
                xml_paragraph(
                    parse_inline_runs(str(blk["text"]), cites),
                    style="TableCaption",
                )
            )
            tbl = blocks[idx + 1]
            headers = list(tbl["headers"])  # type: ignore[arg-type]
            rows = list(tbl["rows"])  # type: ignore[arg-type]
            body_xml.append(xml_table(table_count, headers, rows, cites))
            # Small spacer paragraph after table for clean separation
            body_xml.append(xml_paragraph([], space_before=0, space_after=100, line=240))
            idx += 2
            continue

        if btype == "paragraph":
            body_xml.append(
                xml_paragraph(
                    parse_inline_runs(str(blk["text"]), cites),
                    style="Normal",
                )
            )
            para_count += 1
            idx += 1
            continue

        idx += 1

    if current_h2 == "references":
        for num, key in enumerate(cites.ordered_keys, start=1):
            body_xml.append(
                xml_paragraph(vancouver_entry_runs(num, bib[key]), style="Reference")
            )

    sect_pr = (
        "<w:sectPr>"
        '<w:headerReference w:type="default" r:id="rId3"/>'
        '<w:footerReference w:type="default" r:id="rId4"/>'
        '<w:footerReference w:type="first" r:id="rId4"/>'
        f'<w:pgSz w:w="{PAGE_WIDTH_TWIPS}" w:h="{PAGE_HEIGHT_TWIPS}"/>'
        f'<w:pgMar w:top="{MARGIN_TWIPS}" w:right="{MARGIN_TWIPS}" '
        f'w:bottom="{MARGIN_TWIPS}" w:left="{MARGIN_TWIPS}" '
        'w:header="720" w:footer="720" w:gutter="0"/>'
        "<w:titlePg/>"
        "</w:sectPr>"
    )

    document_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        '<w:document '
        'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
        'xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing" '
        'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
        'xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture">\n'
        "<w:body>\n"
        + "\n".join(body_xml)
        + "\n"
        + sect_pr
        + "\n</w:body>\n"
        "</w:document>\n"
    )

    running_title = (
        title.split(":", 1)[0].strip() if ":" in title else title
    ) or "De Novo Binder Design Review"

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(output_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", build_content_types_xml(bool(media_files)))
        zf.writestr("_rels/.rels", build_root_rels_xml())
        zf.writestr("docProps/core.xml", build_core_props_xml(title))
        zf.writestr("docProps/app.xml", build_app_props_xml())
        zf.writestr("word/document.xml", document_xml)
        zf.writestr("word/_rels/document.xml.rels", build_document_rels_xml(image_rels))
        zf.writestr("word/styles.xml", build_styles_xml())
        zf.writestr("word/settings.xml", build_settings_xml())
        zf.writestr("word/header1.xml", build_header_xml(running_title))
        zf.writestr("word/footer1.xml", build_footer_xml())
        for media_path, data in media_files.items():
            zf.writestr(media_path, data)

    return {
        "paragraphs": para_count,
        "figures": fig_count,
        "tables": table_count,
        "references": len(cites.ordered_keys),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--input",
        type=Path,
        default=DEFAULT_MANUSCRIPT,
        help="Input Markdown manuscript (default: manuscript/manuscript.md)",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT,
        help="Output .docx file (default: manuscript/manuscript.docx)",
    )
    parser.add_argument(
        "--dpi",
        type=int,
        default=300,
        help="Rasterization DPI for SVG figures (default: 300)",
    )
    args = parser.parse_args()

    stats = build_docx(args.input, args.output, dpi=args.dpi)
    print(
        f"Built {args.output} "
        f"({stats['paragraphs']} prose paragraphs, {stats['figures']} figures, "
        f"{stats['tables']} tables, {stats['references']} references)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
