"""Stdlib unittest suite for scripts/ux_audit.py.

Run from the repo root:
    python3 -m unittest discover -s tests -v

The core contract: the bad fixture triggers every principle a static scan
can honestly see, and the good fixture, which fixes exactly those things,
stays silent. If a new check breaks the good fixture, the check is probably
wrong, not the fixture.
"""

import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import ux_audit  # noqa: E402

BAD = ROOT / "tests" / "fixtures" / "bad-site"
GOOD = ROOT / "tests" / "fixtures" / "good-site"

# Everything static scanning can see. The rest are manual checks on
# purpose, so they must never appear as scanner findings.
EXPECTED_BAD = {
    "UX-FORM-01", "UX-FORM-02", "UX-FORM-03", "UX-ACT-01", "UX-ACT-02",
    "UX-A11Y-01", "UX-A11Y-02", "UX-A11Y-03", "UX-A11Y-04", "UX-FEED-01",
    "UX-FEED-02", "UX-FEED-03", "UX-FEED-04", "UX-NAV-01", "UX-SEARCH-01",
    "UX-MOB-01", "UX-PERF-01", "UX-TYPE-01", "UX-META-01", "UX-STATE-02",
}

MANUAL_ONLY = {
    "UX-FORM-04", "UX-CONTENT-01", "UX-CONTENT-02",
    "UX-FLOW-01", "UX-STATE-01", "UX-MEASURE-01",
}


class ContrastTests(unittest.TestCase):
    def test_black_on_white_is_21(self):
        self.assertAlmostEqual(ux_audit.contrast_ratio("#000000", "#ffffff"), 21.0, places=2)

    def test_same_color_is_1(self):
        self.assertAlmostEqual(ux_audit.contrast_ratio("#336699", "#369"), 1.0, places=2)

    def test_known_faint_token(self):
        # #8A8F9A on #FBFAF6, hand-checked against the WCAG formula.
        self.assertAlmostEqual(ux_audit.contrast_ratio("#8A8F9A", "#FBFAF6"), 3.10, places=2)

    def test_unparseable_returns_none(self):
        self.assertIsNone(ux_audit.contrast_ratio("var(--ink)", "#fff"))
        self.assertIsNone(ux_audit.contrast_ratio("rgba(0,0,0,.5)", "#fff"))


class ParserTests(unittest.TestCase):
    def test_jsx_tag_with_arrow_function(self):
        text = '<IconButton onClick={() => save(1)} aria-label="Save"><X /></IconButton>'
        tags = list(ux_audit.iter_tags(text, ["IconButton"]))
        self.assertEqual(len(tags), 1)
        self.assertIn('aria-label="Save"', tags[0][2])

    def test_lengths(self):
        self.assertEqual(ux_audit.length_px("12px"), 12)
        self.assertEqual(ux_audit.length_px("1rem"), 16)
        self.assertAlmostEqual(ux_audit.length_px("0.95em", font_px=12), 11.4)
        self.assertIsNone(ux_audit.length_px("100%"))
        self.assertIsNone(ux_audit.length_px("clamp(22px, 3vw, 28px)"))

    def test_button_height_estimate(self):
        # 12px type, line-height 1, 0.95em vertical padding, 1px border:
        # 12 + 22.8 + 2 = about 37px, under 44.
        result = ux_audit.scan(BAD)
        btn = [f for f in result["findings"]
               if f["principle"] == "UX-ACT-02" and ".btn" in f["evidence"]]
        self.assertTrue(btn and "37px" in btn[0]["evidence"], btn)


class EffectParserTests(unittest.TestCase):
    def test_strings_comments_and_templates_do_not_end_a_call(self):
        text = ("useEffect(() => { fetch(`x/${a({b: 1})}`); // ) , ]\n"
                "  const s = \")\"; }, [accessToken, id]);\n"
                "useLayoutEffect(() => { measure(); });")
        effects = list(ux_audit.iter_effects(text))
        self.assertEqual(len(effects), 2)
        self.assertEqual(effects[0][0], "useEffect")
        self.assertIn("accessToken", effects[0][3])
        self.assertIsNone(effects[1][3])  # no dependency array

    def test_bundled_lint_config_counts_as_installed(self):
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp, True)
        (tmp / "package.json").write_text(json.dumps(
            {"dependencies": {"next": "14.0.0", "react": "18.0.0"},
             "devDependencies": {"eslint-config-next": "14.0.0"}}))
        (tmp / "a.js").write_text("useEffect(() => { document.title = 'x'; }, []);\n")
        titles = {f["title"] for f in ux_audit.scan(tmp)["findings"]}
        self.assertNotIn("React effects with no react-hooks linter in package.json", titles)


class FixtureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bad = ux_audit.scan(BAD)
        cls.good = ux_audit.scan(GOOD)

    def test_bad_triggers_every_scannable_principle(self):
        found = {f["principle"] for f in self.bad["findings"]}
        self.assertEqual(EXPECTED_BAD - found, set())

    def test_login_wall_is_never_guessed(self):
        self.assertNotIn("UX-FORM-04", {f["principle"] for f in self.bad["findings"]})
        self.assertIn("UX-FORM-04", {m["principle"] for m in self.bad["manual_checks"]})

    def test_manual_only_principles_are_never_guessed(self):
        found = {f["principle"] for f in self.bad["findings"]}
        self.assertEqual(MANUAL_ONLY & found, set())
        manual = {m["principle"] for m in self.bad["manual_checks"]}
        self.assertEqual(MANUAL_ONLY - manual, set())
        # The share-preview test is manual even though META has static checks.
        self.assertIn("UX-META-01", manual)
        self.assertEqual(len(ux_audit.PRINCIPLES), 26)

    def test_meta_findings_on_bad_fixture(self):
        titles = [f["title"] for f in self.bad["findings"] if f["principle"] == "UX-META-01"]
        self.assertTrue(any(t.startswith("Page missing title") for t in titles), titles)
        self.assertIn("Same literal title on multiple pages", titles)
        self.assertIn("Relative og:image URL", titles)
        self.assertTrue(any("noindex" in t for t in titles), titles)

    def test_effect_findings_on_bad_fixture(self):
        hits = [f for f in self.bad["findings"] if f["principle"] == "UX-STATE-02"]
        titles = {f["title"] for f in hits}
        self.assertEqual(titles, {
            "React effects with no react-hooks linter in package.json",
            "Rotating credential in an effect dependency array",
            "Async effect callback",
            "Effect with no dependency array",
            "Effect adds an event listener with no cleanup seen",
            "Same endpoint fetched from 3+ files",
            "exhaustive-deps disables to inventory, not bugs",
        })
        # Noise we measured and rejected stays out of the scanner.
        self.assertFalse([t for t in titles if "setState" in t or "abort" in t.lower()])
        # Disables and duplicate endpoints are leads, never bugs.
        for f in hits:
            if "inventory" in f["title"] or "Same endpoint" in f["title"]:
                self.assertEqual((f["severity"], f["confidence"]), ("low", "possible"))
        # The manual half (derived state, races, waterfalls) is in the report.
        self.assertIn("UX-STATE-02", {m["principle"] for m in self.bad["manual_checks"]})

    def test_good_effects_are_quiet(self):
        # Ref sync of a token, listener with cleanup, presence boolean,
        # plugin installed: none of it is a finding. Effect count neither.
        self.assertFalse([f for f in self.good["findings"]
                          if f["principle"] == "UX-STATE-02"])

    def test_good_site_is_quiet(self):
        self.assertEqual(self.good["findings"], [])

    def test_findings_carry_location_and_honest_confidence(self):
        for f in self.bad["findings"]:
            self.assertTrue(f["file"] and f["line"] >= 1, f)
            self.assertIn(f["confidence"], ("possible", "likely", "confirmed"))
            self.assertIn(f["severity"], ("low", "medium", "high"))
            self.assertTrue(f["why"] and f["fix"])
        # Grep alone is not confirmation: only computed contrast (and file
        # size, tested below) may claim it.
        confirmed = {f["principle"] for f in self.bad["findings"] if f["confidence"] == "confirmed"}
        self.assertEqual(confirmed, {"UX-A11Y-02"})

    def test_stack_detection(self):
        self.assertIn("Next.js", self.bad["stack"])
        self.assertIn("notistack", self.bad["stack"])

    def test_missing_snackbar_provider_is_high(self):
        hits = [f for f in self.bad["findings"] if "no provider" in f["title"]]
        self.assertEqual(len(hits), 1)
        self.assertEqual(hits[0]["severity"], "high")

    def test_markdown_report_shape(self):
        md = ux_audit.render_markdown(self.bad)
        for section in ("## Counts by principle", "## Top fixes", "## Findings",
                        "## Manual checks", "## Limitations"):
            self.assertIn(section, md)
        self.assertNotIn("\u2014", md)  # no em-dashes in output

    def test_top_fixes_do_not_let_volume_win(self):
        top = self.bad["top_fixes"]
        self.assertTrue(top)
        self.assertEqual(top[0]["severity"], "high")


class RepoBehaviorTests(unittest.TestCase):
    def copy_bad(self):
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp, True)
        site = tmp / "site"
        shutil.copytree(BAD, site)
        return site

    def test_large_image_is_confirmed(self):
        site = self.copy_bad()
        (site / "public").mkdir(exist_ok=True)
        (site / "public" / "hero.png").write_bytes(b"\x89PNG" + b"0" * (600 * 1024))
        hits = [f for f in ux_audit.scan(site)["findings"]
                if f["title"] == "Large image shipped in the repo"]
        self.assertEqual(len(hits), 1)
        self.assertEqual(hits[0]["confidence"], "confirmed")

    def test_ignore_file_and_config_disable(self):
        site = self.copy_bad()
        (site / ".ux-audit-ignore").write_text("src/components/Listing.js\n")
        (site / ".ux-audit.json").write_text(json.dumps({"disable": ["UX-NAV-01"]}))
        findings = ux_audit.scan(site)["findings"]
        self.assertFalse([f for f in findings if f["file"].endswith("Listing.js")])
        self.assertFalse([f for f in findings if f["principle"] == "UX-NAV-01"])

    def test_node_modules_and_tests_are_skipped(self):
        site = self.copy_bad()
        junk = site / "node_modules" / "pkg"
        junk.mkdir(parents=True)
        (junk / "index.js").write_text('window.confirm("x"); <img src="a.png" />')
        findings = ux_audit.scan(site)["findings"]
        self.assertFalse([f for f in findings if "node_modules" in f["file"]])

    def test_plain_html_site(self):
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp, True)
        (tmp / "index.html").write_text(
            '<html><body><img src="a.png"><input name="email" placeholder="Email">'
            "</body></html>")
        result = ux_audit.scan(tmp)
        self.assertIn("Plain HTML/CSS/JS", result["stack"])
        self.assertIn("UX-FORM-03", {f["principle"] for f in result["findings"]})

    def test_global_head_downgrades_to_one_aggregate_lead(self):
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp, True)
        (tmp / "package.json").write_text(json.dumps(
            {"dependencies": {"next": "14.0.0", "react": "18.0.0"}}))
        pages = tmp / "src" / "pages"
        pages.mkdir(parents=True)
        (pages / "_app.js").write_text(
            'import Head from "next/head";\n'
            "export default function App({ Component, pageProps }) {\n"
            "  return (<><Head><title>{pageProps.title}</title>"
            '{(pageProps.openGraphData || []).map((m, i) => <meta key={i} {...m} />)}'
            "</Head><Component {...pageProps} /></>);\n}\n")
        for name in ("index", "about", "events", "apply"):
            (pages / f"{name}.js").write_text(
                f"export default function P() {{ return <main><h1>{name}</h1></main>; }}\n")
        meta = [f for f in ux_audit.scan(tmp)["findings"] if f["principle"] == "UX-META-01"]
        self.assertEqual(len(meta), 1, meta)  # aggregate, not 4 per-page guesses
        self.assertEqual(meta[0]["confidence"], "possible")
        self.assertIn("4 of 4", meta[0]["evidence"])

    def test_shell_noindex_is_high_and_html_pages_are_checked(self):
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp, True)
        (tmp / "package.json").write_text(json.dumps(
            {"dependencies": {"next": "14.0.0", "react": "18.0.0"}}))
        pages = tmp / "src" / "pages"
        pages.mkdir(parents=True)
        (pages / "_document.js").write_text(
            'export default function D() { return <Head>'
            '<meta name="robots" content="noindex" /></Head>; }\n')
        (pages / "index.js").write_text(
            "export default function P() { return <main><h1>Hi</h1></main>; }\n")
        hits = [f for f in ux_audit.scan(tmp)["findings"] if "app shell" in f["title"]]
        self.assertEqual(len(hits), 1)
        self.assertEqual(hits[0]["severity"], "high")

        plain = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, plain, True)
        (plain / "index.html").write_text(
            "<!doctype html><html><head></head><body><h1>Hi</h1></body></html>")
        meta = [f for f in ux_audit.scan(plain)["findings"] if f["principle"] == "UX-META-01"]
        self.assertEqual(len(meta), 1, meta)
        self.assertIn("title", meta[0]["title"])

    def test_cli_exit_codes_and_output(self):
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp, True)
        self.assertEqual(ux_audit.main([str(BAD), "--output", str(tmp)]), 0)
        self.assertTrue((tmp / "ux-audit.md").is_file())
        data = json.loads((tmp / "ux-audit.json").read_text())
        self.assertGreater(data["summary"]["total"], 0)
        self.assertEqual(ux_audit.main([str(BAD), "--format", "json",
                                        "--output", str(tmp), "--fail-on", "high"]), 1)
        self.assertEqual(ux_audit.main([str(GOOD), "--output", str(tmp),
                                        "--fail-on", "low"]), 0)
        self.assertEqual(ux_audit.main([str(tmp / "does-not-exist")]), 2)


if __name__ == "__main__":
    unittest.main()
