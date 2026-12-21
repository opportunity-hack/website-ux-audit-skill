#!/usr/bin/env python3
"""Static UX audit scanner for public website repos.

Dependency-light by design: Python 3.9+ standard library only.

This is a heuristic grep-with-judgment tool, not a browser and not an
accessibility certification. It reads source text, so it cannot see rendered
layout, runtime state, data, or what a design system injects at build time.
Every finding therefore carries an honest confidence:

- confirmed: a fact measured from the repo itself (for example file size,
  or a contrast ratio computed from two literal hex values).
- likely:    the pattern is specific enough that it is usually real.
- possible:  a lead worth a human look. Grep alone cannot prove it.

Findings map to stable principle IDs documented in the principles docs that
ship with this skill (UX-FORM-01, UX-A11Y-01, and so on). Things a static
scan cannot know are listed as manual checks in every report instead of
being guessed at.

Usage:
    python3 scripts/ux_audit.py <repo-path> [--format md|json|both]
                                [--output DIR] [--fail-on high|medium|low]

Exit codes: 0 the scan ran, 1 --fail-on threshold met, 2 tool error.
Findings alone never fail the run; only --fail-on does.
"""

import argparse
import fnmatch
import json
import os
import re
import sys
from collections import Counter, defaultdict
from dataclasses import asdict, dataclass
from pathlib import Path

VERSION = "0.1.0"

PRINCIPLES = {
    "UX-FORM-01": "Drafts survive",
    "UX-FORM-02": "Inline errors that explain the fix",
    "UX-FORM-03": "Autocomplete and correct input types",
    "UX-FORM-04": "No login wall before value",
    "UX-ACT-01": "One primary action (Hick's law)",
    "UX-ACT-02": "Touch targets (Fitts's law)",
    "UX-A11Y-01": "Visible keyboard focus",
    "UX-A11Y-02": "Contrast in every state",
    "UX-A11Y-03": "Labels for icons and inputs",
    "UX-A11Y-04": "Reduced motion",
    "UX-FEED-01": "Loading and route-change feedback",
    "UX-FEED-02": "Errors and empty states tell the truth",
    "UX-FEED-03": "Success and failure are confirmed (toasts)",
    "UX-FEED-04": "Undo beats confirmation dialogs",
    "UX-NAV-01": "Wayfinding",
    "UX-SEARCH-01": "Forgiving search, filters, URL state",
    "UX-MOB-01": "Mobile tables and responsive layout",
    "UX-PERF-01": "Images and layout shift",
    "UX-TYPE-01": "Typography",
    "UX-CONTENT-01": "Say what it is, for whom, and what it costs",
    "UX-CONTENT-02": "Trust pages findable, proof honest, claims dated",
    "UX-META-01": "Titles, alt text, and share previews per key page",
    "UX-FLOW-01": "Critical path end to end, loop closed",
    "UX-STATE-01": "Visible state equals system state",
    "UX-STATE-02": "Effects sync external systems, nothing else",
    "UX-MEASURE-01": "Measure honestly, or do not claim it",
}

# Short fix pointers per principle. The long version lives in the docs.
FIXES = {
    "UX-FORM-01": "Keep drafts for weeks, not hours; show a visible restored notice with Start over; save the current step too.",
    "UX-FORM-02": "Return every problem in the step at once, mark each field, say how to fix it in human words, and scroll to the first one.",
    "UX-FORM-03": "Add autoComplete tokens (name, email, tel, street-address, postal-code) and semantic types (email, tel, url).",
    "UX-FORM-04": "Show the form, cost, and steps before asking for an account; offer the account after value.",
    "UX-ACT-01": "One visually primary action per screen; demote the rest; keep it reachable on long pages.",
    "UX-ACT-02": "At least 44px tall (WCAG 2.5.8 floor is 24px, 44px is the usable target), with space between neighbours.",
    "UX-A11Y-01": "One global :focus-visible ring; never remove an outline without a replacement ring on the same element.",
    "UX-A11Y-02": "4.5:1 for normal text, 3:1 for large text and UI boundaries. Darken the token or stop using it for content.",
    "UX-A11Y-03": "aria-label on icon-only controls (tooltips do nothing on touch); a real label for every input.",
    "UX-A11Y-04": "Honor prefers-reduced-motion: stop loops, confetti, and large movement; keep opacity if needed.",
    "UX-FEED-01": "Respond within about 400ms: route progress bar, skeletons shaped like the content, button loading state.",
    "UX-FEED-02": "Distinguish loading, empty, and failed. An outage must never render as 'nothing here'. Offer retry.",
    "UX-FEED-03": "One toast system, mounted once at the app root, for both success and failure.",
    "UX-FEED-04": "Prefer undo for reversible actions; reserve confirmation for the truly destructive, and name what happens.",
    "UX-NAV-01": "Mark the current page (aria-current plus a visible state), keep nav grouped and short.",
    "UX-SEARCH-01": "Tokenize the query (every word must match somewhere), show count and active filters, put state in the URL.",
    "UX-MOB-01": "Give tables a mobile shape: card rows, priority columns, or at minimum a labelled scroll region.",
    "UX-PERF-01": "Modern formats (AVIF/WebP), sized for their slot, width and height or aspect-ratio to stop layout shift.",
    "UX-TYPE-01": "Body text at least 16px, inputs at least 16px (stops iOS focus zoom), line length near 65ch.",
    "UX-CONTENT-01": "Plain hero (what, who, next step), deciding facts on cards, answers where the doubt occurs.",
    "UX-CONTENT-02": "Link contact and policy pages from footer and commitment point; date and attribute proof or remove it.",
    "UX-META-01": "Per-page title, description, and share metadata with absolute URLs; a default share image only as fallback. Test the actual preview.",
    "UX-FLOW-01": "Confirmation from the submitted record, server-side closed check, totals and timelines from one source.",
    "UX-STATE-01": "One source of truth, render from the confirmed record, reconcile visibly after failure.",
    "UX-STATE-02": "Derive in render, handle interactions in handlers, fetch through the framework or a query cache, reset with key; keep effects for external sync with cleanup. Turn on the official react-hooks lint preset first.",
    "UX-MEASURE-01": "Gate trackers on consent, mask inputs, field data at the 75th percentile, pair every rate with value and a guardrail.",
}

MANUAL_CHECKS = [
    ("UX-FORM-04", "Open each key form logged out. Can a visitor see fields, step count, and cost before a login redirect?"),
    ("UX-ACT-01", "For each key page, name the one primary action above the fold. If there are zero, or six equal ones, that is the finding."),
    ("UX-ACT-01", "Long forms and long listing pages: is the main action sticky or repeated, or only at one end?"),
    ("UX-FORM-01", "Start the longest form, close the tab, come back tomorrow. Is the draft there, on the right step, with uploads?"),
    ("UX-FORM-02", "Submit a step with four problems. Do you learn about all four at once, in human words, next to the fields? Press Enter in step 1."),
    ("UX-FEED-02", "Block the API in devtools and reload key pages. Does an outage look different from an empty result?"),
    ("UX-FEED-01", "Throttle the network and tap a link. Is there feedback within about 400ms, and can a form be double submitted?"),
    ("UX-FEED-04", "Delete or clear something. Is there undo, or only a confirm dialog, or nothing?"),
    ("UX-SEARCH-01", "Search two words from different fields, then a typo. Filter, open a result, press Back. Is state in the URL and restored?"),
    ("UX-A11Y-01", "Tab through the top three pages. Is focus always visible, in a sane order, with no click-only rows?"),
    ("UX-A11Y-02", "Check disabled, placeholder, hover, and selected states, not just resting text."),
    ("UX-MOB-01", "Use the busiest table on a 360px phone, one handed, the way staff would on site."),
    ("UX-NAV-01", "Land deep from a search engine. Can you tell where you are and get one level up?"),
    ("UX-PERF-01", "Measure LCP and CLS on a mid phone. Static scanning cannot; treat any unmeasured claim as unknown."),
    ("UX-FORM-03", "Returning user: does the form prefill what the account already stores, or retype it every time?"),
    ("UX-CONTENT-01", "Five-second test on home and each key landing page: what is this, who is it for, what is the next step, what does it cost? Reach each audience in one obvious step."),
    ("UX-CONTENT-01", "Compare two listing cards without opening either: are cost, date, location, and eligibility on the card? Are answers to blocking questions near the form or price, not only in a distant FAQ? Check a second locale or timezone against what is actually charged."),
    ("UX-CONTENT-02", "From checkout or the main form, find contact, privacy, and refund or cancellation terms in one step. Date-check the homepage: stale dates, unsourced numbers, proof with no date or source, pre-ticked consent? Presence and clarity only, never legal advice."),
    ("UX-META-01", "Paste key URLs into the channels people actually use, or a preview debugger. Is the image the right one, uncropped at the edges, with this page title and description? Open several pages and read the tabs."),
    ("UX-FLOW-01", "Do the whole primary task on a real phone or 360px viewport on a slow network, including upload, payment, and confirmation. Are total, terms, and response or decision time stated before commitment? Then try the closed, full, and already-submitted paths: a closed thing must accept nothing. Code alone cannot pass this check; say so if you could not run it."),
    ("UX-STATE-01", "Select every optional thing, then read the cart or record, not the styling. Kill the network mid-submit, press Back, reload, rotate and resize mid-form. Does visible state still equal system state, with failed optimistic updates rolled back visibly?"),
    ("UX-STATE-02", "React only, and only where users can feel it: read effects on key pages for derived state set in an effect (stale flash, a sort or filter silently discarded), interaction logic in an effect (toast or POST on remount), per-item fetching in list tiles, waterfalls, races when an in-page key changes, and a spinner on Back because nothing is cached. Check package.json first (React version, router, query library, compiler, lint preset); no Server Component advice for a Pages Router site. The scanner does not flag these: measured on a 519-effect codebase, 'effect only setStates' was 76% false positives as a bug claim and literal unprotected fetch missed most fetching behind helpers. Confirm with the network tab where possible, and check the file is reachable before reporting it."),
    ("UX-MEASURE-01", "Load signed out with consent declined and watch network requests: do trackers or replay fire anyway, and are form inputs masked? Ask what decision each metric changed. Field data at the 75th percentile judges performance; lab runs diagnose. No unsourced statistics in the report."),
]

SEVERITY_RANK = {"low": 1, "medium": 2, "high": 3}
CONFIDENCE_RANK = {"possible": 1, "likely": 2, "confirmed": 3}

SOURCE_EXTS = {".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs", ".vue", ".svelte",
               ".html", ".htm", ".css", ".scss", ".sass", ".less", ".astro"}
STYLE_EXTS = {".css", ".scss", ".sass", ".less"}
IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".avif", ".bmp", ".tiff"}
IGNORE_DIRS = {
    "node_modules", ".git", ".next", ".nuxt", ".svelte-kit", ".output",
    "dist", "build", "out", "coverage", ".cache", ".turbo", ".vercel",
    "__pycache__", ".venv", "venv", "vendor", "__tests__", "__mocks__",
    "fixtures", "__fixtures__", "e2e", "cypress", ".storybook",
}
IGNORE_FILE_RE = re.compile(r"(\.test\.|\.spec\.|\.stories\.|\.min\.|-lock\.|\.map$)")
MAX_SOURCE_BYTES = 1_500_000
DEFAULT_LARGE_IMAGE_KB = 300


@dataclass
class Finding:
    principle: str
    title: str
    severity: str
    confidence: str
    file: str
    line: int
    evidence: str
    why: str
    fix: str


def snippet(text, limit=160):
    text = " ".join(str(text).split())
    return text if len(text) <= limit else text[: limit - 3] + "..."


class SourceFile:
    def __init__(self, rel, text):
        self.rel = rel            # posix relative path
        self.text = text
        self.lines = text.splitlines()
        self.ext = Path(rel).suffix.lower()
        # line start offsets, for index -> line number
        self._starts = [0]
        for m in re.finditer("\n", text):
            self._starts.append(m.end())

    def line_of(self, index):
        lo, hi = 0, len(self._starts) - 1
        while lo < hi:
            mid = (lo + hi + 1) // 2
            if self._starts[mid] <= index:
                lo = mid
            else:
                hi = mid - 1
        return lo + 1

    def evidence_at(self, index):
        n = self.line_of(index)
        return snippet(self.lines[n - 1]) if 1 <= n <= len(self.lines) else ""


# --------------------------------------------------------------------------
# Repo loading, config, stack detection
# --------------------------------------------------------------------------

def load_config(root):
    config = {"ignore": [], "disable": [], "large_image_kb": DEFAULT_LARGE_IMAGE_KB}
    cfg_path = root / ".ux-audit.json"
    if cfg_path.is_file():
        try:
            data = json.loads(cfg_path.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                config.update({k: v for k, v in data.items() if k in config})
        except (ValueError, OSError) as exc:
            print(f"warning: ignoring unreadable .ux-audit.json ({exc})", file=sys.stderr)
    ignore_path = root / ".ux-audit-ignore"
    if ignore_path.is_file():
        for line in ignore_path.read_text(encoding="utf-8", errors="ignore").splitlines():
            line = line.strip()
            if line and not line.startswith("#"):
                config["ignore"].append(line)
    return config


def is_ignored(rel, patterns):
    return any(
        fnmatch.fnmatch(rel, p) or fnmatch.fnmatch(rel, p.rstrip("/") + "/*")
        or rel == p.rstrip("/")
        for p in patterns
    )


def collect(root, config):
    sources, images = [], []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in IGNORE_DIRS)
        for name in sorted(filenames):
            path = Path(dirpath) / name
            rel = path.relative_to(root).as_posix()
            if is_ignored(rel, config["ignore"]) or IGNORE_FILE_RE.search(name):
                continue
            ext = path.suffix.lower()
            if ext in IMAGE_EXTS:
                try:
                    images.append((rel, path.stat().st_size))
                except OSError:
                    pass
            elif ext in SOURCE_EXTS:
                try:
                    if path.stat().st_size > MAX_SOURCE_BYTES:
                        continue
                    text = path.read_text(encoding="utf-8", errors="ignore")
                except OSError:
                    continue
                # Skip minified or generated bundles that slipped past names.
                if text and max((len(l) for l in text.splitlines()[:200]), default=0) > 4000:
                    continue
                sources.append(SourceFile(rel, text))
    return sources, images


def detect_stack(root, sources):
    deps = {}
    pkg = root / "package.json"
    if pkg.is_file():
        try:
            data = json.loads(pkg.read_text(encoding="utf-8", errors="ignore"))
            for key in ("dependencies", "devDependencies"):
                deps.update(data.get(key) or {})
        except ValueError:
            pass
    exts = Counter(s.ext for s in sources)
    stack = []
    if "next" in deps:
        stack.append("Next.js")
    if "nuxt" in deps:
        stack.append("Nuxt")
    if "@sveltejs/kit" in deps:
        stack.append("SvelteKit")
    if "astro" in deps:
        stack.append("Astro")
    if any(d.startswith("@angular/") for d in deps):
        stack.append("Angular")
    if "react" in deps and "Next.js" not in stack:
        stack.append("React")
    elif "react" in deps:
        stack.append("React")
    if "vue" in deps or exts[".vue"]:
        stack.append("Vue")
    if "svelte" in deps or exts[".svelte"]:
        stack.append("Svelte")
    for lib, label in (("@mui/material", "MUI"), ("tailwindcss", "Tailwind"),
                       ("bootstrap", "Bootstrap"), ("notistack", "notistack"),
                       ("react-hot-toast", "react-hot-toast"), ("sonner", "sonner"),
                       ("styled-components", "styled-components")):
        if lib in deps:
            stack.append(label)
    if not stack:
        stack.append("Plain HTML/CSS/JS" if exts[".html"] else "Unknown (no package.json framework found)")
    # De-duplicate, keep order.
    return list(dict.fromkeys(stack)), deps


# --------------------------------------------------------------------------
# Small parsers: JSX/HTML start tags, style rules, lengths, contrast
# --------------------------------------------------------------------------

def iter_tags(text, names):
    """Yield (name, start_index, tag_text) for start tags.

    Handles JSX braces and quoted strings, so onClick={() => x()} does not
    end the tag early. This is a scanner, not a parser: malformed or very
    exotic markup can be missed, which is why tag findings stay 'possible'
    or 'likely', never 'confirmed'.
    """
    pattern = re.compile(r"<(" + "|".join(re.escape(n) for n in names) + r")(?=[\s/>])")
    for m in pattern.finditer(text):
        i, depth, quote = m.end(), 0, None
        while i < len(text) and i - m.start() < 4000:
            ch = text[i]
            if quote:
                if ch == quote and text[i - 1] != "\\":
                    quote = None
            elif ch in "\"'`":
                quote = ch
            elif ch == "{":
                depth += 1
            elif ch == "}":
                depth = max(0, depth - 1)
            elif ch == ">" and depth == 0:
                break
            i += 1
        yield m.group(1), m.start(), text[m.start(): i + 1]


def has_attr(tag, *names):
    return any(re.search(r"(?<![\w-])" + re.escape(n) + r"(?=[\s=/>])", tag) for n in names)


def attr_value(tag, name):
    m = re.search(r"(?<![\w-])" + re.escape(name) + r"\s*=\s*(?:\"([^\"]*)\"|'([^']*)'|\{([^}]*)\})", tag)
    if not m:
        return None
    return next(g for g in m.groups() if g is not None).strip().strip("\"'")


def kebab(name):
    return re.sub(r"(?<!^)(?=[A-Z])", "-", name).lower()


DECL_RE = re.compile(
    r"""["']?(--[\w-]+|[A-Za-z][\w-]*)["']?\s*:\s*("[^"]*"|'[^']*'|[^,;\n{}]+)"""
)


def parse_decls(body):
    decls = {}
    for m in DECL_RE.finditer(body):
        key = m.group(1) if m.group(1).startswith("--") else kebab(m.group(1))
        decls[key] = m.group(2).strip().strip(",;").strip("\"'").strip()
    return decls


JS_RULE_RE = re.compile(r"""["']([^"'\n]{1,160})["']\s*:\s*\{([^{}]*)\}""")
CSS_RULE_RE = re.compile(r"([^{};]{1,200})\{([^{}]*)\}")


def style_rules(src):
    """Yield (selector, decls, index) from CSS and CSS-in-JS objects."""
    seen = set()
    if src.ext not in STYLE_EXTS:
        for m in JS_RULE_RE.finditer(src.text):
            selector, body = m.group(1).strip(), m.group(2)
            if not re.search(r"[.#&:\[]|^(a|button|input|body|p|li|td|th)\b", selector):
                continue
            if ":" not in body:
                continue
            seen.add(m.start())
            yield selector, parse_decls(body), m.start()
    if src.ext in STYLE_EXTS | {".vue", ".svelte", ".html", ".astro"} or "`" in src.text:
        for m in CSS_RULE_RE.finditer(src.text):
            selector = " ".join(m.group(1).split())[-160:].strip()
            # Drop JS/template noise in front of the real selector.
            selector = re.split(r"[`=;()]", selector)[-1].strip()
            body = m.group(2)
            if not selector or selector.startswith("@") or ":" not in body or ";" not in body:
                continue
            if not re.match(r"^[\w.#:*\[\]&>+~,\s'\"=-]+$", selector):
                continue
            if m.start() in seen:
                continue
            yield selector, parse_decls(body), m.start()


def length_px(value, font_px=16.0):
    """Parse a CSS length to px. em is relative to the rule font size."""
    if value is None:
        return None
    m = re.match(r"^(-?\d*\.?\d+)\s*(px|rem|em|pt)?$", str(value).strip())
    if not m:
        return None
    num, unit = float(m.group(1)), m.group(2)
    if unit == "rem":
        return num * 16
    if unit == "em":
        return num * font_px
    if unit == "pt":
        return num * 96 / 72
    return num  # px, or a bare JS number which MUI/emotion treat as px


def vertical_padding(decls, font_px):
    top = length_px(decls.get("padding-top"), font_px)
    bottom = length_px(decls.get("padding-bottom"), font_px)
    if top is None or bottom is None:
        parts = (decls.get("padding") or "").split()
        vals = [length_px(p, font_px) for p in parts]
        if vals and all(v is not None for v in vals):
            if len(vals) == 1:
                top = bottom = vals[0]
            elif len(vals) in (2, 3):
                top, bottom = vals[0], vals[0] if len(vals) == 2 else vals[2]
            elif len(vals) >= 4:
                top, bottom = vals[0], vals[2]
    if top is None or bottom is None:
        return None
    return top + bottom


def hex_to_rgb(value):
    m = re.fullmatch(r"#([0-9a-fA-F]{3}|[0-9a-fA-F]{6})", (value or "").strip())
    if not m:
        return None
    h = m.group(1)
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def contrast_ratio(fg, bg):
    """WCAG 2.x relative luminance contrast ratio for two hex colors."""
    def luminance(rgb):
        def chan(c):
            return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
        r, g, b = (chan(c) for c in rgb)
        return 0.2126 * r + 0.7152 * g + 0.0722 * b
    a, b = hex_to_rgb(fg), hex_to_rgb(bg)
    if a is None or b is None:
        return None
    hi, lo = sorted((luminance(a), luminance(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)



# --------------------------------------------------------------------------
# React effects (UX-STATE-02): a balanced-paren reader, not a JS parser
# --------------------------------------------------------------------------

def _mask_noncode(text):
    """Blank strings, comments, and template-literal text, keeping indexes
    and newlines. Code inside ${...} stays. Regex literals are not masked,
    so an effect containing a regex full of brackets can be misread; that
    is one reason effect findings stay 'possible' or 'likely'."""
    out = list(text)
    def blank(i):
        if out[i] != "\n":
            out[i] = " "
    i, n, template, expr = 0, len(text), False, []
    while i < n:
        ch, nxt = text[i], text[i + 1] if i + 1 < n else ""
        if template:
            if ch == "\\" and i + 1 < n:
                blank(i); blank(i + 1); i += 2; continue
            if ch == "`":
                blank(i); template = False; i += 1; continue
            if ch == "$" and nxt == "{":
                blank(i); blank(i + 1); template = False; expr.append(0); i += 2; continue
            blank(i); i += 1; continue
        if ch == "/" and nxt == "/":
            while i < n and text[i] != "\n":
                blank(i); i += 1
            continue
        if ch == "/" and nxt == "*":
            blank(i); blank(i + 1); i += 2
            while i < n and not (text[i] == "*" and i + 1 < n and text[i + 1] == "/"):
                blank(i); i += 1
            if i < n:
                blank(i); blank(min(i + 1, n - 1)); i += 2
            continue
        if ch in "\"'":
            blank(i); i += 1
            while i < n and text[i] != ch and text[i] != "\n":
                if text[i] == "\\" and i + 1 < n:
                    blank(i); blank(i + 1); i += 2
                else:
                    blank(i); i += 1
            if i < n and text[i] == ch:
                blank(i); i += 1
            continue
        if ch == "`":
            blank(i); template = True; i += 1; continue
        if expr and ch == "{":
            expr[-1] += 1
        elif expr and ch == "}":
            if expr[-1] == 0:
                expr.pop(); blank(i); template = True; i += 1; continue
            expr[-1] -= 1
        i += 1
    return "".join(out)


def _split_top(masked, start, end):
    """(start, end) spans split on commas at bracket depth zero."""
    spans, depth, last = [], 0, start
    for i in range(start, end):
        ch = masked[i]
        if ch in "([{":
            depth += 1
        elif ch in ")]}":
            depth -= 1
        elif ch == "," and depth == 0:
            spans.append((last, i)); last = i + 1
    spans.append((last, end))
    return [(a, b) for a, b in spans if masked[a:b].strip()]


def iter_effects(text):
    """Yield (hook, index, callback_masked, deps_masked_or_None).

    Balanced parentheses over masked text, so strings, comments, and
    template literals do not end a call early. No AST, no scope, no
    following a call into a helper in another file. Checks built on this
    must be ones that survive that blindness.
    """
    if "useEffect" not in text and "useLayoutEffect" not in text:
        return
    masked = _mask_noncode(text)
    for m in re.finditer(r"\b(useEffect|useLayoutEffect)\s*\(", masked):
        open_at = masked.index("(", m.start())
        depth, i = 0, open_at
        while i < len(masked) and i - open_at < 30000:
            if masked[i] == "(":
                depth += 1
            elif masked[i] == ")":
                depth -= 1
                if depth == 0:
                    break
            i += 1
        if depth != 0:
            continue
        args = _split_top(masked, open_at + 1, i)
        if not args:
            continue
        callback = masked[args[0][0]:args[0][1]]
        deps = masked[args[1][0]:args[1][1]] if len(args) > 1 else None
        yield m.group(1), m.start(), callback, deps


# --------------------------------------------------------------------------
# The scanner
# --------------------------------------------------------------------------

class Scanner:
    def __init__(self, root, sources, images, config, stack, deps):
        self.root, self.sources, self.images = root, sources, images
        self.config, self.stack, self.deps = config, stack, deps
        self.findings = []
        self._per_file = Counter()

    def add(self, principle, title, severity, confidence, src=None, index=0,
            file=None, line=1, evidence="", why="", cap=None):
        if principle in self.config.get("disable", []):
            return
        rel = src.rel if src else (file or "(repo)")
        if cap is not None:
            key = (rel, title)
            self._per_file[key] += 1
            if self._per_file[key] > cap:
                return
        self.findings.append(Finding(
            principle=principle, title=title, severity=severity,
            confidence=confidence, file=rel,
            line=src.line_of(index) if src else line,
            evidence=snippet(evidence or (src.evidence_at(index) if src else ""), 300),
            why=why, fix=FIXES[principle],
        ))

    def run(self):
        self.check_global()
        for src in self.sources:
            self.check_styles(src)
            self.check_tags(src)
            self.check_code_patterns(src)
        self.check_contrast_tokens()
        self.check_metadata()
        self.check_effects()
        self.check_images()
        self.findings.sort(key=lambda f: (-SEVERITY_RANK[f.severity],
                                          -CONFIDENCE_RANK[f.confidence],
                                          f.principle, f.file, f.line))
        return self.findings

    # -- repo-wide checks -------------------------------------------------
    def check_global(self):
        texts = {s.rel: s.text for s in self.sources}

        # Toast library used but its provider/root never mounted.
        # Require a JSX tag, so a comment saying "there is no Provider"
        # does not count as one.
        for call, provider, lib in (
            (r"\benqueueSnackbar\s*\(", r"<SnackbarProvider[\s>]", "notistack"),
            (r"\btoast\s*[.(]", r"<Toaster[\s/>]", "toast (react-hot-toast/sonner)"),
        ):
            users = [s for s in self.sources if re.search(call, s.text)]
            if lib.startswith("toast") and not ({"react-hot-toast", "sonner"} & set(self.deps)):
                continue
            if users and not any(re.search(provider, t) for t in texts.values()):
                calls = sum(len(re.findall(call, s.text)) for s in users)
                self.add("UX-FEED-03", f"{lib} called with no provider mounted",
                         "high", "likely", src=users[0],
                         index=re.search(call, users[0].text).start(),
                         evidence=f"{calls} call(s) in {len(users)} file(s); no provider tag anywhere in the repo",
                         why="Without the provider these messages are usually swallowed, so success and failure can both look like nothing happened. Verify at runtime; some setups mount it outside this repo.")

        # Route-change feedback, checked where it belongs: the app shell.
        shells = [s for s in self.sources if re.search(
            r"(^|/)(_app|layout|App|main|root)\.(js|jsx|ts|tsx|vue|svelte)$", s.rel)]
        is_spa = bool({"Next.js", "Nuxt", "SvelteKit", "React", "Vue", "Svelte", "Angular"} & set(self.stack))
        has_loading_route = any(re.search(r"(^|/)loading\.(js|jsx|ts|tsx)$", s.rel) for s in self.sources)
        feedback = re.compile(r"nprogress|routeChangeStart|navigationStart|"
                              r"useNavigation|router\.events|NavigationProgress|"
                              r"progress[-_ ]?bar|topbar|pace-js", re.I)
        if is_spa and shells and not has_loading_route and not any(feedback.search(s.text) for s in shells):
            self.add("UX-FEED-01", "No route-change feedback in the app shell",
                     "medium", "possible", src=shells[0], index=0,
                     evidence=f"checked {', '.join(s.rel for s in shells[:4])}",
                     why="A tap on slow venue Wi-Fi may show nothing until the next page arrives, so people tap again. A listener in one feature page (an unsaved-changes guard) is not app-wide feedback.")

        # Focus style: a global rule, not scattered per-component rings.
        global_styles = [s for s in self.sources if s.ext in STYLE_EXTS
                         or re.search(r"(global|globals|theme|design|tokens|_app|layout)", s.rel, re.I)]
        focus_files = [s for s in self.sources if ":focus-visible" in s.text]
        if self.sources and not focus_files:
            anchor = (global_styles or self.sources)[0]
            self.add("UX-A11Y-01", "No :focus-visible style anywhere",
                     "high", "likely", src=anchor, index=0,
                     evidence="0 files mention :focus-visible",
                     why="Keyboard users get whatever the browser or component library leaves them, which is often nothing after a CSS reset.")
        elif global_styles and not any(":focus-visible" in s.text for s in global_styles):
            self.add("UX-A11Y-01", "Focus rings are per-component, none global",
                     "medium", "possible", src=global_styles[0], index=0,
                     evidence=f":focus-visible in {len(focus_files)} file(s), none of them a global/theme/design file",
                     why="Scattered rings mean every new component starts with no keyboard focus until someone remembers. One global rule fixes the class.")

        # Reduced motion: remember whether a blanket rule exists.
        self.global_reduced = any(
            "prefers-reduced-motion" in s.text and re.search(r"\*\s*[,{]", s.text)
            for s in global_styles)

    # -- style rules -------------------------------------------------------
    def check_styles(self, src):
        control_re = re.compile(r"(btn|button|chip|pill|\btab\b|toggle|cta|icon-btn|fab\b)", re.I)
        for selector, decls, index in style_rules(src):
            if re.search(r":(hover|active|focus|disabled|before|after)", selector):
                continue
            font_px = length_px(decls.get("font-size")) or 16.0
            has_font = "font-size" in decls and length_px(decls.get("font-size")) is not None

            # Touch target height: explicit, or estimated from type + padding.
            if control_re.search(selector) or re.match(r"^(&\s*)?button\b", selector):
                explicit = length_px(decls.get("min-height") or decls.get("height"), font_px)
                height, basis = explicit, "declared height"
                if height is None and has_font:
                    pad = vertical_padding(decls, font_px)
                    if pad is not None:
                        lh = decls.get("line-height", "1.2")
                        try:
                            lh_px = float(lh) * font_px if re.fullmatch(r"\d*\.?\d+", lh) else (length_px(lh, font_px) or font_px * 1.2)
                        except ValueError:
                            lh_px = font_px * 1.2
                        border = 2 if re.search(r"\b1px\b", decls.get("border", "")) else 0
                        height, basis = lh_px + pad + border, "estimated from font, line-height, padding"
                if height is not None and 8 <= height < 44:
                    self.add("UX-ACT-02", "Control style under 44px tall",
                             "high" if height < 32 else "medium", "possible",
                             src=src, index=index, cap=8,
                             evidence=f"{selector}: about {height:.0f}px ({basis})",
                             why="Small targets are slower and error prone on touch (Fitts's law), and a shared token makes every button small at once. Confirm the rendered size; a parent may add padding.")

            # Very small type. Tags and eyebrows are often deliberate, so
            # this stays low/possible; content at 11px is still worth a look.
            if has_font and font_px <= 11:
                self.add("UX-TYPE-01", "Type at 11px or smaller", "low", "possible",
                         src=src, index=index, cap=6,
                         evidence=f"{selector}: font-size {decls.get('font-size')}",
                         why="Fine for a decorative eyebrow, hard work if it carries counts, dates, or status people must read.")

            # Inputs under 16px trigger iOS focus zoom.
            if has_font and font_px < 16 and re.search(r"(^|[\s,>])(input|select|textarea)\b|search.*input|input.*search", selector, re.I):
                self.add("UX-TYPE-01", "Input type under 16px", "medium", "possible",
                         src=src, index=index, cap=4,
                         evidence=f"{selector}: font-size {decls.get('font-size')}",
                         why="iOS Safari zooms the page when a focused input is under 16px, then leaves the user zoomed.")

            # Literal color on literal background in one rule: computable.
            fg, bg = decls.get("color"), decls.get("background-color") or decls.get("background")
            ratio = contrast_ratio(fg or "", bg or "")
            if ratio is not None and ratio < 4.5:
                large = font_px >= 24 or (font_px >= 18.7 and str(decls.get("font-weight", "")) in ("600", "700", "bold"))
                if not (large and ratio >= 3):
                    self.add("UX-A11Y-02", "Text contrast under 4.5:1 in one rule",
                             "high" if ratio < 3 else "medium", "confirmed",
                             src=src, index=index, cap=8,
                             evidence=f"{selector}: {fg} on {bg} = {ratio:.2f}:1",
                             why="Computed from the two literal values in this rule. Check whether this state carries real content.")

        # outline: none without an obvious replacement in the same file.
        has_replacement = bool(re.search(r":focus(-visible|-within)?\b[^{]*\{[^}]*(outline|box-shadow|border)", src.text)
                               or re.search(r"[\"']:focus[\"']|focus-visible", src.text))
        for m in re.finditer(r"outline\s*:\s*[\"']?(none|0(px)?)\b|outline\s*:\s*0\s*[,;}]", src.text):
            line = src.lines[src.line_of(m.start()) - 1] if src.lines else ""
            # Programmatic-focus scroll containers are not interactive
            # controls; removing their outline is normal practice.
            if "scrollMargin" in line or "scroll-margin" in line or "tabIndex={-1}" in line or 'tabindex="-1"' in line:
                continue
            if re.search(r"\?\s*[\"'][^\"']*[\"']\s*:\s*[\"']none[\"']", line):
                continue  # conditional highlight, not a blanket removal
            self.add("UX-A11Y-01", "Outline removed" + ("" if has_replacement else ", no focus style in file"),
                     "medium" if has_replacement else "high",
                     "possible" if has_replacement else "likely",
                     src=src, index=m.start(), cap=6,
                     why="If this element is interactive and nothing replaces the ring, keyboard focus is invisible here. Check what the rule applies to.")

        # Motion without a reduced-motion path.
        motion = re.search(r"@keyframes|\banimation\s*:|\bconfetti\b|animationIterationCount|"
                           r"\binfinite\b[^;\n]*animation|<video[^>]*\bauto[pP]lay\b", src.text, re.I)
        if motion and "prefers-reduced-motion" not in src.text and not getattr(self, "global_reduced", False):
            self.add("UX-A11Y-04", "Animation with no reduced-motion check in file",
                     "medium", "possible", src=src, index=motion.start(),
                     why="Loops, confetti, and large movement can make vestibular users ill. A global rule elsewhere would cover CSS, rarely JS confetti.")

    def check_contrast_tokens(self):
        """CSS variable tokens: text-ish vars against the page background var."""
        # Whole hyphen parts only, so --pink is not an "ink" token.
        text_parts = {"ink", "text", "faint", "muted", "grey", "gray", "secondary",
                      "foreground", "fg", "caption", "subtle", "disabled", "placeholder"}
        bg_names = ["--paper", "--background", "--bg", "--page", "--surface", "--body-bg", "--base"]
        for src in self.sources:
            tokens = {}
            positions = {}
            for m in re.finditer(r"[\"']?(--[\w-]+)[\"']?\s*:\s*[\"']?(#[0-9a-fA-F]{3,6})\b", src.text):
                tokens[m.group(1)] = m.group(2)
                positions[m.group(1)] = m.start()
            if len(tokens) < 3:
                continue
            bg_name = next((n for n in bg_names if n in tokens), None)
            if not bg_name:
                continue  # assuming white invents failures on dark pages
            bg = tokens[bg_name]
            for name, value in tokens.items():
                if not (set(name.lower().split("-")) & text_parts) or name == bg_name:
                    continue
                ratio = contrast_ratio(value, bg)
                if ratio is not None and ratio < 4.5:
                    uses = sum(s.text.count(f"var({name})") for s in self.sources)
                    self.add("UX-A11Y-02", "Text token under 4.5:1 on the page background",
                             "high" if ratio < 3.5 else "medium", "confirmed",
                             src=src, index=positions[name],
                             evidence=f"{name} {value} on {bg_name} {bg} = {ratio:.2f}:1; {uses} var() use(s) in repo",
                             why="The ratio is exact for these tokens; what needs a human is whether the token carries content (counts, dates) or only decoration. Dark surfaces need their own check.")

    # -- markup tags -------------------------------------------------------
    def check_tags(self, src):
        if src.ext in STYLE_EXTS:
            return
        self._check_inputs(src)
        self._check_images_tags(src)
        self._check_icon_buttons(src)
        self._check_tables_and_links(src)

    def _check_inputs(self, src):
        semantics = [
            (re.compile(r"\b(e-?mail)\b", re.I), "email", "email"),
            (re.compile(r"\b(phone|tel|mobile|cell)\b", re.I), "tel", "tel"),
            (re.compile(r"\b(full|first|last|your|given|family|contact)\s+name\b", re.I), None, "name"),
            (re.compile(r"\b(street|address)\b", re.I), None, "street-address"),
            (re.compile(r"\b(zip|postal)\b", re.I), None, "postal-code"),
            (re.compile(r"\b(organization|company|employer)\b", re.I), None, "organization"),
            (re.compile(r"\b(website|url|linkedin|github)\b", re.I), "url", "url"),
            (re.compile(r"\b(city)\b", re.I), None, "address-level2"),
        ]
        skip_types = {"hidden", "checkbox", "radio", "file", "submit", "button", "search",
                      "range", "color", "date", "datetime-local", "time", "month"}
        for name, index, tag in iter_tags(src.text, ["input", "TextField", "Input", "textarea", "TextArea"]):
            type_value = (attr_value(tag, "type") or "").lower()
            if type_value in skip_types or has_attr(tag, "select"):
                continue
            # Identity text only: labels and names, not handlers or values,
            # so value={formData.email} on a bio field cannot misfire as much.
            identity = " ".join(filter(None, [
                attr_value(tag, a) for a in ("name", "id", "label", "placeholder", "aria-label", "title")
            ]))
            identity = re.sub(r"([a-z])([A-Z])", r"\1 \2", identity).replace("_", " ").replace("-", " ")
            if not identity:
                continue
            problems = []
            autocomplete = attr_value(tag, "autoComplete") or attr_value(tag, "autocomplete")
            for pattern, want_type, token in semantics:
                if not pattern.search(identity):
                    continue
                if want_type and type_value != want_type and name != "textarea":
                    problems.append(f"looks like {token} but type is {type_value or 'unset (text)'}")
                if not autocomplete and token != "url":
                    # A LinkedIn field wants type=url; autoComplete=url
                    # would offer the wrong thing, so do not ask for it.
                    problems.append(f"no autoComplete (want \"{token}\")")
                elif autocomplete and autocomplete.lower() == "off":
                    problems.append(f"autoComplete=\"off\" on a {token} field")
                break
            if problems:
                self.add("UX-FORM-03", "Field missing autocomplete or semantic type",
                         "medium", "likely", src=src, index=index, cap=12,
                         evidence=f"{snippet(tag, 110)} :: {'; '.join(problems)}",
                         why="No autofill and, for phone, no phone keypad on mobile. Field identity is read from name/id/label/placeholder, so confirm it is really that field.")
            if has_attr(tag, "placeholder") and "{..." not in tag and not has_attr(tag, "label", "aria-label", "aria-labelledby", "id", "title"):
                self.add("UX-A11Y-03", "Placeholder may be the only label",
                         "medium", "possible", src=src, index=index, cap=6,
                         evidence=snippet(tag, 130),
                         why="Placeholders vanish on typing and are not reliable accessible names. A wrapping <label> would not be seen by this scan.")

    def _check_images_tags(self, src):
        for name, index, tag in iter_tags(src.text, ["img", "Image"]):
            if not has_attr(tag, "alt"):
                self.add("UX-A11Y-03", "Image without alt", "medium", "likely",
                         src=src, index=index, cap=8, evidence=snippet(tag, 130),
                         why="Screen readers get a filename or nothing. Decorative images want alt=\"\" on purpose, not a missing attribute.")
            sized = has_attr(tag, "width", "fill") or "aspect" in tag.lower()
            if name == "img" and not sized:
                self.add("UX-PERF-01", "Image without dimensions", "low", "possible",
                         src=src, index=index, cap=8, evidence=snippet(tag, 130),
                         why="Without width/height or aspect-ratio the page can jump when the image lands (CLS). CSS may size it; the scan cannot tell.")

    def _check_icon_buttons(self, src):
        for name, index, tag in iter_tags(src.text, ["IconButton", "IconBtn"]):
            if has_attr(tag, "aria-label", "aria-labelledby", "title", "label"):
                continue
            before = src.text[max(0, index - 300):index]
            tooltip = "<Tooltip" in before and "</Tooltip>" not in before.rsplit("<Tooltip", 1)[-1]
            self.add("UX-A11Y-03",
                     "Icon button labelled by tooltip only" if tooltip else "Icon button without an accessible label",
                     "low" if tooltip else "medium", "possible" if tooltip else "likely",
                     src=src, index=index, cap=10, evidence=snippet(tag, 130),
                     why="Tooltips do nothing on touch and are inconsistent for screen readers; the button itself needs aria-label." if tooltip
                     else "An icon alone has no name for screen readers and no hint on touch. Spread props ({...props}) could carry a label the scan cannot see.")
        # Plain <button> whose whole content is an icon.
        for m in re.finditer(r"<button\b([^>]*)>(.*?)</button>", src.text, re.S):
            attrs, inner = m.group(1), m.group(2)
            if len(inner) > 400 or re.search(r"aria-label|title=", attrs):
                continue
            text_only = re.sub(r"<[^>]+>|\{[^}]*\}", "", inner).strip()
            if not text_only and re.search(r"<(svg|Icon|\w+Icon|i)\b", inner):
                self.add("UX-A11Y-03", "Icon-only button without an accessible label",
                         "medium", "likely", src=src, index=m.start(), cap=8,
                         why="No text and no aria-label means no accessible name.")

    def _check_tables_and_links(self, src):
        table = re.search(r"<(table|Table)(?=[\s>])", src.text)
        if table and not re.search(r"data-label|mobile.*card|card.*mobile|priority.*column", src.text, re.I | re.S):
            scrolls = re.search(r"TableContainer|overflow-?x|overflowX", src.text)
            self.add("UX-MOB-01",
                     "Table relies on horizontal scroll on mobile" if scrolls else "Table with no responsive hint in file",
                     "low" if scrolls else "medium", "possible", src=src, index=table.start(),
                     why="A scroll container stops the page breaking, but row context is still lost one handed on a phone. Check the tables staff actually use on site first; admin-only desktop tables may be fine." if scrolls
                     else "Wide tables on phones become sideways scrolling with lost row context. A wrapper in a parent component would not be seen here.")
        for name, index, tag in iter_tags(src.text, ["a", "Link"]):
            if re.search(r"target\s*=\s*[\"'{]_blank", tag) and not re.search(r"rel\s*=\s*[\"'{][^\"'}]*(noopener|noreferrer)", tag):
                self.add("UX-NAV-01", "target=_blank without rel=noopener",
                         "low", "likely", src=src, index=index, cap=6,
                         evidence=snippet(tag, 130),
                         why="The new tab can script the opener in older browsers, and surprise tabs deserve a reason at all.")

    # -- code patterns -----------------------------------------------------
    def check_code_patterns(self, src):
        if src.ext in STYLE_EXTS:
            return
        text = src.text

        # Draft expiry: storage plus a short lifetime in the same file.
        if re.search(r"(local|session)Storage", text) and re.search(r"savedAt|draft|persist|formData", text, re.I):
            expiry = re.search(
                r"(hours?\w*\s*[<>]=?\s*24\b|24\s*\*\s*60\s*\*\s*60|86400|"
                r"1000\s*\*\s*60\s*\*\s*60\s*\*\s*24|less than 24 hours|"
                r"(MAX_AGE|EXPIR\w*|TTL)\w*\s*=\s*[^;\n]*(24|86400)|"
                r"Date\.now\(\)\s*-\s*\w+\s*>\s*[^;\n]*(24|86400))", text, re.I)
            # 45 * 24 * 60 * 60 is 45 days, not a day. A multiplier in
            # front of the match means the lifetime is longer.
            if expiry and re.search(r"[\w)]\s*\*\s*$", text[max(0, expiry.start() - 12):expiry.start()]):
                expiry = None
            if expiry:
                line = src.lines[src.line_of(expiry.start()) - 1] if src.lines else ""
                if re.search(r"[Bb]uffer|diffInDays|totalDays|daysBetween|msPerDay|MS_PER_DAY", line):
                    expiry = None  # date arithmetic, not a draft lifetime
            if expiry:
                self.add("UX-FORM-01", "Saved draft appears to expire in about a day",
                         "high", "likely", src=src, index=expiry.start(),
                         why="People come back after a weekend, not within a day, and a silent expiry breaks any 'continue later' promise. Check the exact lifetime and whether the user is told.")

        # window.confirm / alert
        for m in re.finditer(r"\bwindow\.confirm\s*\(|(?<![\w.])confirm\s*\(\s*[\"'`]", text):
            self.add("UX-FEED-04", "Native confirm dialog", "medium", "likely",
                     src=src, index=m.start(), cap=6,
                     why="Confirm dialogs train people to click through, cannot be styled or tested well, and block the page. Undo is better for anything reversible; an in-app dialog that names the consequence for the rest.")
        for m in re.finditer(r"\bwindow\.alert\s*\(|(?<![\w.])alert\s*\(\s*[\"'`]", text):
            self.add("UX-FEED-03", "Native alert dialog", "low", "likely",
                     src=src, index=m.start(), cap=4,
                     why="Alerts block the page and read as a browser error. Use the toast or inline error system.")

        # Whole-query substring search, per file.
        # Variable argument only: includes("linkedin.com") is not search.
        includes = list(re.finditer(r"toLowerCase\(\)\s*\.\s*includes\s*\(\s*(?![\"'])", text))
        if includes and re.search(r"search|filter|query", text, re.I) \
                and not re.search(r"split\s*\(\s*/|split\s*\(\s*[\"']\s|tokeniz|fuse|fuzzy|MiniSearch|lunr|every\(\s*\(?\w+\)?\s*=>[^)]*includes", text, re.I):
            self.add("UX-SEARCH-01", "Whole-query substring search",
                     "medium", "possible", src=src, index=includes[0].start(),
                     evidence=f"{len(includes)} toLowerCase().includes() site(s) in this file, no tokenizing seen",
                     why="'react food bank' matches nothing if the words live in different fields, and one typo matches nothing at all. Tokenize before reaching for a fuzzy library.")

        # Listing state kept out of the URL.
        state = re.search(r"\[\s*(\w*(?:search|filter|query|sort|page)\w*)\s*,\s*set\w+\s*\]\s*=\s*useState\(\s*(?!false|true)", text, re.I)
        if state and re.search(r"mention|isSearching|autocomplete", state.group(1), re.I):
            state = None
        if state and re.search(r"\.filter\s*\(|search", text, re.I) \
                and not re.search(r"searchParams|router\.query|URLSearchParams|history\.(push|replace)State|useSearchParams|route\.query|location\.search", text):
            self.add("UX-SEARCH-01", "Search/filter/page state not in the URL",
                     "medium", "possible", src=src, index=state.start(),
                     why="Open a result from page 4, press Back, land on page 1 unfiltered. URL state also makes the view shareable. State may be synced by a parent the scan cannot see.")

        # One top-level error string for a whole form.
        single = re.search(r"\[\s*(error|errorMessage|formError)\s*,\s*set\w+\s*\]\s*=\s*useState\(\s*[\"']", text)
        if single and re.search(r"<(form|TextField|input)\b", text) \
                and len(re.findall(r"set\w*Error\s*\(", text)) >= 3 \
                and not re.search(r"errors\s*\[|fieldErrors|errors\.\w+\s*&&|setErrors\s*\(", text):
            self.add("UX-FORM-02", "Single top-level error string for a form",
                     "high", "possible", src=src, index=single.start(),
                     evidence=f"{len(re.findall(r'set\w*Error\s*\(', text))} setError call(s), no per-field errors object seen",
                     why="First failure wins, no field marked, and an alert above a long form can be off screen, so Next looks dead. Some files also use helperText for hints; check where validation actually lands.")

        # Multi-step form where Enter submits everything.
        if re.search(r"activeStep|currentStep|Stepper", text) \
                and re.search(r"onSubmit\s*=.{0,200}?(handleSubmit|submit\w*)\s*[}(]", text, re.S) \
                and not re.search(r"key\s*===?\s*[\"']Enter[\"']|[\"']Enter[\"']\s*===?", text):
            m = next((c for c in re.finditer(r"onSubmit\s*=", text)
                      if re.search(r"handleSubmit|submit\w*\s*\(", text[c.start():c.start() + 250])), None)
            self.add("UX-FORM-02", "Multi-step form: Enter may submit the whole form",
                     "medium", "possible", src=src, index=m.start() if m else 0,
                     why="Enter in a step 1 text field can run full validation on fields the user has not seen yet. Test it; a submit handler that checks the step is fine.")

        # Silent catches: failure rendered as empty.
        for m in re.finditer(r"\bcatch\s*(\([^)]*\))?\s*\{([^{}]{0,300})\}", text):
            body = m.group(2)
            if re.search(r"set\w*(Error|Failed|Message|Notification|Snack|Feedback)|throw|toast|snack|notify|enqueueSnackbar|alert|setStatus|onError|reportError|Sentry", body, re.I):
                continue
            if not re.search(r"\bfetch\s*\(|axios\.|\.get\s*\(\s*[\"'`/]|api\w*\s*\(", text[max(0, m.start() - 900):m.start()]):
                continue
            if not re.search(r"console\.|set\w+\s*\(|^\s*$|silently|ignore", body):
                continue
            self.add("UX-FEED-02", "Fetch failure swallowed with no error state",
                     "medium", "possible", src=src, index=m.start(), cap=3,
                     evidence=snippet("catch {" + body + "}", 140),
                     why="If the catch only logs or clears loading, an outage renders as 'nothing here'. An error returned to a caller that ignores it is the same bug; trace the consumer.")

        # Disabled for a reason the user cannot see. Loading states exempt.
        for m in re.finditer(r"disabled\s*=\s*\{([^}]{1,120})\}", text):
            cond = m.group(1)
            if re.search(r"loading|submitting|pending|saving|busy|inFlight|isValidating|completing|checking|uploading|deleting", cond, re.I):
                continue
            if re.search(r"!\s*on[A-Z]|index|activeStep|currentStep|page\b|===\s*0|<=|>=|length\s*-\s*1|\.enabled|disabled", cond):
                continue  # first/last/step bounds explain themselves
            if not re.search(r"!\s*\w|\.length\s*===?\s*0|trim\(\)", cond):
                continue
            window = text[max(0, m.start() - 400): m.start() + 400]
            if re.search(r"Tooltip|aria-describedby|title=", window):
                continue
            self.add("UX-ACT-01", "Disabled control with no explanation nearby",
                     "low", "possible", src=src, index=m.start(), cap=2,
                     evidence=snippet("disabled={" + cond + "}", 130),
                     why="A grey button with no reason is a dead end. Say what is missing next to it, or keep it enabled and explain on click. Explanations further away in the file are not seen here.")

        # Nav with no current-page state.
        if re.search(r"(nav|header|menu)", Path(src.rel).name, re.I) \
                and len(re.findall(r"href\s*=", text)) >= 3 \
                and not re.search(r"aria-current|pathname|asPath|usePathname|route\.path|activeClass|isActive|NavLink", text):
            self.add("UX-NAV-01", "Navigation with no current-page state",
                     "medium", "possible", src=src, index=0,
                     evidence=f"{len(re.findall(r'href', text))} href(s), no aria-current or pathname check",
                     why="Nothing tells sighted or screen-reader users where they are. Active state may come from a child link component; check.")

        # Click-only rows: onClick on a non-interactive element.
        for name, index, tag in iter_tags(text, ["div", "li", "span", "tr", "ListItem", "Card"]):
            # onClick at brace depth 0 only: a nested <IconButton onClick>
            # inside secondaryAction={...} belongs to the button.
            depth, own_click = 0, False
            for token in re.finditer(r"\{|\}|\bonClick\s*=", tag):
                if token.group() == "{":
                    depth += 1
                elif token.group() == "}":
                    depth = max(0, depth - 1)
                elif depth == 0:
                    own_click = True
            if own_click and not re.search(r"role\s*=|tabIndex|tabindex", tag):
                self.add("UX-A11Y-01", "Click handler on a non-interactive element",
                         "medium", "possible", src=src, index=index, cap=4,
                         evidence=snippet(tag, 130),
                         why="No keyboard path, no focus, no role. A real button or link inside may carry the action; if the row itself is the target, this is a gap.")

    # -- page metadata (UX-META-01) ---------------------------------------
    # Alt text is already UX-A11Y-03; this is titles, descriptions, share
    # tags, duplicate titles, relative og:image, and noindex. The hard part
    # is not flooding a framework app: a shell that renders metadata for
    # every page (_app reading pageProps, a root layout export) turns
    # "this page has no <title> in source" into a guess, so those pages
    # collapse into one aggregate possible lead. Literal facts (the same
    # <title> text in two routes, a relative og:image, noindex in the
    # shell) are still reported either way.
    def check_metadata(self):
        route_exts = {".js", ".jsx", ".ts", ".tsx"}
        shells, pages = [], []
        for src in self.sources:
            rel, name = src.rel, Path(src.rel).name
            if src.ext not in route_exts:
                continue
            in_pages = bool(re.search(r"(^|/)pages/", rel))
            in_app = bool(re.search(r"(^|/)app/", rel))
            if re.match(r"(_app|_document|layout|root-layout)\.", name) and (in_pages or in_app):
                shells.append(src)
            elif in_pages and not name.startswith("_") \
                    and not re.search(r"(^|/)api/|\.xml\.|sitemap|robots\.", rel):
                pages.append(src)
            elif in_app and re.match(r"page\.", name):
                pages.append(src)

        # Standalone HTML only when no framework owns routing: in a Next
        # repo, .html files are usually docs and reports, not routes.
        html_pages = []
        if not ({"Next.js", "Nuxt", "SvelteKit", "Angular"} & set(self.stack)):
            html_pages = [s for s in self.sources if s.ext in (".html", ".htm")
                          and re.search(r"<!doctype|<html[\s>]", s.text, re.I)
                          and not re.search(r"(^|/)(docs|playwright-report|coverage)/", s.rel)
                          and not re.match(r"(google[\w-]+|BingSiteAuth)", Path(s.rel).name)]

        meta_signal = re.compile(
            r"<title[\s>]|name\s*=\s*[\"']description[\"']|og:|openGraph|"
            r"export\s+(const|let)\s+metadata\b|generateMetadata|metaTags|"
            r"pageProps\.title|<\w*(Seo|SEO|MetaTags|PageHead)\b|NextSeo|"
            r"\b(ogTitle|metaTitle|seoTitle|metaDescription|pageTitle)\b")
        global_shells = [s for s in shells if meta_signal.search(s.text)]

        # A dynamic mechanism (metadata export, SEO component, openGraph
        # props) cannot be field-checked from source; literal head markup
        # can. Pages with neither are missing everything we can see.
        dynamic = re.compile(
            r"export\s+(const|let)\s+metadata\b|generateMetadata|openGraph|"
            r"<\w*(Seo|SEO|MetaTags|PageHead)\b|NextSeo|\w*[Ss]eoProps|"
            r"\b(ogTitle|metaTitle|seoTitle|metaDescription)\b")

        def missing_pieces(src):
            if dynamic.search(src.text):
                return []
            pieces = []
            if not re.search(r"<title[\s>]", src.text):
                pieces.append("title")
            if not re.search(r"name\s*=\s*[\"']description[\"']", src.text):
                pieces.append("meta description")
            if "og:title" not in src.text and "og:image" not in src.text:
                pieces.append("share tags (og:title, og:image)")
            elif "og:image" not in src.text:
                pieces.append("og:image")
            return pieces

        if global_shells:
            bare = [s for s in pages if not meta_signal.search(s.text)
                    and "<Head" not in s.text and "next/head" not in s.text]
            if bare and pages:
                examples = ", ".join(s.rel for s in bare[:5])
                self.add("UX-META-01", "Route files with no page-level metadata signals",
                         "medium", "possible", src=bare[0], index=0,
                         evidence=(f"{len(bare)} of {len(pages)} route file(s) show no title, "
                                   f"description, og, or head component; global metadata in "
                                   f"{global_shells[0].rel} may cover them. Examples: {examples}"),
                         why="One aggregate lead on purpose, not per-page spam: the shell may fill these in from props or defaults, or they may all share one title and preview. Check the rendered head of a few, starting with funnel pages.")
        else:
            for src in pages:
                pieces = missing_pieces(src)
                if pieces:
                    self.add("UX-META-01", "Page missing " + ", ".join(pieces),
                             "high" if "title" in pieces else "medium", "likely",
                             src=src, index=0,
                             evidence="no global metadata in any _app/_document/layout shell either",
                             why="Tabs, history, screen readers, search results, and pasted links all start from this. A wrapper component the scan does not recognize could supply it; check the rendered head.")
        for src in html_pages:
            pieces = missing_pieces(src)
            if pieces:
                self.add("UX-META-01", "Page missing " + ", ".join(pieces),
                         "high" if "title" in pieces else "medium", "likely",
                         src=src, index=0,
                         why="Tabs, history, screen readers, search results, and pasted links all start from this. Server-side includes would not be seen here.")

        # Duplicate literal titles across routes. Dynamic titles skipped.
        titles = defaultdict(list)
        for src in pages + html_pages:
            m = re.search(r"<title[^>]*>\s*([^<{]+?)\s*</title>", src.text, re.S)
            if m:
                titles[" ".join(m.group(1).split())].append((src, m.start()))
        for title, hits in sorted(titles.items()):
            if len({s.rel for s, _ in hits}) >= 2:
                self.add("UX-META-01", "Same literal title on multiple pages",
                         "medium", "likely", src=hits[0][0], index=hits[0][1],
                         evidence=(f"\"{snippet(title, 80)}\" in {len(hits)} file(s): "
                                   + ", ".join(s.rel for s, _ in hits[:5])),
                         why="Identical tabs, history entries, and search results. Intentional for a step series sometimes; rarely for distinct pages.")

        # Relative og:image: crawlers and chat apps often cannot resolve it.
        for src in pages + html_pages + shells:
            for m in re.finditer(r"og:image[^>\n]{0,120}?content\s*[=:]\s*[\"'](/[^\"']*|\./[^\"']*)[\"']"
                                 r"|content\s*[=:]\s*[\"'](/[^\"']*|\./[^\"']*)[\"'][^>\n]{0,120}?og:image", src.text):
                self.add("UX-META-01", "Relative og:image URL", "medium", "likely",
                         src=src, index=m.start(), cap=3,
                         evidence=snippet(m.group(0), 130),
                         why="The Open Graph protocol expects absolute URLs; relative ones preview as no image in many chat and mail clients. A framework that absolutizes metadata at build time would be a false positive; check the rendered head.")

        # noindex: sitewide in a shell is usually a staging leftover.
        # Per page it is often deliberate (cart, admin, letters), so it
        # gets one aggregate verify-intent lead, never a per-page flood.
        noindex = re.compile(r"(robots|content|X-Robots-Tag)[^\n]{0,100}noindex|"
                             r"noindex[^\n]{0,60}(robots|X-Robots)")
        def has_noindex(src):
            return (any(noindex.search(line) for line in src.lines
                        if not line.strip().startswith(("//", "*", "/*", "<!--")))
                    or bool(re.search(r"robots\s*:\s*\{[^}]{0,120}index\s*:\s*false", src.text, re.S)))
        for src in shells:
            if has_noindex(src):
                self.add("UX-META-01", "noindex in the app shell (sitewide?)",
                         "high", "likely", src=src,
                         index=next((m.start() for m in noindex.finditer(src.text)), 0),
                         why="A robots noindex in _app, _document, or the root layout can hide every public page, a classic staging leftover. Conditional logic may scope it; verify the rendered head on the homepage.")
        flagged = [s for s in pages + html_pages if has_noindex(s)]
        if flagged:
            self.add("UX-META-01", "Pages set noindex: verify each is deliberate",
                     "low", "possible", src=flagged[0], index=0,
                     evidence=(f"{len(flagged)} page file(s), for example "
                               + ", ".join(s.rel for s in flagged[:6])),
                     why="Cart, admin, and private pages should stay out of indexes. The lead is the public funnel page hiding in this list; read the list, do not just count it.")


    # -- React effects (UX-STATE-02) --------------------------------------
    # Deliberately narrow. Effect count is not a finding, and neither is
    # "effect only setStates" or "fetch with no abort": measured against a
    # hand classification of 519 effects in a real Next.js site, the first
    # was 76% false positives as a bug claim (most hits were form buffers
    # or fetching behind helpers) and the second had 26% recall with about
    # 38% false positives, because fetching hides behind load() and API
    # helpers a regex cannot follow. Fetch-inside-map by co-occurrence was
    # about 90% false. Those live in the manual checklist. What ships here
    # is deterministic or measured low-noise: the official linter missing,
    # a rotating credential in deps (7% false positives before excluding
    # ref syncs, which this does), duplicate endpoint templates, and
    # guards that are wrong by construction.
    def check_effects(self):
        js = [s for s in self.sources if s.ext in (".js", ".jsx", ".ts", ".tsx", ".mjs")]
        effects = [(src, e) for src in js for e in iter_effects(src.text)]
        if not effects:
            return
        # refreshToken is deliberately absent: in client code it is as
        # often a reload-trigger counter prop as a credential.
        token_re = re.compile(r"^(?:\w+\.)?(accessToken|idToken|authToken|sessionToken|access_token)$")
        subscriptions = (
            (r"\baddEventListener\s*\(", r"\bremoveEventListener\s*\(", "adds an event listener"),
            (r"\bsetInterval\s*\(", r"\bclearInterval\s*\(", "starts an interval"),
            (r"\bnew\s+(IntersectionObserver|ResizeObserver|MutationObserver)\b", r"\.disconnect\s*\(", "creates an observer"),
            (r"\bnew\s+(WebSocket|EventSource)\b", r"\.close\s*\(", "opens a socket or event source"),
        )
        for src, (hook, index, body, deps) in effects:
            if re.match(r"\s*async\b", body):
                self.add("UX-STATE-02", "Async effect callback",
                         "medium", "likely", src=src, index=index, cap=3,
                         why="An async callback returns a promise, so React never sees a cleanup function and races or leaks have nowhere to be cancelled. Define an async function inside and call it, or move the work to a query cache or handler.")
            if deps is None:
                self.add("UX-STATE-02", "Effect with no dependency array",
                         "medium", "likely", src=src, index=index, cap=3,
                         why="This runs after every render. Occasionally deliberate, usually a refetch, a flicker, or a loop waiting for the state it sets. Name what it syncs with, or delete it and derive the value.")
            else:
                inner = deps.strip()
                if inner.startswith("[") and inner.endswith("]"):
                    items = [deps[a:b].strip() for a, b in _split_top(deps, deps.index("[") + 1, deps.rindex("]"))]
                    rotating = [i for i in items if token_re.match(i)]
                    # tokenRef.current = accessToken is the fix, not the bug.
                    without_ref = re.sub(r"[\w.]+\.current\s*=[^;]+;?", "", body)
                    ref_sync = ".current" in body and set(
                        re.findall(r"\b(\w+)\s*\(", without_ref)) <= {"function"}
                    if rotating and not ref_sync:
                        self.add("UX-STATE-02", "Rotating credential in an effect dependency array",
                                 "medium", "likely", src=src, index=index, cap=3,
                                 evidence=f"deps include {', '.join(rotating)}",
                                 why="Auth providers mint fresh tokens on tab refocus and refresh. Keyed on the token value, this effect refetches, flashes a spinner, remounts children, or races a stale run that paints the wrong state. Depend on token presence (a boolean) or the user id, and read the current token from a ref. A run-once guard inside would be a false positive; check.")
            for token, inverse, label in subscriptions:
                if re.search(token, body) and not re.search(inverse, body):
                    self.add("UX-STATE-02", f"Effect {label} with no cleanup seen",
                             "medium", "possible", src=src, index=index, cap=3,
                             why="Without the exact inverse in cleanup, navigation stacks duplicate handlers: double toasts, double requests, state updates for a page the user left. Cleanup returned from a helper this scan cannot follow would be a false positive.")

        # The official linter catches the common classes deterministically.
        # Its absence outranks any single effect below it.
        hooks_lint = {"eslint-plugin-react-hooks", "eslint-config-next",
                      "eslint-config-react-app", "eslint-config-airbnb"}
        plugin_missing = "react" in self.deps and not (hooks_lint & set(self.deps))
        if plugin_missing:
            self.add("UX-STATE-02", "React effects with no react-hooks linter in package.json",
                     "medium", "likely", file="package.json", line=1,
                     evidence=(f"{len(effects)} effect call(s) in "
                               f"{len({s.rel for s, _ in effects})} file(s); no eslint-plugin-react-hooks "
                               "or config that bundles it (next, react-app, airbnb)"),
                     why="Dependency arrays are unchecked, so stale closures and derived state in effects ship silently. The official recommended preset (exhaustive-deps, rules-of-hooks, and in current versions set-state-in-effect, usable without React Compiler) in CI is usually the highest-value fix, ahead of refactoring effects or banning them. A monorepo root or shared config outside this package.json would be a false positive; check where lint actually runs, and whether the preset is enabled, not just installed.")

        disables = [(src, m.start()) for src in js for m in re.finditer(
            r"eslint-disable[^\n]*exhaustive-deps", src.text)]
        if disables:
            self.add("UX-STATE-02", "exhaustive-deps disables to inventory, not bugs",
                     "low", "possible", src=disables[0][0], index=disables[0][1],
                     evidence=(f"{len(disables)} disable comment(s) in "
                               f"{len({s.rel for s, _ in disables})} file(s)"
                               + ("; the plugin is not in package.json, so they may be inert" if plugin_missing else "")),
                     why="Measured on a real codebase, deliberate and commented omissions were the norm and none was a proven bug, so this is an inventory: read each once for a stale closure (an id or token the effect reads but never re-runs for), keep the ones with a stated reason.")

        # Same GET endpoint template from 3+ files. Co-rendering is unknown
        # statically, so this stays low/possible and capped: the question
        # it raises is whether siblings request it at once with no cache.
        endpoints = defaultdict(list)
        for src in js:
            if re.search(r"(^|/)pages/api/", src.rel):
                continue
            for m in re.finditer(r"\b(?:fetch|axios\.get)\s*\(\s*([`\"'])((?:\\.|(?!\1).)*?)\1",
                                 src.text, re.S):
                if re.search(r"method\s*:\s*[\"'](POST|PUT|PATCH|DELETE)",
                             src.text[m.end():m.end() + 350], re.I):
                    continue
                url = m.group(2)
                for _ in range(3):
                    url = re.sub(r"\$\{[^{}]*\}", "{}", url)
                url = re.sub(r"^\{\}", "", url.strip())
                if (url.startswith("/") or url.startswith("http")) and len(url) > 3:
                    endpoints[url].append((src, m.start()))
        shared = sorted(((u, h) for u, h in endpoints.items()
                         if len({s.rel for s, _ in h}) >= 3),
                        key=lambda kv: (-len({s.rel for s, _ in kv[1]}), kv[0]))
        for url, hits in shared[:10]:
            files = sorted({s.rel for s, _ in hits})
            self.add("UX-STATE-02", "Same endpoint fetched from 3+ files",
                     "low", "possible", src=hits[0][0], index=hits[0][1],
                     evidence=(f"{snippet(url, 90)} in {len(files)} file(s): "
                               + ", ".join(files[:5])
                               + (f"; {len(shared)} such endpoint(s) in total, top 10 shown" if len(shared) > 10 else "")),
                     why="If two of these mount together, the user pays for duplicate requests and Back shows a spinner again, because raw fetch has no shared cache or dedupe. If they never co-render, this is only a sign the data has no home. Check co-rendering and the network tab; the fix is server data passed down or one query-cache key, not deleting effects. Server-side fetches in the same files are not distinguished here.")

    def check_images(self):
        limit = self.config.get("large_image_kb", DEFAULT_LARGE_IMAGE_KB) * 1024
        for rel, size in self.images:
            if size > limit:
                self.add("UX-PERF-01", "Large image shipped in the repo",
                         "high" if size > 1024 * 1024 else "medium", "confirmed",
                         file=rel, line=1,
                         evidence=f"{size / 1024:.0f} KB (threshold {limit // 1024} KB)",
                         why="File size is a fact; whether it hurts depends on where it loads. A build-time image pipeline may already resize it, so check the served bytes.")


# --------------------------------------------------------------------------
# Reports
# --------------------------------------------------------------------------

def summarize(findings):
    return {
        "total": len(findings),
        "by_severity": dict(Counter(f.severity for f in findings)),
        "by_confidence": dict(Counter(f.confidence for f in findings)),
        "by_principle": dict(sorted(Counter(f.principle for f in findings).items())),
    }


def top_fixes(findings, limit=10):
    """Group by principle + title. Rank by severity and confidence first,
    then breadth, with count capped so 200 small nits cannot outrank a
    data-loss bug."""
    groups = defaultdict(list)
    for f in findings:
        groups[(f.principle, f.title)].append(f)
    ranked = []
    for (principle, title), items in groups.items():
        sev = max(SEVERITY_RANK[i.severity] for i in items)
        conf = max(CONFIDENCE_RANK[i.confidence] for i in items)
        files = len({i.file for i in items})
        score = sev * 10 + conf * 3 + min(files, 12) + min(len(items), 20) / 10
        ranked.append({
            "principle": principle, "title": title,
            "severity": max(items, key=lambda i: SEVERITY_RANK[i.severity]).severity,
            "confidence": max(items, key=lambda i: CONFIDENCE_RANK[i.confidence]).confidence,
            "findings": len(items), "files": files, "score": round(score, 1),
            "example": f"{items[0].file}:{items[0].line}", "fix": FIXES[principle],
        })
    return sorted(ranked, key=lambda r: -r["score"])[:limit]


def render_markdown(result):
    s, out = result["summary"], []
    out.append(f"# UX audit scan: {result['target']}")
    out.append("")
    out.append(f"Scanner {VERSION}, static heuristics only. Stack detected: "
               f"{', '.join(result['stack'])}. Files scanned: {result['files_scanned']} source, "
               f"{result['images_seen']} images. Findings: {s['total']} "
               f"({s['by_severity'].get('high', 0)} high, {s['by_severity'].get('medium', 0)} medium, "
               f"{s['by_severity'].get('low', 0)} low). Confidence: "
               f"{s['by_confidence'].get('confirmed', 0)} confirmed, "
               f"{s['by_confidence'].get('likely', 0)} likely, "
               f"{s['by_confidence'].get('possible', 0)} possible. "
               "Possible means a lead for a human, not a verdict.")
    out.append("")
    out.append("## Counts by principle")
    out.append("")
    out.append("| Principle | Name | Findings |")
    out.append("|---|---|---:|")
    for pid, count in s["by_principle"].items():
        out.append(f"| {pid} | {PRINCIPLES[pid]} | {count} |")
    if not s["by_principle"]:
        out.append("| - | No findings | 0 |")
    out.append("")
    out.append("## Top fixes")
    out.append("")
    out.append("Ranked by severity and confidence first, then breadth (capped, so volume alone cannot win).")
    out.append("")
    for i, fix in enumerate(result["top_fixes"], 1):
        out.append(f"{i}. **[{fix['principle']}] {fix['title']}** "
                   f"({fix['severity']}, {fix['confidence']}, {fix['findings']} finding(s) in {fix['files']} file(s), "
                   f"example `{fix['example']}`). {fix['fix']}")
    out.append("")
    out.append("## Findings")
    by_principle = defaultdict(list)
    for f in result["findings"]:
        by_principle[f["principle"]].append(f)
    for pid in sorted(by_principle):
        out.append("")
        out.append(f"### {pid} {PRINCIPLES[pid]}")
        out.append("")
        for f in by_principle[pid]:
            out.append(f"- **{f['title']}** ({f['severity']}, {f['confidence']}) "
                       f"`{f['file']}:{f['line']}`")
            if f["evidence"]:
                out.append(f"  - Evidence: `{f['evidence'].replace('`', chr(39))}`")
            out.append(f"  - Why: {f['why']}")
            out.append(f"  - Fix: {f['fix']}")
    out.append("")
    out.append("## Manual checks (the scanner cannot know these)")
    out.append("")
    for pid, check in MANUAL_CHECKS:
        out.append(f"- [{pid}] {check}")
    out.append("")
    out.append("## Limitations")
    out.append("")
    out.append("- Source text only: no rendered layout, no runtime data, no network, no real latency, CLS, or LCP.")
    out.append("- Design systems, spread props, parent wrappers, and build-time image pipelines can hide or fix what grep sees.")
    out.append("- Per-file caps keep one noisy file from flooding the report, so counts are floors, not totals.")
    out.append("- Contrast is computed only where both colors are literal hex in reach; alpha, gradients, and images are skipped.")
    out.append("- Absence of a finding is not a pass. Work the manual checks before claiming anything.")
    out.append("")
    return "\n".join(out)


def scan(root):
    root = Path(root).expanduser().resolve()
    if not root.is_dir():
        raise SystemExit(f"error: not a directory: {root}")
    config = load_config(root)
    sources, images = collect(root, config)
    stack, deps = detect_stack(root, sources)
    findings = Scanner(root, sources, images, config, stack, deps).run()
    return {
        "tool": "ux_audit", "version": VERSION, "target": root.name,
        "stack": stack, "files_scanned": len(sources), "images_seen": len(images),
        "summary": summarize(findings), "top_fixes": top_fixes(findings),
        "findings": [asdict(f) for f in findings],
        "manual_checks": [{"principle": p, "check": c} for p, c in MANUAL_CHECKS],
        "principles": PRINCIPLES,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Static UX audit scanner. Heuristics with honest confidence; "
                    "manual checks for what grep cannot know.")
    parser.add_argument("path", help="repo or site directory to scan (read-only)")
    parser.add_argument("--format", choices=("md", "json", "both"), default="both")
    parser.add_argument("--output", metavar="DIR",
                        help="write ux-audit.md / ux-audit.json here (default: print to stdout)")
    parser.add_argument("--fail-on", choices=("high", "medium", "low"),
                        help="exit 1 if any finding is at or above this severity")
    parser.add_argument("--version", action="version", version=VERSION)
    args = parser.parse_args(argv)
    try:
        result = scan(args.path)
    except SystemExit as exc:
        print(exc, file=sys.stderr)
        return 2
    except Exception as exc:  # tool error, not a finding
        print(f"error: scan failed: {exc}", file=sys.stderr)
        return 2

    md = render_markdown(result) if args.format in ("md", "both") else None
    js = json.dumps(result, indent=2) if args.format in ("json", "both") else None
    if args.output:
        out = Path(args.output).expanduser()
        out.mkdir(parents=True, exist_ok=True)
        if md:
            (out / "ux-audit.md").write_text(md, encoding="utf-8")
        if js:
            (out / "ux-audit.json").write_text(js + "\n", encoding="utf-8")
        s = result["summary"]
        print(f"{result['target']}: {s['total']} findings "
              f"({s['by_severity'].get('high', 0)} high, {s['by_severity'].get('medium', 0)} medium, "
              f"{s['by_severity'].get('low', 0)} low) -> {out}")
    else:
        print(md if md else js)
        if md and js and args.format == "both":
            print("\n<!-- JSON omitted on stdout; use --format json or --output DIR -->", file=sys.stderr)
    if args.fail_on and any(SEVERITY_RANK[f["severity"]] >= SEVERITY_RANK[args.fail_on]
                            for f in result["findings"]):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
