#!/usr/bin/env python3
"""Build 5 self-contained HTML review pages in `reviews/v1/` for the V1 → V2 pass.

Pages generated in `reviews/v1/`:
  1. 01_intro_conclusions.html      — Title, Introduction, and Conclusions (together)
  2. 02_section1_architectures.html — Section 1 (with Fig 1 illustration)
  3. 03_section2_workflows.html     — Section 2 (with Fig 2 illustration + Table 1 placeholder)
  4. 04_section3_evidence.html      — Section 3 (with Table 2 placeholder)
  5. 05_section4_translation.html   — Section 4

Every page displays the full continuous section prose with wording added or
revised relative to V1 (`manuscript/v1/manuscript.md`) rendered in bold,
a PLOS Computational Biology length counter (3,000–6,000 word target),
full-manuscript Vancouver citation numbering, embedded SVG figures, and clean
table placeholders.

Uses only the Python standard library (reusing BibTeX/citation helpers from
`scripts/build_site.py`).
"""

from __future__ import annotations

import base64
import difflib
import html
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import build_site  # noqa: E402

V1_PATH = ROOT / "manuscript" / "v1" / "manuscript.md"
V2_PATH = ROOT / "draft" / "manuscript.md"
DRAFT_DIR = ROOT / "draft"
BIB_PATH = ROOT / "literature" / "refs.bib"
OUT_DIR = ROOT / "reviews" / "v1"

PLOS_MIN_WORDS = 3000
PLOS_MAX_WORDS = 6000


# ---------------------------------------------------------------------------
# Manuscript block parsing
# ---------------------------------------------------------------------------


@dataclass
class Block:
    kind: str  # heading, paragraph, figure, table
    text: str = ""
    level: int = 0
    alt: str = ""
    src: str = ""
    caption: str = ""
    headers: list[str] = field(default_factory=list)
    rows: list[list[str]] = field(default_factory=list)
    table_num: int = 0
    fig_num: int = 0


@dataclass
class SectionDoc:
    title: str
    slug: str
    blocks: list[Block] = field(default_factory=list)


def parse_manuscript_sections(path: Path) -> tuple[str, str, list[SectionDoc]]:
    """Parse a manuscript markdown file into (title, subtitle, sections)."""
    raw_lines = path.read_text(encoding="utf-8").splitlines()
    raw_blocks: list[dict[str, object]] = []
    i = 0
    n = len(raw_lines)

    while i < n:
        stripped = raw_lines[i].strip()
        if not stripped:
            i += 1
            continue

        hm = re.match(r"^(#{1,4})\s+(.*)$", stripped)
        if hm:
            raw_blocks.append(
                {
                    "type": "heading",
                    "level": len(hm.group(1)),
                    "text": hm.group(2).strip(),
                }
            )
            i += 1
            continue

        im = re.match(r"^!\[(.*?)\]\((.*?)\)$", stripped)
        if im:
            raw_blocks.append(
                {
                    "type": "image",
                    "alt": im.group(1).strip(),
                    "src": im.group(2).strip(),
                }
            )
            i += 1
            continue

        if (
            stripped.startswith("|")
            and i + 1 < n
            and re.match(r"^\|[\s:|-]+\|$", raw_lines[i + 1].strip())
        ):
            tlines: list[str] = []
            while i < n and raw_lines[i].strip().startswith("|"):
                tlines.append(raw_lines[i])
                i += 1
            headers, rows = build_site.parse_table_rows(tlines)
            raw_blocks.append({"type": "table", "headers": headers, "rows": rows})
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
        raw_blocks.append({"type": "paragraph", "text": " ".join(plines)})

    title = ""
    subtitle = ""
    idx = 0
    if raw_blocks and raw_blocks[0]["type"] == "heading" and raw_blocks[0]["level"] == 1:
        title = str(raw_blocks[0]["text"])
        idx = 1
        if (
            idx < len(raw_blocks)
            and raw_blocks[idx]["type"] == "paragraph"
            and str(raw_blocks[idx]["text"]).startswith("*")
            and str(raw_blocks[idx]["text"]).endswith("*")
        ):
            subtitle = str(raw_blocks[idx]["text"])
            idx += 1

    sections: list[SectionDoc] = []
    current: SectionDoc | None = None
    fig_num = 0
    table_num = 0

    while idx < len(raw_blocks):
        blk = raw_blocks[idx]
        btype = blk["type"]

        if btype == "heading" and int(blk["level"]) == 2:
            htext = str(blk["text"])
            current = SectionDoc(title=htext, slug=build_site.slugify(htext))
            sections.append(current)
            idx += 1
            continue

        if current is None:
            idx += 1
            continue

        if btype == "heading":
            current.blocks.append(
                Block(kind="heading", level=int(blk["level"]), text=str(blk["text"]))
            )
            idx += 1
            continue

        if btype == "image":
            fig_num += 1
            caption = ""
            if idx + 1 < len(raw_blocks) and raw_blocks[idx + 1]["type"] == "paragraph":
                nxt = str(raw_blocks[idx + 1]["text"])
                if nxt.startswith("**Fig "):
                    caption = nxt
                    idx += 1
            current.blocks.append(
                Block(
                    kind="figure",
                    alt=str(blk["alt"]),
                    src=str(blk["src"]),
                    caption=caption,
                    fig_num=fig_num,
                )
            )
            idx += 1
            continue

        if (
            btype == "paragraph"
            and str(blk["text"]).startswith("**Table ")
            and idx + 1 < len(raw_blocks)
            and raw_blocks[idx + 1]["type"] == "table"
        ):
            table_num += 1
            tbl = raw_blocks[idx + 1]
            current.blocks.append(
                Block(
                    kind="table",
                    caption=str(blk["text"]),
                    headers=list(tbl["headers"]),  # type: ignore[arg-type]
                    rows=list(tbl["rows"]),  # type: ignore[arg-type]
                    table_num=table_num,
                )
            )
            idx += 2
            continue

        if btype == "paragraph":
            current.blocks.append(Block(kind="paragraph", text=str(blk["text"])))
            idx += 1
            continue

        idx += 1

    return title, subtitle, sections


# ---------------------------------------------------------------------------
# Full-manuscript citation registry (preserving exact Vancouver numbers)
# ---------------------------------------------------------------------------


def build_full_citation_manager(
    sections: list[SectionDoc], bib: dict[str, dict[str, str]]
) -> build_site.CitationManager:
    """Walk the full V2 manuscript in reading order to assign exact citation numbers."""
    cites = build_site.CitationManager(bib)
    cite_re = re.compile(r"\[(@[A-Za-z0-9_:-]+(?:\s*;\s*@[A-Za-z0-9_:-]+)*)\]")

    def scan(text: str) -> None:
        s = build_site.unescape_mdformat(text)
        for m in cite_re.finditer(s):
            for key in re.findall(r"@([A-Za-z0-9_:-]+)", m.group(1)):
                cites.register(key)

    for sec in sections:
        if sec.title.lower() == "references":
            continue
        for blk in sec.blocks:
            if blk.kind == "paragraph":
                scan(blk.text)
            elif blk.kind == "figure":
                scan(blk.caption)
            elif blk.kind == "table":
                scan(blk.caption)
                for h in blk.headers:
                    scan(h)
                for row in blk.rows:
                    for cell in row:
                        scan(cell)
    return cites


def short_ref_tooltip(entry: dict[str, str]) -> str:
    authors = build_site.format_vancouver_authors(entry.get("author", ""), max_authors=2)
    year = build_site.decode_latex(entry.get("year", ""))
    title = build_site.decode_latex(entry.get("title", "")).rstrip(".")
    return f"{authors} ({year}). {title}."


def render_inline_with_tracking(
    text: str,
    cites: build_site.CitationManager,
    bib: dict[str, dict[str, str]],
    page_refs: set[int],
) -> str:
    """Render inline Markdown/math/citations (with tooltips) and record cited ref numbers."""
    s = build_site.unescape_mdformat(text)
    placeholders: list[str] = []

    def _stash(fragment: str) -> str:
        idx = len(placeholders)
        placeholders.append(fragment)
        return f"\x00PH{idx}\x00"

    def _link_num(num: int) -> str:
        key = cites.ordered_keys[num - 1]
        tip = html.escape(short_ref_tooltip(bib[key]), quote=True)
        return f'<a class="cite-link" href="#ref-{num}" title="{tip}">{num}</a>'

    def _cite_sub(m: re.Match[str]) -> str:
        keys = re.findall(r"@([A-Za-z0-9_:-]+)", m.group(1))
        if not keys:
            return m.group(0)
        nums = sorted({cites.key_to_num[k] for k in keys})
        page_refs.update(nums)
        groups: list[list[int]] = []
        for num in nums:
            if not groups or num != groups[-1][-1] + 1:
                groups.append([num])
            else:
                groups[-1].append(num)
        pieces: list[str] = []
        for grp in groups:
            if len(grp) >= 3:
                pieces.append(f"{_link_num(grp[0])}\u2013{_link_num(grp[-1])}")
            else:
                for num in grp:
                    pieces.append(_link_num(num))
        return _stash(f'<span class="cite">[{", ".join(pieces)}]</span>')

    s = re.sub(r"\[(@[A-Za-z0-9_:-]+(?:\s*;\s*@[A-Za-z0-9_:-]+)*)\]", _cite_sub, s)
    s = re.sub(r"\$([^$\n]+)\$", lambda m: _stash(build_site._render_math(m.group(1))), s)
    s = re.sub(
        r"`([^`\n]+)`",
        lambda m: _stash(f"<code>{html.escape(m.group(1))}</code>"),
        s,
    )
    s = html.escape(s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"\*([^*]+?)\*", r"<em>\1</em>", s)

    for idx, frag in enumerate(placeholders):
        s = s.replace(f"\x00PH{idx}\x00", frag)
    return s


# ---------------------------------------------------------------------------
# V1 -> V2 semantic paragraph alignment & phrase-level diff highlighting
# ---------------------------------------------------------------------------

TOKEN_RE = re.compile(
    r"\[@[^\]]+\]"
    r"|\$[^$\n]+\$"
    r"|\*[^*\n]+\*"
    r"|[A-Za-z0-9_\u03b1-\u03c9\u0391-\u03a9\u00c5\u00b5\u2013\u2014-]+(?:['\u2019][A-Za-z]+)?"
    r"|[^\sA-Za-z0-9]"
    r"|\s+"
)


def tokenize(text: str) -> list[str]:
    return TOKEN_RE.findall(build_site.unescape_mdformat(text))


def diff_segments(
    v1_text: str | None,
    v2_text: str,
    *,
    rewrite_threshold: float = 0.85,
) -> tuple[list[tuple[bool, str]], str]:
    """Compute (is_changed, segment_text) spans for v2_text compared to v1_text.

    Returns (segments, status) where status is 'unchanged', 'edited', or 'new'.
    """
    clean_v2 = build_site.unescape_mdformat(v2_text)
    if v1_text is None:
        return [(True, clean_v2)], "new"

    clean_v1 = build_site.unescape_mdformat(v1_text)
    if clean_v1 == clean_v2:
        return [(False, clean_v2)], "unchanged"

    t1 = [t for t in tokenize(clean_v1) if not t.isspace()]
    t2_all = tokenize(clean_v2)
    t2 = [t for t in t2_all if not t.isspace()]
    t2_map = [idx for idx, t in enumerate(t2_all) if not t.isspace()]

    sm = difflib.SequenceMatcher(None, t1, t2, autojunk=False)
    changed = [False] * len(t2)
    for tag, _i1, _i2, j1, j2 in sm.get_opcodes():
        if tag in ("replace", "insert"):
            for j in range(j1, j2):
                changed[j] = True

    # Smooth choppy islands:
    # - any single unchanged token sandwiched between two changed spans
    # - any 2 short tokens (<= 6 chars or punctuation) sandwiched between two changed spans
    n = len(changed)
    i = 0
    while i < n:
        if not changed[i]:
            j = i
            while j < n and not changed[j]:
                j += 1
            if i > 0 and j < n:
                span_len = j - i
                island = [t2[k] for k in range(i, j)]
                if span_len == 1 or (
                    span_len == 2
                    and all(len(w) <= 6 or not w[0].isalnum() for w in island)
                ):
                    for k in range(i, j):
                        changed[k] = True
            i = j
        else:
            i += 1

    # Absorb trailing punctuation directly attached to a changed token when at sentence/clause end
    for k in range(1, n):
        if not changed[k] and t2[k] in ",.;:)" and changed[k - 1]:
            if k + 1 == n or changed[k + 1] or t2[k] == ".":
                changed[k] = True

    ratio_changed = sum(changed) / max(1, n)
    if ratio_changed >= rewrite_threshold:
        return [(True, clean_v2)], "new"

    all_changed = [False] * len(t2_all)
    for idx_tok, flag in enumerate(changed):
        if flag:
            all_changed[t2_map[idx_tok]] = True

    # Include intervening whitespace between two changed tokens inside the same bold span
    for k in range(1, len(t2_all) - 1):
        if t2_all[k].isspace() and all_changed[k - 1] and all_changed[k + 1]:
            all_changed[k] = True

    segments: list[tuple[bool, str]] = []
    for tok, flag in zip(t2_all, all_changed):
        if segments and segments[-1][0] == flag:
            segments[-1] = (flag, segments[-1][1] + tok)
        else:
            segments.append((flag, tok))
    return segments, "edited"


def match_v1_paragraph(
    v2_text: str,
    v1_paragraphs: list[str],
    *,
    min_similarity: float = 0.20,
) -> str | None:
    """Find the best matching V1 paragraph in the same section (handles reordered paragraphs)."""
    clean_v2 = build_site.unescape_mdformat(v2_text)
    for p1 in v1_paragraphs:
        if build_site.unescape_mdformat(p1) == clean_v2:
            return p1

    w2 = clean_v2.split()
    best_sim = 0.0
    best_p1: str | None = None
    for p1 in v1_paragraphs:
        w1 = build_site.unescape_mdformat(p1).split()
        sim = difflib.SequenceMatcher(None, w1, w2).ratio()
        if sim > best_sim:
            best_sim = sim
            best_p1 = p1
    return best_p1 if best_sim >= min_similarity else None


def render_diff_html(
    segments: list[tuple[bool, str]],
    cites: build_site.CitationManager,
    bib: dict[str, dict[str, str]],
    page_refs: set[int],
) -> str:
    """Render diff segments to HTML, wrapping changed spans in <strong class="v2-change">."""
    parts: list[str] = []
    for is_changed, seg_text in segments:
        rendered = render_inline_with_tracking(seg_text, cites, bib, page_refs)
        if is_changed and rendered.strip():
            # Keep leading/trailing whitespace outside <strong>
            m = re.match(r"^(\s*)(.*?)(\s*)$", rendered, flags=re.DOTALL)
            assert m is not None
            lead, core, trail = m.group(1), m.group(2), m.group(3)
            parts.append(f'{lead}<strong class="v2-change">{core}</strong>{trail}')
        else:
            parts.append(rendered)
    return "".join(parts)


# ---------------------------------------------------------------------------
# SVG embedding & Table placeholder rendering
# ---------------------------------------------------------------------------


def svg_data_uri(filename: str) -> str:
    svg_bytes = (DRAFT_DIR / filename).read_bytes()
    b64 = base64.b64encode(svg_bytes).decode("ascii")
    return f"data:image/svg+xml;base64,{b64}"


def render_table_placeholder(blk: Block, unchanged_from_v1: bool) -> str:
    # Strip markdown bold from caption title
    raw_cap = build_site.unescape_mdformat(blk.caption)
    clean_cap = re.sub(r"\*\*(.+?)\*\*", r"\1", raw_cap)

    # Count data rows and group header rows
    data_rows = 0
    group_labels: list[str] = []
    for r in blk.rows:
        if (
            r
            and r[0].startswith("**")
            and r[0].endswith("**")
            and all(not c.strip() for c in r[1:])
        ):
            group_labels.append(r[0][2:-2].strip())
        else:
            data_rows += 1

    col_list = " · ".join(html.escape(h) for h in blk.headers)
    summary_bits = [f"{len(blk.headers)} columns", f"{data_rows} entries"]
    if group_labels:
        summary_bits.append(f"grouped by {', '.join(group_labels)}")
    status_pill = (
        '<span class="ph-status">Unchanged from V1</span>'
        if unchanged_from_v1
        else '<span class="ph-status ph-status-edited">Updated in V2</span>'
    )

    return (
        f'<div class="table-placeholder" id="table-{blk.table_num}">'
        f'<div class="ph-top">'
        f'<span class="ph-kicker">Table {blk.table_num} Placeholder</span>'
        f"{status_pill}"
        f"</div>"
        f'<div class="ph-title">{html.escape(clean_cap)}</div>'
        f'<div class="ph-meta">{html.escape(" · ".join(summary_bits))}</div>'
        f'<div class="ph-cols"><strong>Columns:</strong> {col_list}</div>'
        f"</div>"
    )


def count_words(text: str) -> int:
    cleaned = re.sub(r"\\?\[@[^\]]+\\?\]", "", text)
    return len(cleaned.split())


# ---------------------------------------------------------------------------
# HTML page shell & CSS (Wada Kujaku editorial review layout)
# ---------------------------------------------------------------------------

PAGE_CSS = """
@import url('https://fonts.googleapis.com/css2?family=Geist:wght@400;500;600;700&family=IBM+Plex+Mono:wght@400;600&display=swap');

:root {
  --bg-base:        #F5F7F7;
  --bg-surface:     #FFFFFF;
  --bg-muted:       #E3EBEB;
  --bg-inverse:     #123B3F;
  --text-primary:   #243E47;
  --text-strong:    #091E24;
  --text-secondary: #4D6A74;
  --text-inverse:   #F2F7F6;
  --accent-primary: #0D7372;
  --accent-secondary: #7A5195;
  --accent-tertiary: #C2A14D;
  --border-subtle:  #D3DFDF;
  --border-strong:  #17323A;
  --tint-bg:        #FDF3CF;
  --font-body:      'Geist', -apple-system, BlinkMacSystemFont, 'Segoe UI', system-ui, sans-serif;
  --font-mono:      'IBM Plex Mono', ui-monospace, SFMono-Regular, Menlo, monospace;
}

*, *::before, *::after { box-sizing: border-box; }

html { background: var(--bg-base); }

body {
  margin: 0;
  background: var(--bg-base);
  color: var(--text-primary);
  font-family: var(--font-body);
  font-size: 16px;
  line-height: 1.72;
  font-variant-numeric: lining-nums;
  -webkit-font-smoothing: antialiased;
}

/* Top review navigation bar (screen only) */
.review-nav {
  position: sticky;
  top: 0;
  z-index: 20;
  background: rgba(245, 247, 247, 0.94);
  backdrop-filter: blur(8px);
  border-bottom: 1px solid var(--border-subtle);
}

.review-nav-inner {
  max-width: 54rem;
  margin: 0 auto;
  padding: 0.65rem 1.5rem;
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 0.65rem 1rem;
}

.nav-links {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.35rem;
}

.nav-links a {
  font-size: 0.81rem;
  font-weight: 500;
  color: var(--text-secondary);
  text-decoration: none;
  padding: 0.32rem 0.68rem;
  border-radius: 999px;
  border: 1px solid transparent;
  transition: background 0.15s ease, color 0.15s ease;
}

.nav-links a:hover {
  background: var(--bg-muted);
  color: var(--bg-inverse);
}

.nav-links a.active {
  background: var(--bg-inverse);
  color: var(--text-inverse);
  font-weight: 600;
}

.nav-controls {
  display: flex;
  align-items: center;
  gap: 0.65rem;
}

.legend-pill {
  font-size: 0.78rem;
  color: var(--text-secondary);
  background: var(--bg-surface);
  border: 1px solid var(--border-subtle);
  padding: 0.25rem 0.65rem;
  border-radius: 999px;
}

.legend-pill strong {
  color: var(--text-strong);
  font-weight: 700;
}

.tint-toggle {
  font-family: var(--font-body);
  font-size: 0.78rem;
  font-weight: 600;
  color: var(--accent-primary);
  background: var(--bg-surface);
  border: 1px solid var(--accent-primary);
  padding: 0.26rem 0.7rem;
  border-radius: 999px;
  cursor: pointer;
}

.tint-toggle:hover {
  background: #E8F3F2;
}

.tint-toggle[aria-pressed="true"] {
  background: var(--accent-primary);
  color: #FFFFFF;
}

/* Main article container */
.page {
  max-width: 54rem;
  margin: 0 auto;
  padding: 2rem 1.5rem 4.5rem;
}

/* Banner header */
.page-banner {
  background: var(--bg-inverse);
  color: var(--text-inverse);
  border-radius: 10px;
  padding: 1.65rem 1.9rem;
  margin-bottom: 2rem;
}

.banner-kicker {
  font-family: var(--font-mono);
  font-size: 0.74rem;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: var(--accent-tertiary);
  font-weight: 600;
  margin-bottom: 0.45rem;
}

.page-banner h1 {
  margin: 0 0 0.55rem;
  font-size: clamp(1.45rem, 2.5vw, 1.9rem);
  line-height: 1.24;
  letter-spacing: -0.02em;
  font-weight: 500;
  color: #D9E8E7;
}

.page-banner h1 .v2-change {
  font-weight: 700;
  color: #FFFFFF;
  text-decoration: underline;
  text-decoration-color: rgba(194, 161, 77, 0.7);
  text-decoration-thickness: 2px;
  text-underline-offset: 4px;
}

.page-banner h1.section-title {
  font-weight: 700;
  color: #FFFFFF;
}

.banner-sub {
  margin: 0 0 0.9rem;
  font-size: 0.88rem;
  line-height: 1.48;
  color: #C3D9D8;
}

.banner-sub code, .banner-sub em {
  color: #EAF3F2;
}

.banner-pills {
  display: flex;
  flex-wrap: wrap;
  gap: 0.45rem;
}

.banner-pill {
  font-family: var(--font-mono);
  font-size: 0.73rem;
  padding: 0.22rem 0.62rem;
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.11);
  color: #E7F2F1;
  border: 1px solid rgba(255, 255, 255, 0.16);
}

.banner-pill.pill-accent {
  background: rgba(194, 161, 77, 0.2);
  border-color: rgba(194, 161, 77, 0.45);
  color: #F7E8BA;
}

/* PLOS manuscript length counter strip */
.length-strip {
  background: var(--bg-surface);
  border: 1px solid var(--border-subtle);
  border-left: 4px solid var(--accent-primary);
  border-radius: 8px;
  padding: 0.9rem 1.2rem;
  margin-bottom: 1.5rem;
}

.length-strip.status-warn { border-left-color: var(--accent-tertiary); }
.length-strip.status-over { border-left-color: #B42318; }

.length-top {
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  justify-content: space-between;
  gap: 0.35rem 1rem;
  margin-bottom: 0.55rem;
}

.length-title {
  font-family: var(--font-mono);
  font-size: 0.74rem;
  font-weight: 700;
  letter-spacing: 0.06em;
  text-transform: uppercase;
  color: var(--bg-inverse);
}

.length-badge {
  font-family: var(--font-mono);
  font-size: 0.74rem;
  font-weight: 600;
  padding: 0.14rem 0.58rem;
  border-radius: 999px;
  background: #E4F4EE;
  color: #145A38;
  border: 1px solid #B7E2CF;
}

.length-strip.status-warn .length-badge {
  background: #FBF4DF;
  color: #6B4F08;
  border-color: #E5D4A4;
}

.length-strip.status-over .length-badge {
  background: #FEECEB;
  color: #912018;
  border-color: #F5C2BE;
}

.length-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(175px, 1fr));
  gap: 0.5rem 1rem;
  margin-bottom: 0.65rem;
}

.length-metric {
  display: flex;
  flex-direction: column;
}

.length-label {
  font-size: 0.73rem;
  color: var(--text-secondary);
}

.length-value {
  font-family: var(--font-mono);
  font-size: 0.9rem;
  font-weight: 600;
  color: var(--text-strong);
}

.length-delta {
  font-weight: 500;
  font-size: 0.8rem;
  color: var(--text-secondary);
}

.length-delta.delta-up { color: #7A5195; }
.length-delta.delta-down { color: #145A38; }

.meter-wrap {
  position: relative;
  height: 10px;
  background: var(--bg-muted);
  border-radius: 999px;
  overflow: visible;
}

.meter-target-zone {
  position: absolute;
  top: 0;
  bottom: 0;
  left: 50%;
  right: 0;
  background: rgba(13, 115, 114, 0.13);
  border-left: 1.5px dashed rgba(13, 115, 114, 0.5);
  border-radius: 0 999px 999px 0;
}

.meter-fill {
  position: relative;
  height: 100%;
  background: var(--accent-primary);
  border-radius: 999px;
}

.length-strip.status-warn .meter-fill { background: var(--accent-tertiary); }
.length-strip.status-over .meter-fill { background: #B42318; }

.meter-v1-tick {
  position: absolute;
  top: -3px;
  bottom: -3px;
  width: 2px;
  background: var(--bg-inverse);
  border-radius: 1px;
}

.meter-ticks {
  display: flex;
  justify-content: space-between;
  font-family: var(--font-mono);
  font-size: 0.69rem;
  color: var(--text-secondary);
  margin-top: 0.32rem;
}

/* Manuscript sheet surface */
.sheet {
  background: var(--bg-surface);
  border: 1px solid var(--border-subtle);
  border-radius: 10px;
  padding: clamp(1.5rem, 3.5vw, 2.5rem) clamp(1.4rem, 4vw, 2.75rem);
}

.section-block + .section-block {
  margin-top: 2.25rem;
}

.section-head {
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  justify-content: space-between;
  gap: 0.5rem 1rem;
  padding-bottom: 0.45rem;
  margin: 0 0 1.15rem;
  border-bottom: 2px solid var(--accent-primary);
}

.section-head h2 {
  margin: 0;
  font-size: 1.38rem;
  line-height: 1.25;
  letter-spacing: -0.02em;
  color: var(--bg-inverse);
}

.section-note {
  font-family: var(--font-mono);
  font-size: 0.73rem;
  color: var(--accent-primary);
  background: #E9F4F3;
  border: 1px solid #C6DFDE;
  padding: 0.18rem 0.58rem;
  border-radius: 999px;
  font-weight: 600;
}

.sheet h3 {
  font-size: 1.12rem;
  line-height: 1.32;
  font-weight: 600;
  color: var(--accent-primary);
  margin: 1.9rem 0 0.65rem;
  letter-spacing: -0.01em;
}

.sheet p {
  margin: 0 0 1.05rem;
  color: var(--text-primary);
}

.sheet p:last-child {
  margin-bottom: 0;
}

/* Bold V2 changes — unmistakable on screen and print */
.sheet .v2-change {
  font-weight: 700;
  color: var(--text-strong);
}

body.tint-on .sheet .v2-change {
  background: var(--tint-bg);
  border-radius: 3px;
  padding: 0.04em 0.14em;
  box-decoration-break: clone;
  -webkit-box-decoration-break: clone;
}

/* Echo bridge divider between Intro and Conclusions */
.echo-bridge {
  margin: 2.25rem 0;
  padding: 0.85rem 1.15rem;
  background: var(--bg-base);
  border: 1px dashed var(--border-subtle);
  border-radius: 8px;
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 0.5rem 1rem;
  font-size: 0.84rem;
  color: var(--text-secondary);
}

.echo-bridge-links {
  display: flex;
  flex-wrap: wrap;
  gap: 0.45rem;
}

.echo-bridge-links a {
  font-family: var(--font-mono);
  font-size: 0.76rem;
  color: var(--accent-primary);
  text-decoration: none;
  background: var(--bg-surface);
  border: 1px solid var(--border-subtle);
  padding: 0.16rem 0.55rem;
  border-radius: 999px;
}

.echo-bridge-links a:hover {
  background: var(--bg-muted);
  border-color: var(--accent-primary);
}

/* Citations & math */
.cite {
  font-variant-numeric: tabular-nums;
  color: var(--text-secondary);
  font-weight: 400;
}

.cite-link {
  color: var(--accent-primary);
  text-decoration: none;
  font-weight: 500;
}

.cite-link:hover {
  color: var(--accent-secondary);
  text-decoration: underline;
}

.math { white-space: nowrap; }

/* Illustrations (embedded SVGs) */
.article-figure {
  margin: 1.7rem 0 1.9rem;
  width: 100%;
}

.figure-plate {
  width: 100%;
  background: var(--bg-surface);
  border: 1px solid var(--border-subtle);
  border-radius: 8px;
  padding: 0.9rem;
}

.figure-plate img {
  display: block;
  width: 100%;
  max-width: 100%;
  height: auto;
  margin: 0 auto;
}

.article-figure figcaption {
  margin-top: 0.65rem;
  font-size: 0.88rem;
  line-height: 1.5;
  color: var(--text-secondary);
}

.article-figure figcaption strong {
  color: var(--text-strong);
  font-weight: 700;
}

.move-badge {
  display: inline-block;
  font-family: var(--font-mono);
  font-size: 0.72rem;
  font-weight: 600;
  color: #6B4F08;
  background: #FBF4DF;
  border: 1px solid #E5D4A4;
  padding: 0.12rem 0.5rem;
  border-radius: 999px;
  margin-left: 0.4rem;
  vertical-align: middle;
}

/* Table placeholders */
.table-placeholder {
  margin: 1.65rem 0 1.85rem;
  padding: 1.15rem 1.35rem;
  background: #F3F8F8;
  border: 1.5px dashed var(--accent-primary);
  border-radius: 8px;
}

.ph-top {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 0.5rem;
  margin-bottom: 0.45rem;
}

.ph-kicker {
  font-family: var(--font-mono);
  font-size: 0.74rem;
  font-weight: 700;
  letter-spacing: 0.07em;
  text-transform: uppercase;
  color: var(--accent-primary);
}

.ph-status {
  font-family: var(--font-mono);
  font-size: 0.72rem;
  font-weight: 600;
  color: var(--text-secondary);
  background: var(--bg-surface);
  border: 1px solid var(--border-subtle);
  padding: 0.14rem 0.55rem;
  border-radius: 999px;
}

.ph-status-edited {
  color: #6B4F08;
  background: #FBF4DF;
  border-color: #E5D4A4;
}

.ph-title {
  font-size: 0.98rem;
  font-weight: 700;
  color: var(--bg-inverse);
  margin-bottom: 0.25rem;
}

.ph-meta {
  font-family: var(--font-mono);
  font-size: 0.78rem;
  color: var(--text-secondary);
  margin-bottom: 0.35rem;
}

.ph-cols {
  font-size: 0.84rem;
  color: var(--text-primary);
  line-height: 1.45;
}

.ph-cols strong {
  color: var(--text-secondary);
  font-weight: 600;
}

/* Compact reference list for citations on this page */
.refs-box {
  margin-top: 2rem;
  background: var(--bg-surface);
  border: 1px solid var(--border-subtle);
  border-radius: 10px;
  padding: 1.25rem 1.65rem;
}

.refs-box h2 {
  margin: 0 0 0.85rem;
  font-size: 0.85rem;
  font-family: var(--font-mono);
  letter-spacing: 0.06em;
  text-transform: uppercase;
  color: var(--text-secondary);
}

.reference-list {
  margin: 0;
  padding-left: 2.2rem;
}

.reference-list li {
  margin-bottom: 0.42rem;
  padding-left: 0.2rem;
  font-size: 0.84rem;
  line-height: 1.48;
  color: var(--text-secondary);
  overflow-wrap: break-word;
}

.reference-list li::marker {
  font-family: var(--font-mono);
  font-size: 0.78rem;
  color: var(--accent-primary);
  font-weight: 600;
}

.reference-list li:target {
  background: var(--bg-muted);
  color: var(--text-primary);
  border-radius: 3px;
}

.doi-link {
  font-family: var(--font-mono);
  font-size: 0.76rem;
  color: var(--accent-primary);
  text-decoration: none;
  word-break: break-all;
}

.doi-link:hover { text-decoration: underline; }

/* Print layout (clean A4 PDF) */
@page {
  size: A4 portrait;
  margin: 13mm 14mm 14mm 14mm;
}

@media print {
  * {
    -webkit-print-color-adjust: exact !important;
    print-color-adjust: exact !important;
  }

  html, body {
    background: #FFFFFF !important;
    color: #243E47 !important;
    font-size: 9.6pt;
    line-height: 1.5;
  }

  .review-nav, .echo-bridge-links { display: none !important; }

  .page {
    max-width: none !important;
    width: 100% !important;
    margin: 0 !important;
    padding: 0 !important;
  }

  .page-banner {
    background: #123B3F !important;
    padding: 11pt 14pt;
    margin-bottom: 12pt;
    border-radius: 5pt;
  }

  .page-banner h1 { font-size: 14.5pt; margin-bottom: 4pt; }
  .banner-sub { font-size: 8.2pt; margin-bottom: 6pt; }
  .banner-pill { font-size: 7.2pt; padding: 1.5pt 5pt; }

  .length-strip {
    padding: 6pt 9pt;
    margin-bottom: 10pt;
    border-radius: 4pt;
    break-inside: avoid;
    page-break-inside: avoid;
  }
  .length-title, .length-badge { font-size: 7pt; }
  .length-grid { display: table; width: 100%; table-layout: fixed; margin-bottom: 4pt; }
  .length-metric { display: table-cell; vertical-align: top; padding-right: 6pt; }
  .length-label { font-size: 6.8pt; }
  .length-value { font-size: 8pt; }
  .length-delta { font-size: 7.2pt; }
  .meter-wrap { height: 6pt; }
  .meter-ticks { font-size: 6.5pt; margin-top: 2pt; }

  .sheet {
    border: none;
    border-radius: 0;
    padding: 0;
    background: #FFFFFF !important;
  }

  .section-head {
    margin: 0 0 8pt;
    padding-bottom: 3pt;
    break-after: avoid;
    page-break-after: avoid;
  }

  .section-head h2 { font-size: 12pt; }
  .sheet h3 {
    font-size: 10.2pt;
    margin: 10pt 0 4pt;
    break-after: avoid;
    page-break-after: avoid;
  }

  .sheet p {
    margin: 0 0 6.5pt;
    orphans: 3;
    widows: 3;
  }

  .sheet .v2-change {
    font-weight: 700;
    color: #000000 !important;
  }

  .article-figure {
    margin: 9pt 0 11pt;
    break-inside: avoid;
    page-break-inside: avoid;
  }

  .figure-plate {
    padding: 5pt;
    border: 0.6pt solid #D3DFDF;
  }

  .figure-plate img {
    max-height: 115mm;
    object-fit: contain;
  }

  .article-figure figcaption { font-size: 8.1pt; line-height: 1.38; margin-top: 4pt; }

  .table-placeholder {
    margin: 9pt 0 11pt;
    padding: 7pt 10pt;
    break-inside: avoid;
    page-break-inside: avoid;
  }

  .echo-bridge {
    margin: 12pt 0;
    padding: 5pt 8pt;
    font-size: 8pt;
  }

  .refs-box {
    margin-top: 14pt;
    padding: 8pt 10pt;
    border: 0.6pt solid #D3DFDF;
    border-radius: 4pt;
  }

  .refs-box h2 { font-size: 7.8pt; margin-bottom: 5pt; }
  .reference-list { padding-left: 22pt; }
  .reference-list li {
    font-size: 7.7pt;
    line-height: 1.36;
    margin-bottom: 2.2pt;
    break-inside: avoid;
    page-break-inside: avoid;
  }

  a, .cite-link { color: #17323A !important; text-decoration: none !important; }
}
"""

TINT_SCRIPT = """
<script>
  (function () {
    const btn = document.getElementById('tint-toggle');
    if (!btn) return;
    const KEY = 'pepreview_v2_tint';
    function apply(on) {
      document.body.classList.toggle('tint-on', on);
      btn.setAttribute('aria-pressed', on ? 'true' : 'false');
      btn.textContent = on ? 'Tint changes: ON' : 'Tint changes';
    }
    apply(localStorage.getItem(KEY) === '1');
    btn.addEventListener('click', function () {
      const next = !document.body.classList.contains('tint-on');
      localStorage.setItem(KEY, next ? '1' : '0');
      apply(next);
    });
  })();
</script>
"""


NAV_ITEMS = [
    ("01_intro_conclusions.html", "Intro & Conclusions"),
    ("02_section1_architectures.html", "Sec 1 · Architectures"),
    ("03_section2_workflows.html", "Sec 2 · Workflows"),
    ("04_section3_evidence.html", "Sec 3 · Evidence"),
    ("05_section4_translation.html", "Sec 4 · Translation"),
]


def render_nav(active_filename: str) -> str:
    links = []
    for fname, label in NAV_ITEMS:
        cls = ' class="active"' if fname == active_filename else ""
        links.append(f'<a href="{fname}"{cls}>{html.escape(label)}</a>')
    return (
        '<nav class="review-nav" aria-label="Review sections">'
        '<div class="review-nav-inner">'
        f'<div class="nav-links">{"".join(links)}</div>'
        '<div class="nav-controls">'
        '<span class="legend-pill"><strong>Bold</strong> = changed vs. V1</span>'
        '<button type="button" class="tint-toggle" id="tint-toggle" aria-pressed="false">Tint changes</button>'
        "</div>"
        "</div>"
        "</nav>"
    )


def render_refs_box(
    page_refs: set[int],
    cites: build_site.CitationManager,
    bib: dict[str, dict[str, str]],
) -> str:
    if not page_refs:
        return ""
    items = []
    for num in sorted(page_refs):
        key = cites.ordered_keys[num - 1]
        items.append(
            f'<li id="ref-{num}" value="{num}">{build_site.format_vancouver_entry(bib[key])}</li>'
        )
    return (
        '<section class="refs-box" aria-label="References cited on this page">'
        f"<h2>References cited on this page ({len(items)} · full-manuscript numbering)</h2>"
        f'<ol class="reference-list">{"".join(items)}</ol>'
        "</section>"
    )


def render_section_blocks(
    sec_v2: SectionDoc,
    sec_v1: SectionDoc | None,
    cites: build_site.CitationManager,
    bib: dict[str, dict[str, str]],
    page_refs: set[int],
    tables_unchanged: bool,
    *,
    section_note: str = "",
    figure_notes: dict[int, str] | None = None,
) -> tuple[str, dict[str, int]]:
    """Render one manuscript section to HTML with V1->V2 bolding, SVGs, and table placeholders."""
    v1_paras = [b.text for b in sec_v1.blocks if b.kind == "paragraph"] if sec_v1 else []
    figure_notes = figure_notes or {}

    parts: list[str] = []
    note_html = f'<span class="section-note">{html.escape(section_note)}</span>' if section_note else ""
    parts.append(f'<section class="section-block" id="{sec_v2.slug}">')
    parts.append(
        f'<div class="section-head"><h2>{html.escape(sec_v2.title)}</h2>{note_html}</div>'
    )

    stats = {"paras": 0, "changed": 0, "new": 0, "words": 0, "figures": 0, "tables": 0}

    for blk in sec_v2.blocks:
        if blk.kind == "heading":
            tag = "h3" if blk.level == 3 else "h4"
            slug = f"{sec_v2.slug}-{build_site.slugify(blk.text)}"
            parts.append(f'<{tag} id="{slug}">{html.escape(blk.text)}</{tag}>')
        elif blk.kind == "paragraph":
            stats["paras"] += 1
            stats["words"] += count_words(blk.text)
            matched_v1 = match_v1_paragraph(blk.text, v1_paras)
            segs, status = diff_segments(matched_v1, blk.text)
            if status == "edited":
                stats["changed"] += 1
            elif status == "new":
                stats["new"] += 1
            p_html = render_diff_html(segs, cites, bib, page_refs)
            parts.append(f"<p>{p_html}</p>")
        elif blk.kind == "figure":
            stats["figures"] += 1
            uri = svg_data_uri(blk.src)
            cap_html = render_inline_with_tracking(blk.caption, cites, bib, page_refs)
            move_note = figure_notes.get(blk.fig_num, "")
            move_badge = (
                f' <span class="move-badge">{html.escape(move_note)}</span>'
                if move_note
                else ""
            )
            parts.append(
                f'<figure class="article-figure" id="fig-{blk.fig_num}">'
                f'<div class="figure-plate">'
                f'<img src="{uri}" alt="{html.escape(blk.alt)}">'
                f"</div>"
                f"<figcaption>{cap_html}{move_badge}</figcaption>"
                f"</figure>"
            )
        elif blk.kind == "table":
            stats["tables"] += 1
            parts.append(render_table_placeholder(blk, unchanged_from_v1=tables_unchanged))

    parts.append("</section>")
    return "\n".join(parts), stats


def format_delta_html(delta: int) -> str:
    if delta == 0:
        return '<span class="length-delta">(0 vs. V1)</span>'
    sign = "+" if delta > 0 else "\u2212"
    cls = "delta-up" if delta > 0 else "delta-down"
    return f'<span class="length-delta {cls}">({sign}{abs(delta):,} vs. V1)</span>'


def render_length_strip(
    *,
    sheet_label: str,
    sheet_v2_words: int,
    sheet_v1_words: int,
    total_v2_words: int,
    total_v1_words: int,
    total_figs: int,
    total_tables: int,
    extra_breakdown: str = "",
) -> str:
    headroom = PLOS_MAX_WORDS - total_v2_words
    if total_v2_words > PLOS_MAX_WORDS:
        status_cls = "status-over"
        badge = f"{abs(headroom):,} words over 6,000 target"
    elif total_v2_words > PLOS_MAX_WORDS - 300:
        status_cls = "status-warn"
        badge = f"{headroom:,} words below 6,000 target"
    else:
        status_cls = ""
        badge = f"Within PLOS target · {headroom:,} words headroom"

    v2_pct = min(100.0, (total_v2_words / PLOS_MAX_WORDS) * 100.0)
    v1_pct = min(100.0, (total_v1_words / PLOS_MAX_WORDS) * 100.0)
    share_pct = (sheet_v2_words / max(1, total_v2_words)) * 100.0
    sheet_sub = f"{extra_breakdown} · " if extra_breakdown else ""

    return (
        f'<aside class="length-strip {status_cls}" aria-label="Manuscript length counter">'
        f'<div class="length-top">'
        f'<span class="length-title">PLOS Comp Biol Review Length Counter (3,000–6,000 main-text words)</span>'
        f'<span class="length-badge">{html.escape(badge)}</span>'
        f"</div>"
        f'<div class="length-grid">'
        f'<div class="length-metric">'
        f'<span class="length-label">{html.escape(sheet_label)}</span>'
        f'<span class="length-value">{sheet_v2_words:,} words {format_delta_html(sheet_v2_words - sheet_v1_words)}</span>'
        f'<span class="length-label">{html.escape(sheet_sub)}{share_pct:.1f}% of main text</span>'
        f"</div>"
        f'<div class="length-metric">'
        f'<span class="length-label">Full V2 main text (excl. Abstract, captions, tables)</span>'
        f'<span class="length-value">{total_v2_words:,} / {PLOS_MAX_WORDS:,} {format_delta_html(total_v2_words - total_v1_words)}</span>'
        f'<span class="length-label">V1 baseline: {total_v1_words:,} words ({v2_pct:.1f}% of 6,000)</span>'
        f"</div>"
        f'<div class="length-metric">'
        f'<span class="length-label">Display items (PLOS guidance: 2–3; no hard cap)</span>'
        f'<span class="length-value">{total_figs} figures · {total_tables} tables</span>'
        f'<span class="length-label">Unchanged in count from V1</span>'
        f"</div>"
        f"</div>"
        f'<div class="meter-wrap" title="V1: {total_v1_words:,} words | V2: {total_v2_words:,} words | PLOS target: 3,000–6,000 words">'
        f'<div class="meter-target-zone"></div>'
        f'<div class="meter-fill" style="width: {v2_pct:.1f}%;"></div>'
        f'<div class="meter-v1-tick" style="left: {v1_pct:.1f}%;" title="V1 baseline: {total_v1_words:,} words"></div>'
        f"</div>"
        f'<div class="meter-ticks">'
        f"<span>0</span>"
        f"<span>3,000 (PLOS target start)</span>"
        f"<span>V1: {total_v1_words:,} · V2: {total_v2_words:,}</span>"
        f"<span>6,000 (PLOS target upper)</span>"
        f"</div>"
        f"</aside>"
    )


def wrap_page(
    *,
    page_title: str,
    active_filename: str,
    kicker: str,
    banner_heading_html: str,
    banner_sub_html: str,
    pills: list[tuple[str, bool]],
    length_strip_html: str,
    sheet_inner_html: str,
    refs_html: str,
) -> str:
    pill_html = "".join(
        f'<span class="banner-pill{" pill-accent" if accent else ""}">{html.escape(text)}</span>'
        for text, accent in pills
    )
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{html.escape(page_title)}</title>
  <style>{PAGE_CSS}</style>
</head>
<body>
  {render_nav(active_filename)}
  <main class="page">
    <header class="page-banner">
      <div class="banner-kicker">{html.escape(kicker)}</div>
      {banner_heading_html}
      <p class="banner-sub">{banner_sub_html}</p>
      <div class="banner-pills">{pill_html}</div>
    </header>
    {length_strip_html}
    <article class="sheet">
      {sheet_inner_html}
    </article>
    {refs_html}
  </main>
  {TINT_SCRIPT}
</body>
</html>
"""


# ---------------------------------------------------------------------------
# Main generator
# ---------------------------------------------------------------------------


def main() -> int:
    bib = build_site.parse_bibtex(BIB_PATH)
    v1_title, _v1_sub, v1_sections = parse_manuscript_sections(V1_PATH)
    v2_title, _v2_sub, v2_sections = parse_manuscript_sections(V2_PATH)

    cites = build_full_citation_manager(v2_sections, bib)
    v1_by_title = {s.title: s for s in v1_sections}
    v2_by_title = {s.title: s for s in v2_sections}

    # Compute main-text word counts (excluding Abstract, References, captions, tables)
    def section_word_map(secs: list[SectionDoc]) -> dict[str, int]:
        return {
            s.title: sum(count_words(b.text) for b in s.blocks if b.kind == "paragraph")
            for s in secs
            if s.title.lower() not in ("references", "abstract")
        }

    v1_words_by_sec = section_word_map(v1_sections)
    v2_words_by_sec = section_word_map(v2_sections)
    total_v1_words = sum(v1_words_by_sec.values())
    total_v2_words = sum(v2_words_by_sec.values())
    total_figs = sum(1 for s in v2_sections for b in s.blocks if b.kind == "figure")
    total_tables = sum(1 for s in v2_sections for b in s.blocks if b.kind == "table")

    # Check if markdown tables are identical between V1 and V2
    v1_tbl_lines = [
        ln for ln in V1_PATH.read_text(encoding="utf-8").splitlines() if ln.strip().startswith("|")
    ]
    v2_tbl_lines = [
        ln for ln in V2_PATH.read_text(encoding="utf-8").splitlines() if ln.strip().startswith("|")
    ]
    tables_unchanged = v1_tbl_lines == v2_tbl_lines

    OUT_DIR.mkdir(parents=True, exist_ok=True)

    # ------------------------------------------------------------------
    # Page 1: Title + Introduction + Conclusions
    # ------------------------------------------------------------------
    p1_refs: set[int] = set()
    title_segs, _ = diff_segments(v1_title, v2_title, rewrite_threshold=0.85)
    title_diff_html = render_diff_html(title_segs, cites, bib, p1_refs)

    intro_html, intro_stats = render_section_blocks(
        v2_by_title["Introduction"],
        v1_by_title.get("Introduction"),
        cites,
        bib,
        p1_refs,
        tables_unchanged,
        section_note="Reordered from V1 (V1 P3 → P1, P1 → P2, P2 → P3, P4 rewritten)",
    )
    concl_html, concl_stats = render_section_blocks(
        v2_by_title["Conclusions"],
        v1_by_title.get("Conclusions"),
        cites,
        bib,
        p1_refs,
        tables_unchanged,
        section_note="Rewritten in V2 (3 paragraphs vs. 2 in V1)",
    )

    bridge_html = (
        '<div class="echo-bridge">'
        "<span>Body Sections 1–4 omitted here so Introduction and Conclusions can be reviewed together for framing and echo.</span>"
        '<span class="echo-bridge-links">'
        '<a href="02_section1_architectures.html">Sec 1</a>'
        '<a href="03_section2_workflows.html">Sec 2</a>'
        '<a href="04_section3_evidence.html">Sec 3</a>'
        '<a href="05_section4_translation.html">Sec 4</a>'
        "</span>"
        "</div>"
    )

    p1_v2_words = intro_stats["words"] + concl_stats["words"]
    p1_v1_words = v1_words_by_sec.get("Introduction", 0) + v1_words_by_sec.get("Conclusions", 0)
    p1_changed_paras = (
        intro_stats["changed"] + intro_stats["new"] + concl_stats["changed"] + concl_stats["new"]
    )
    p1_total_paras = intro_stats["paras"] + concl_stats["paras"]

    p1_length_strip = render_length_strip(
        sheet_label="This sheet (Intro + Conclusions)",
        sheet_v2_words=p1_v2_words,
        sheet_v1_words=p1_v1_words,
        total_v2_words=total_v2_words,
        total_v1_words=total_v1_words,
        total_figs=total_figs,
        total_tables=total_tables,
        extra_breakdown=f"Intro {intro_stats['words']:,} + Conclusions {concl_stats['words']:,}",
    )

    p1_html = wrap_page(
        page_title="V1 → V2 Review (1/5) — Title, Introduction & Conclusions",
        active_filename="01_intro_conclusions.html",
        kicker="V1 → V2 Manuscript Review · Sheet 1 of 5 · Title, Introduction & Conclusions",
        banner_heading_html=f"<h1>{title_diff_html}</h1>",
        banner_sub_html=(
            f"<em>V1 title:</em> {html.escape(v1_title)}. "
            "Abstract omitted in V2 draft (to be finalized after prose sign-off). "
            "Wording added or revised compared to V1 appears in <strong>bold</strong>."
        ),
        pills=[
            (f"{p1_v2_words:,} words", False),
            (f"{p1_changed_paras} of {p1_total_paras} paragraphs changed/new vs. V1", True),
            ("Intro + Conclusions paired", False),
        ],
        length_strip_html=p1_length_strip,
        sheet_inner_html=f"{intro_html}\n{bridge_html}\n{concl_html}",
        refs_html=render_refs_box(p1_refs, cites, bib),
    )
    (OUT_DIR / "01_intro_conclusions.html").write_text(p1_html, encoding="utf-8")

    # ------------------------------------------------------------------
    # Pages 2–5: Sections 1 to 4
    # ------------------------------------------------------------------
    section_pages = [
        (
            2,
            "02_section1_architectures.html",
            "1. Protein Folding and Co-folding Architectures",
            "1. Co-folding Architectures and Mechanistic Trade-offs",
            "Single-chain to co-folding restructure + updated Fig 1",
            {1: "Updated for single-sequence folding + joined evolutionary input rail"},
        ),
        (
            3,
            "03_section2_workflows.html",
            "2. Workflows for De Novo Binder Design",
            "2. Design Workflows: Turning Predictors into Binder Generators",
            "Clarified target-state progression, 14-atom diffusion, co-folding, and PLM priors + updated Fig 2 caption",
            {2: "Moved up from end of Sec 2 in V1"},
        ),
        (
            4,
            "04_section3_evidence.html",
            "3. Candidate Selection and Experimental Evidence",
            "3. Candidate Selection and Experimental Evidence",
            "Restructured V2 prose preserving all citations",
            {},
        ),
        (
            5,
            "05_section4_translation.html",
            "4. From In Vitro Binding Hits to Drug Leads",
            "4. From In Vitro Binding Hits to Drug Leads",
            "Targeted V2 edits + merged multi-objective/natural-peptides paragraph",
            {},
        ),
    ]

    for page_num, fname, sec_title, v1_sec_title, sec_note, fig_notes in section_pages:
        p_refs: set[int] = set()
        sec_html, stats = render_section_blocks(
            v2_by_title[sec_title],
            v1_by_title.get(v1_sec_title),
            cites,
            bib,
            p_refs,
            tables_unchanged,
            section_note=sec_note,
            figure_notes=fig_notes,
        )
        changed_total = stats["changed"] + stats["new"]
        pills: list[tuple[str, bool]] = [
            (f"{stats['words']:,} words", False),
            (f"{changed_total} of {stats['paras']} paragraphs changed/new vs. V1", True),
        ]
        if stats["figures"]:
            pills.append((f"{stats['figures']} embedded illustration", False))
        if stats["tables"]:
            pills.append((f"{stats['tables']} table placeholder", False))

        sec_length_strip = render_length_strip(
            sheet_label=f"This sheet (Section {page_num - 1})",
            sheet_v2_words=stats["words"],
            sheet_v1_words=v1_words_by_sec.get(v1_sec_title, 0),
            total_v2_words=total_v2_words,
            total_v1_words=total_v1_words,
            total_figs=total_figs,
            total_tables=total_tables,
        )

        page_html = wrap_page(
            page_title=f"V1 → V2 Review ({page_num}/5) — {sec_title}",
            active_filename=fname,
            kicker=f"V1 → V2 Manuscript Review · Sheet {page_num} of 5 · Compared Against V1",
            banner_heading_html=f'<h1 class="section-title">{html.escape(sec_title)}</h1>',
            banner_sub_html=(
                f"Full section text from <em>{html.escape(v2_title)}</em>. "
                "Wording added or revised compared to V1 appears in <strong>bold</strong>."
            ),
            pills=pills,
            length_strip_html=sec_length_strip,
            sheet_inner_html=sec_html,
            refs_html=render_refs_box(p_refs, cites, bib),
        )
        (OUT_DIR / fname).write_text(page_html, encoding="utf-8")

    print(
        f"Generated 5 HTML review pages in {OUT_DIR} "
        f"(main text: {total_v2_words:,} words, {total_v2_words - total_v1_words:+d} vs. V1; "
        f"{PLOS_MAX_WORDS - total_v2_words:,} below PLOS 6,000 target):"
    )
    for fname, _label in NAV_ITEMS:
        size_kb = (OUT_DIR / fname).stat().st_size / 1024
        print(f"  - {fname} ({size_kb:.1f} KB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
