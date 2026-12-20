"""Unit tests for TrueCostAI pricing engine, build output, and IndexNow."""

from __future__ import annotations

import json
from pathlib import Path
import tempfile
import unittest

from truecostai.bench import run_benchmark
from truecostai.build import build_site
from truecostai.indexnow import extract_sitemap_urls, ping_indexnow_from_dist
from truecostai.models import CATEGORIES, MODELS


ROOT = Path(__file__).resolve().parent.parent


class TestTrueCostAI(unittest.TestCase):
    def test_all_categories_have_models(self) -> None:
        for cat in CATEGORIES:
            items = [m for m in MODELS if m.category == cat]
            self.assertGreaterEqual(len(items), 5, f"Expected >=5 models in {cat}")

    def test_true_cost_exceeds_or_equals_sticker(self) -> None:
        for m in MODELS:
            eff = m.effective_unit_usd()
            self.assertGreaterEqual(eff, m.sticker_usd)
            self.assertGreaterEqual(m.hidden_markup_pct(), 0.0)

    def test_build_site_and_seo_artifacts(self) -> None:
        data = run_benchmark(live=False)
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "dist"
            res = build_site(
                data=data,
                config_path=ROOT / "config" / "affiliates.json",
                out_dir=out,
            )
            self.assertGreater(res["pages"], 100)
            self.assertTrue((out / "index.html").exists())
            self.assertTrue((out / "methodology" / "index.html").exists())
            self.assertTrue((out / "video" / "index.html").exists())
            self.assertTrue((out / "audio" / "index.html").exists())
            self.assertTrue((out / "script" / "index.html").exists())
            self.assertTrue((out / "image" / "index.html").exists())
            self.assertTrue((out / "benchmarks.json").exists())
            self.assertTrue((out / "llms.txt").exists())
            self.assertTrue((out / "sitemap.xml").exists())
            self.assertTrue((out / "robots.txt").exists())
            self.assertTrue((out / "404.html").exists())
            self.assertTrue((out / "_routes.json").exists())

            routes = json.loads((out / "_routes.json").read_text(encoding="utf-8"))
            self.assertEqual(routes["include"], ["/api/*"])

            urls = extract_sitemap_urls(out / "sitemap.xml")
            self.assertEqual(len(urls), res["pages"])
            self.assertTrue(all(u.startswith("https://truecostai.io/") for u in urls))

            idx = ping_indexnow_from_dist(
                config_path=ROOT / "config" / "affiliates.json",
                sitemap_path=out / "sitemap.xml",
                dry_run=True,
            )
            self.assertTrue(idx["dry_run"])
            self.assertEqual(idx["count"], len(urls))


if __name__ == "__main__":
    unittest.main()
