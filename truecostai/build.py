"""Static site generator for TrueCostAI (truecostai.io)."""

from __future__ import annotations

from html import escape
import itertools
import json
from pathlib import Path
from typing import Dict, List

from .models import CATEGORIES, load_affiliate_urls


CATEGORY_ORDER = ["video", "audio", "script", "image"]


def _fmt_usd(val: float) -> str:
    if val < 1.0:
        return f"${val:.3f}"
    if val < 10.0:
        return f"${val:.2f}"
    return f"${val:,.2f}"


def _cta_url(model: Dict, affiliates: Dict[str, str]) -> str:
    return affiliates.get(str(model["slug"])) or str(model["website"])


def _source_tag(source: str) -> str:
    if source == "live":
        return '<span class="tag tag-live">Live Probed</span>'
    return '<span class="tag tag-model">Published + Rework</span>'


BASE_CSS = """
:root {
  --bg: #ffffff;
  --surface: #f7f7f5;
  --border: #e2e2dd;
  --text: #141413;
  --muted: #5c5c56;
  --accent: #0f4c81;
  --accent-bg: #eef4fa;
  --warn: #9a3412;
  --warn-bg: #fff3eb;
  --ok: #166534;
  --ok-bg: #edf7f0;
  --mono: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
  --sans: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
}
[data-theme="dark"] {
  --bg: #111211;
  --surface: #1a1b19;
  --border: #2c2e2a;
  --text: #f2f2ee;
  --muted: #9e9e96;
  --accent: #6cb2eb;
  --accent-bg: #172636;
  --warn: #fb923c;
  --warn-bg: #2a1a10;
  --ok: #4ade80;
  --ok-bg: #112618;
}
* { box-sizing: border-box; }
html, body {
  margin: 0;
  padding: 0;
  background: var(--bg);
  color: var(--text);
  font-family: var(--sans);
  font-size: 15px;
  line-height: 1.55;
}
a { color: var(--accent); text-decoration: none; }
a:hover { text-decoration: underline; }
.wrap { max-width: 1120px; margin: 0 auto; padding: 0 20px; }
header.site-header {
  border-bottom: 1px solid var(--border);
  background: var(--bg);
  position: sticky;
  top: 0;
  z-index: 10;
}
.header-inner {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  min-height: 58px;
  flex-wrap: wrap;
}
.brand {
  font-weight: 700;
  font-size: 17px;
  letter-spacing: -0.02em;
  color: var(--text);
}
.brand span { color: var(--accent); }
nav.site-nav {
  display: flex;
  align-items: center;
  gap: 16px;
  flex-wrap: wrap;
  font-size: 14px;
}
nav.site-nav a { color: var(--muted); font-weight: 500; }
nav.site-nav a:hover, nav.site-nav a.active { color: var(--text); text-decoration: none; }
.theme-btn {
  border: 1px solid var(--border);
  background: var(--surface);
  color: var(--text);
  padding: 5px 10px;
  font-size: 12px;
  cursor: pointer;
  border-radius: 4px;
}
main { padding: 32px 0 56px; }
h1 {
  font-size: 32px;
  line-height: 1.18;
  letter-spacing: -0.025em;
  margin: 0 0 12px;
}
h2 {
  font-size: 21px;
  line-height: 1.25;
  letter-spacing: -0.015em;
  margin: 36px 0 12px;
}
h3 { font-size: 16px; margin: 20px 0 8px; }
.lede {
  color: var(--muted);
  font-size: 16px;
  max-width: 760px;
  margin: 0 0 24px;
}
.meta-strip {
  display: flex;
  gap: 16px;
  flex-wrap: wrap;
  font-size: 13px;
  color: var(--muted);
  border-top: 1px solid var(--border);
  border-bottom: 1px solid var(--border);
  padding: 10px 0;
  margin-bottom: 28px;
}
.meta-strip strong { color: var(--text); font-family: var(--mono); }
.panel {
  border: 1px solid var(--border);
  background: var(--surface);
  border-radius: 6px;
  padding: 20px;
  margin-bottom: 28px;
}
.preset-row {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
  margin-bottom: 16px;
}
.preset-btn {
  border: 1px solid var(--border);
  background: var(--bg);
  color: var(--text);
  padding: 6px 12px;
  font-size: 13px;
  border-radius: 4px;
  cursor: pointer;
}
.preset-btn.active {
  border-color: var(--accent);
  background: var(--accent-bg);
  color: var(--accent);
  font-weight: 600;
}
.calc-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
  gap: 14px;
  margin-bottom: 18px;
}
.field label {
  display: block;
  font-size: 12px;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.04em;
  color: var(--muted);
  margin-bottom: 6px;
}
.field select, .field input[type="number"], .field input[type="range"] {
  width: 100%;
  padding: 8px 10px;
  border: 1px solid var(--border);
  background: var(--bg);
  color: var(--text);
  border-radius: 4px;
  font-size: 14px;
}
.field input[type="range"] { padding: 4px 0; }
.summary-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
  gap: 12px;
  margin-top: 16px;
}
.stat-box {
  background: var(--bg);
  border: 1px solid var(--border);
  border-radius: 5px;
  padding: 14px;
}
.stat-label {
  font-size: 12px;
  color: var(--muted);
  text-transform: uppercase;
  letter-spacing: 0.04em;
}
.stat-val {
  font-family: var(--mono);
  font-size: 24px;
  font-weight: 700;
  margin-top: 4px;
}
.stat-val.warn { color: var(--warn); }
.stat-sub { font-size: 12px; color: var(--muted); margin-top: 4px; }
.table-wrap { overflow-x: auto; border: 1px solid var(--border); border-radius: 6px; }
table {
  width: 100%;
  border-collapse: collapse;
  font-size: 14px;
  background: var(--bg);
}
th, td {
  padding: 10px 12px;
  text-align: left;
  border-bottom: 1px solid var(--border);
  vertical-align: top;
}
th {
  background: var(--surface);
  font-size: 12px;
  text-transform: uppercase;
  letter-spacing: 0.04em;
  color: var(--muted);
  white-space: nowrap;
}
tr:last-child td { border-bottom: none; }
.num { font-family: var(--mono); text-align: right; white-space: nowrap; }
.tag {
  display: inline-block;
  font-size: 11px;
  font-weight: 600;
  padding: 2px 7px;
  border-radius: 3px;
  white-space: nowrap;
}
.tag-live { background: var(--ok-bg); color: var(--ok); }
.tag-model { background: var(--accent-bg); color: var(--accent); }
.tag-warn { background: var(--warn-bg); color: var(--warn); }
.cta-link {
  display: inline-block;
  font-size: 12px;
  font-weight: 600;
  padding: 4px 9px;
  border: 1px solid var(--border);
  border-radius: 4px;
  color: var(--text);
  white-space: nowrap;
}
.cta-link:hover { border-color: var(--accent); color: var(--accent); text-decoration: none; }
.note-cell { color: var(--muted); font-size: 13px; max-width: 320px; }
.links-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(240px, 1fr));
  gap: 10px;
  margin-top: 12px;
}
.link-card {
  display: block;
  border: 1px solid var(--border);
  background: var(--surface);
  padding: 10px 12px;
  border-radius: 5px;
  font-size: 13px;
  color: var(--text);
}
.link-card:hover { border-color: var(--accent); text-decoration: none; }
footer.site-footer {
  border-top: 1px solid var(--border);
  padding: 24px 0 40px;
  font-size: 13px;
  color: var(--muted);
}
.footer-inner {
  display: flex;
  justify-content: space-between;
  gap: 16px;
  flex-wrap: wrap;
}
"""

THEME_JS = """
(function() {
  var saved = localStorage.getItem('tc_theme');
  if (saved === 'dark') document.documentElement.setAttribute('data-theme', 'dark');
  var btn = document.getElementById('theme-toggle');
  if (!btn) return;
  function sync() {
    var dark = document.documentElement.getAttribute('data-theme') === 'dark';
    btn.textContent = dark ? 'Light' : 'Dark';
  }
  sync();
  btn.addEventListener('click', function() {
    var dark = document.documentElement.getAttribute('data-theme') === 'dark';
    if (dark) {
      document.documentElement.removeAttribute('data-theme');
      localStorage.setItem('tc_theme', 'light');
    } else {
      document.documentElement.setAttribute('data-theme', 'dark');
      localStorage.setItem('tc_theme', 'dark');
    }
    sync();
  });
})();
"""


def _page_shell(
    *,
    title: str,
    description: str,
    canonical_path: str,
    body_html: str,
    active_nav: str = "",
    extra_js: str = "",
    site_url: str = "https://truecostai.io",
) -> str:
    canonical = f"{site_url.rstrip('/')}{canonical_path}"
    nav_items = [
        ("/", "Overview", "home"),
        ("/video/", "Video", "video"),
        ("/audio/", "Audio", "audio"),
        ("/script/", "Script", "script"),
        ("/image/", "Images", "image"),
        ("/methodology/", "Methodology", "methodology"),
    ]
    nav_html = "".join(
        f'<a href="{href}" class="{"active" if key == active_nav else ""}">{label}</a>'
        for href, label, key in nav_items
    )
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{escape(title)}</title>
  <meta name="description" content="{escape(description)}">
  <link rel="canonical" href="{escape(canonical)}">
  <style>{BASE_CSS}</style>
</head>
<body>
  <header class="site-header">
    <div class="wrap header-inner">
      <a class="brand" href="/">TrueCost<span>AI</span></a>
      <nav class="site-nav">
        {nav_html}
        <button id="theme-toggle" class="theme-btn" type="button">Dark</button>
      </nav>
    </div>
  </header>
  <main class="wrap">
    {body_html}
  </main>
  <footer class="site-footer">
    <div class="wrap footer-inner">
      <div>TrueCostAI.io tracks sticker vs. rework-adjusted AI model costs across Script, Video, Audio, and Images.</div>
      <div>
        <a href="/benchmarks.json">benchmarks.json</a> &middot;
        <a href="/llms.txt">llms.txt</a> &middot;
        <a href="/methodology/">Methodology</a> &middot;
        <a href="/sitemap.xml">Sitemap</a>
      </div>
    </div>
  </footer>
  <script>{THEME_JS}{extra_js}</script>
</body>
</html>
"""


def _category_table_html(category: str, models: List[Dict], affiliates: Dict[str, str]) -> str:
    meta = CATEGORIES[category]
    rows = []
    for m in models:
        cta = _cta_url(m, affiliates)
        markup = float(m["hidden_markup_pct"])
        rows.append(
            f"""<tr>
              <td>
                <a href="/models/{escape(str(m['slug']))}/"><strong>{escape(str(m['name']))}</strong></a><br>
                <span style="font-size:12px;color:var(--muted);">{escape(str(m['vendor']))}</span>
              </td>
              <td>{_source_tag(str(m['source']))}</td>
              <td class="num">{_fmt_usd(float(m['sticker_usd']))}</td>
              <td class="num">{float(m['quality_multiplier']):.2f}x</td>
              <td class="num">{float(m['rework_multiplier']):.2f}x</td>
              <td class="num">{float(m['spoilage_multiplier']):.2f}x</td>
              <td class="num"><strong>{_fmt_usd(float(m['effective_unit_usd']))}</strong></td>
              <td class="num"><span class="tag tag-warn">+{markup:.0f}%</span></td>
              <td class="note-cell">{escape(str(m['notes']))}</td>
              <td><a class="cta-link" href="{escape(cta)}" rel="sponsored nofollow noopener" target="_blank">Pricing &rarr;</a></td>
            </tr>"""
        )
    return f"""
    <div class="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Model</th>
            <th>Source</th>
            <th class="num">Sticker / {escape(meta['unit_label'])}</th>
            <th class="num">Quality Mult.</th>
            <th class="num">Rework Mult.</th>
            <th class="num">Credit Spoilage</th>
            <th class="num">True Cost</th>
            <th class="num">Hidden Markup</th>
            <th>Where Rework &amp; Credits Hide</th>
            <th>Link</th>
          </tr>
        </thead>
        <tbody>
          {''.join(rows)}
        </tbody>
      </table>
    </div>
    """


def _render_home(data: Dict, affiliates: Dict[str, str], site_url: str) -> str:
    models: List[Dict] = list(data["models"])
    by_cat: Dict[str, List[Dict]] = {c: [m for m in models if m["category"] == c] for c in CATEGORY_ORDER}

    def _opts(cat: str, default_slug: str) -> str:
        return "".join(
            f'<option value="{escape(str(m["slug"]))}" {"selected" if m["slug"] == default_slug else ""}>{escape(str(m["name"]))} ({_fmt_usd(float(m["effective_unit_usd"]))})</option>'
            for m in by_cat[cat]
        )

    calc_models_json = json.dumps(
        {
            str(m["slug"]): {
                "name": m["name"],
                "category": m["category"],
                "sticker": float(m["sticker_usd"]),
                "quality": float(m["quality_multiplier"]),
                "rework": float(m["rework_multiplier"]),
                "spoilage": float(m["spoilage_multiplier"]),
            }
            for m in models
        }
    )

    sections = []
    for cat in CATEGORY_ORDER:
        meta = CATEGORIES[cat]
        sections.append(
            f"""
            <section id="{cat}">
              <h2>{escape(meta['title'])} <a href="/{cat}/" style="font-size:13px;font-weight:500;margin-left:8px;">Full breakdown &rarr;</a></h2>
              <p class="lede" style="margin-bottom:14px;">{escape(meta['desc'])}</p>
              {_category_table_html(cat, by_cat[cat], affiliates)}
            </section>
            """
        )

    body = f"""
    <h1>The Hidden Cost of AI Rework</h1>
    <p class="lede">
      Headline AI credit tables assume every generation lands on the first try. Real production pipelines do not.
      TrueCostAI compares sticker prices against true working cost after rerolls, 1080p/audio multipliers, hidden thinking tokens, and expiring monthly credit packs across Script Writing, Video, Audio, and Images.
    </p>

    <div class="meta-strip">
      <div>Models tracked: <strong>{data['total_models']}</strong></div>
      <div>Pipeline stages: <strong>Script, Video, Audio, Images</strong></div>
      <div>Updated: <strong>{escape(str(data['tested_date']))}</strong></div>
      <div>Formula: <strong>Sticker &times; Quality &times; Rework &times; Spoilage</strong></div>
    </div>

    <section class="panel" id="calculator">
      <h2 style="margin-top:0;">4-Stage Production Rework Calculator</h2>
      <p style="color:var(--muted);margin:0 0 14px;font-size:14px;">
        Pick your stack and dial your real-world rework rate to see what a finished Short or monthly channel actually costs.
      </p>
      <div class="preset-row">
        <button class="preset-btn active" type="button" data-preset="short60">60s AI Short (1 video)</button>
        <button class="preset-btn" type="button" data-preset="daily30">Daily Shorts Channel (30/mo)</button>
        <button class="preset-btn" type="button" data-preset="long8m">8-Min Long-Form Video</button>
      </div>
      <div class="calc-grid">
        <div class="field">
          <label for="sel-script">1. Script Writing</label>
          <select id="sel-script">{_opts('script', 'gemini-2-5-flash')}</select>
        </div>
        <div class="field">
          <label for="sel-video">2. Video Clips</label>
          <select id="sel-video">{_opts('video', 'kling-2-0')}</select>
        </div>
        <div class="field">
          <label for="sel-audio">3. Audio / Voice</label>
          <select id="sel-audio">{_opts('audio', 'elevenlabs-multilingual')}</select>
        </div>
        <div class="field">
          <label for="sel-image">4. Images / Thumbnails</label>
          <select id="sel-image">{_opts('image', 'runware-flux-schnell')}</select>
        </div>
      </div>
      <div class="calc-grid">
        <div class="field">
          <label for="inp-clips">Usable 10s Video Clips</label>
          <input id="inp-clips" type="number" min="0" max="500" step="1" value="6">
        </div>
        <div class="field">
          <label for="inp-voice">Finished Voiceover (minutes)</label>
          <input id="inp-voice" type="number" min="0" max="1000" step="1" value="1">
        </div>
        <div class="field">
          <label for="inp-images">Usable Images / Stills</label>
          <input id="inp-images" type="number" min="0" max="5000" step="1" value="6">
        </div>
        <div class="field">
          <label for="inp-rework">Rework Scale (<span id="rework-label">1.0x default</span>)</label>
          <input id="inp-rework" type="range" min="0.5" max="2.5" step="0.1" value="1.0">
        </div>
      </div>
      <label style="font-size:13px;color:var(--muted);display:inline-flex;align-items:center;gap:6px;cursor:pointer;">
        <input id="inp-spoilage" type="checkbox" checked>
        Include monthly credit-pack spoilage (unused credits expiring on subscription tiers)
      </label>

      <div class="summary-grid">
        <div class="stat-box">
          <div class="stat-label">Headline Sticker Cost</div>
          <div class="stat-val" id="out-sticker">$0.00</div>
          <div class="stat-sub">Assuming 1-shot perfection</div>
        </div>
        <div class="stat-box">
          <div class="stat-label">True Cost After Rework</div>
          <div class="stat-val" id="out-true">$0.00</div>
          <div class="stat-sub">After multipliers &amp; rerolls</div>
        </div>
        <div class="stat-box">
          <div class="stat-label">Hidden Rework Waste</div>
          <div class="stat-val warn" id="out-waste">$0.00</div>
          <div class="stat-sub" id="out-markup">+0% above sticker</div>
        </div>
        <div class="stat-box">
          <div class="stat-label">Biggest Cost Driver</div>
          <div class="stat-val" id="out-driver" style="font-size:18px;">Video</div>
          <div class="stat-sub" id="out-breakdown"></div>
        </div>
      </div>
    </section>

    {''.join(sections)}
    """

    calc_js = f"""
    (function() {{
      var MODELS = {calc_models_json};
      var PRESETS = {{
        short60: {{ clips: 6, voice: 1, images: 6, tokensM: 0.08 }},
        daily30: {{ clips: 180, voice: 30, images: 180, tokensM: 2.4 }},
        long8m:  {{ clips: 24, voice: 8, images: 20, tokensM: 0.35 }}
      }};
      var currentTokensM = 0.08;

      function fmt(n) {{
        return n < 1 ? '$' + n.toFixed(3) : '$' + n.toFixed(2);
      }}

      function compute() {{
        var s = MODELS[document.getElementById('sel-script').value];
        var v = MODELS[document.getElementById('sel-video').value];
        var a = MODELS[document.getElementById('sel-audio').value];
        var im = MODELS[document.getElementById('sel-image').value];

        var clips = Math.max(0, Number(document.getElementById('inp-clips').value || 0));
        var voiceMins = Math.max(0, Number(document.getElementById('inp-voice').value || 0));
        var images = Math.max(0, Number(document.getElementById('inp-images').value || 0));
        var reworkScale = Number(document.getElementById('inp-rework').value || 1.0);
        var useSpoilage = document.getElementById('inp-spoilage').checked;

        document.getElementById('rework-label').textContent = reworkScale.toFixed(1) + 'x baseline';

        var items = [
          {{ label: 'Script', m: s, qty: currentTokensM }},
          {{ label: 'Video',  m: v, qty: clips }},
          {{ label: 'Audio',  m: a, qty: voiceMins / 10.0 }},
          {{ label: 'Images', m: im, qty: images / 100.0 }}
        ];

        var totalSticker = 0;
        var totalTrue = 0;
        var topLabel = 'Video';
        var topCost = -1;
        var parts = [];

        items.forEach(function(it) {{
          var st = it.m.sticker * it.qty;
          var rw = Math.max(1.0, it.m.rework * reworkScale);
          var sp = useSpoilage ? it.m.spoilage : 1.0;
          var tr = st * it.m.quality * rw * sp;
          totalSticker += st;
          totalTrue += tr;
          if (tr > topCost) {{ topCost = tr; topLabel = it.label; }}
          parts.push(it.label + ': ' + fmt(tr));
        }});

        var waste = Math.max(0, totalTrue - totalSticker);
        var pct = totalSticker > 0 ? ((totalTrue / totalSticker) - 1) * 100 : 0;

        document.getElementById('out-sticker').textContent = fmt(totalSticker);
        document.getElementById('out-true').textContent = fmt(totalTrue);
        document.getElementById('out-waste').textContent = fmt(waste);
        document.getElementById('out-markup').textContent = '+' + pct.toFixed(0) + '% above sticker';
        document.getElementById('out-driver').textContent = topLabel + ' (' + (totalTrue > 0 ? Math.round((topCost / totalTrue) * 100) : 0) + '%)';
        document.getElementById('out-breakdown').textContent = parts.join(' | ');
      }}

      document.querySelectorAll('.preset-btn').forEach(function(btn) {{
        btn.addEventListener('click', function() {{
          document.querySelectorAll('.preset-btn').forEach(function(b) {{ b.classList.remove('active'); }});
          btn.classList.add('active');
          var p = PRESETS[btn.getAttribute('data-preset')];
          if (!p) return;
          document.getElementById('inp-clips').value = p.clips;
          document.getElementById('inp-voice').value = p.voice;
          document.getElementById('inp-images').value = p.images;
          currentTokensM = p.tokensM;
          compute();
        }});
      }});

      ['sel-script', 'sel-video', 'sel-audio', 'sel-image', 'inp-clips', 'inp-voice', 'inp-images', 'inp-rework', 'inp-spoilage'].forEach(function(id) {{
        var el = document.getElementById(id);
        if (el) el.addEventListener('input', compute);
        if (el) el.addEventListener('change', compute);
      }});
      compute();
    }})();
    """

    return _page_shell(
        title="TrueCostAI — True Cost of AI Video, Voice, Script & Image Models After Rework",
        description="Compare sticker prices vs. true cost after rework, credit multipliers, hidden thinking tokens, and expiring credit packs across Gemini, OpenAI, Claude, Runway, Kling, Veo, ElevenLabs, and Runware.",
        canonical_path="/",
        body_html=body,
        active_nav="home",
        extra_js=calc_js,
        site_url=site_url,
    )


def _render_category(cat: str, models: List[Dict], affiliates: Dict[str, str], site_url: str) -> str:
    meta = CATEGORIES[cat]
    vs_links = []
    for a, b in itertools.combinations(sorted(models, key=lambda x: str(x["slug"])), 2):
        slug = f"{a['slug']}-vs-{b['slug']}"
        vs_links.append(
            f'<a class="link-card" href="/vs/{escape(slug)}/">{escape(str(a["name"]))} vs {escape(str(b["name"]))}</a>'
        )
    body = f"""
    <h1>{escape(meta['title'])} — True Cost After Rework</h1>
    <p class="lede">{escape(meta['desc'])}</p>
    {_category_table_html(cat, models, affiliates)}
    <h2>Head-to-Head Comparisons</h2>
    <div class="links-grid">{''.join(vs_links)}</div>
    """
    return _page_shell(
        title=f"{meta['title']} Pricing & Rework Cost — TrueCostAI",
        description=meta["desc"],
        canonical_path=f"/{cat}/",
        body_html=body,
        active_nav=cat,
        site_url=site_url,
    )


def _render_model_page(model: Dict, peers: List[Dict], affiliates: Dict[str, str], site_url: str) -> str:
    cat = str(model["category"])
    meta = CATEGORIES[cat]
    cta = _cta_url(model, affiliates)
    vs_cards = []
    for peer in peers:
        if peer["slug"] == model["slug"]:
            continue
        first, second = sorted([str(model["slug"]), str(peer["slug"])])
        vs_cards.append(
            f'<a class="link-card" href="/vs/{escape(first)}-vs-{escape(second)}/">{escape(str(model["name"]))} vs {escape(str(peer["name"]))}</a>'
        )
    body = f"""
    <p style="font-size:13px;color:var(--muted);margin-bottom:8px;"><a href="/{cat}/">&larr; All {escape(meta['title'])}</a></p>
    <h1>{escape(str(model['name']))} — True Cost Breakdown</h1>
    <p class="lede">{escape(str(model['notes']))}</p>
    <div class="summary-grid" style="margin-bottom:24px;">
      <div class="stat-box">
        <div class="stat-label">Sticker / {escape(meta['unit_label'])}</div>
        <div class="stat-val">{_fmt_usd(float(model['sticker_usd']))}</div>
      </div>
      <div class="stat-box">
        <div class="stat-label">True Cost After Rework</div>
        <div class="stat-val">{_fmt_usd(float(model['effective_unit_usd']))}</div>
      </div>
      <div class="stat-box">
        <div class="stat-label">Hidden Markup</div>
        <div class="stat-val warn">+{float(model['hidden_markup_pct']):.0f}%</div>
      </div>
      <div class="stat-box">
        <div class="stat-label">Billing Model</div>
        <div class="stat-val" style="font-size:16px;">{"PAYG API" if model['api_payg'] else "Credit Sub"}</div>
        <div class="stat-sub">Entry: {_fmt_usd(float(model['entry_plan_usd']))}</div>
      </div>
    </div>
    <div class="panel">
      <h2 style="margin-top:0;">Multiplier Breakdown</h2>
      <p><strong>Quality / Tier Multiplier:</strong> {float(model['quality_multiplier']):.2f}x</p>
      <p><strong>Rework / Reroll Multiplier:</strong> {float(model['rework_multiplier']):.2f}x</p>
      <p><strong>Monthly Credit Spoilage:</strong> {float(model['spoilage_multiplier']):.2f}x</p>
      <p style="margin-bottom:0;">
        <a class="cta-link" href="{escape(cta)}" rel="sponsored nofollow noopener" target="_blank">Check {escape(str(model['name']))} Pricing &rarr;</a>
      </p>
    </div>
    <h2>Compare {escape(str(model['name']))} Against Peers</h2>
    <div class="links-grid">{''.join(vs_cards)}</div>
    """
    return _page_shell(
        title=f"{model['name']} True Cost After Rework — TrueCostAI",
        description=f"{model['name']} sticker price ({_fmt_usd(float(model['sticker_usd']))}) vs. true cost after rework ({_fmt_usd(float(model['effective_unit_usd']))}) per {meta['unit_label']}.",
        canonical_path=f"/models/{model['slug']}/",
        body_html=body,
        active_nav=cat,
        site_url=site_url,
    )


def _render_vs_page(a: Dict, b: Dict, affiliates: Dict[str, str], site_url: str) -> str:
    cat = str(a["category"])
    meta = CATEGORIES[cat]
    winner = a if float(a["effective_unit_usd"]) <= float(b["effective_unit_usd"]) else b
    loser = b if winner is a else a
    savings_pct = (
        ((float(loser["effective_unit_usd"]) - float(winner["effective_unit_usd"])) / float(loser["effective_unit_usd"])) * 100.0
        if float(loser["effective_unit_usd"]) > 0
        else 0.0
    )
    slug = f"{a['slug']}-vs-{b['slug']}"
    body = f"""
    <p style="font-size:13px;color:var(--muted);margin-bottom:8px;"><a href="/{cat}/">&larr; All {escape(meta['title'])}</a></p>
    <h1>{escape(str(a['name']))} vs {escape(str(b['name']))}</h1>
    <p class="lede">
      After rework, quality multipliers, and credit spoilage, <strong>{escape(str(winner['name']))}</strong> is
      <strong>{savings_pct:.0f}% cheaper</strong> per {escape(meta['unit_label'])}
      ({_fmt_usd(float(winner['effective_unit_usd']))} vs {_fmt_usd(float(loser['effective_unit_usd']))}).
    </p>
    <div class="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Metric</th>
            <th class="num">{escape(str(a['name']))}</th>
            <th class="num">{escape(str(b['name']))}</th>
          </tr>
        </thead>
        <tbody>
          <tr><td>Sticker / {escape(meta['unit_label'])}</td><td class="num">{_fmt_usd(float(a['sticker_usd']))}</td><td class="num">{_fmt_usd(float(b['sticker_usd']))}</td></tr>
          <tr><td>Quality / Tier Multiplier</td><td class="num">{float(a['quality_multiplier']):.2f}x</td><td class="num">{float(b['quality_multiplier']):.2f}x</td></tr>
          <tr><td>Rework / Reroll Multiplier</td><td class="num">{float(a['rework_multiplier']):.2f}x</td><td class="num">{float(b['rework_multiplier']):.2f}x</td></tr>
          <tr><td>Monthly Credit Spoilage</td><td class="num">{float(a['spoilage_multiplier']):.2f}x</td><td class="num">{float(b['spoilage_multiplier']):.2f}x</td></tr>
          <tr><td><strong>True Cost After Rework</strong></td><td class="num"><strong>{_fmt_usd(float(a['effective_unit_usd']))}</strong></td><td class="num"><strong>{_fmt_usd(float(b['effective_unit_usd']))}</strong></td></tr>
          <tr><td>Hidden Markup</td><td class="num">+{float(a['hidden_markup_pct']):.0f}%</td><td class="num">+{float(b['hidden_markup_pct']):.0f}%</td></tr>
          <tr><td>Billing Type</td><td class="num">{"PAYG API" if a['api_payg'] else "Credit Sub"}</td><td class="num">{"PAYG API" if b['api_payg'] else "Credit Sub"}</td></tr>
          <tr>
            <td>Pricing Link</td>
            <td class="num"><a class="cta-link" href="{escape(_cta_url(a, affiliates))}" rel="sponsored nofollow noopener" target="_blank">Open &rarr;</a></td>
            <td class="num"><a class="cta-link" href="{escape(_cta_url(b, affiliates))}" rel="sponsored nofollow noopener" target="_blank">Open &rarr;</a></td>
          </tr>
        </tbody>
      </table>
    </div>
    """
    return _page_shell(
        title=f"{a['name']} vs {b['name']} True Cost After Rework — TrueCostAI",
        description=f"Compare {a['name']} ({_fmt_usd(float(a['effective_unit_usd']))}) vs {b['name']} ({_fmt_usd(float(b['effective_unit_usd']))}) per {meta['unit_label']} after rework and credit multipliers.",
        canonical_path=f"/vs/{slug}/",
        body_html=body,
        active_nav=cat,
        site_url=site_url,
    )


def _render_methodology(site_url: str) -> str:
    body = """
    <h1>Methodology: How True Cost After Rework Is Calculated</h1>
    <p class="lede">
      Every model on TrueCostAI is ranked by one transparent formula:
      <strong>True Cost = Sticker Price &times; Quality Multiplier &times; Rework Multiplier &times; Credit Spoilage</strong>.
    </p>
    <div class="panel">
      <h2 style="margin-top:0;">1. Quality &amp; Hidden Token Multiplier</h2>
      <p>Headline pricing almost always quotes the cheapest tier: 480p/5s video previews, Standard voices, or raw non-thinking output tokens. In real production, 1080p/audio video modes and hidden chain-of-thought reasoning tokens multiply per-run burn by 1.2x to 2.4x.</p>
      <h2>2. Rework &amp; Reroll Multiplier</h2>
      <p>Generating AI content for real channels is iterative. Video clips typically require 2.0x to 3.2x attempts to fix motion, physics, or framing; images require 1.6x to 2.4x for hands and text; voiceovers require 1.3x to 1.5x for pacing and pronunciation; scripts require 1.15x to 1.8x for rewrites.</p>
      <h2>3. Monthly Credit Spoilage</h2>
      <p>Pay-as-you-go APIs bill only what you consume (1.0x spoilage). Monthly credit subscriptions reset unused balances every billing cycle, adding an estimated 15% to 30% effective cost penalty for normal creators whose output fluctuates week to week.</p>
    </div>
    """
    return _page_shell(
        title="Methodology — TrueCostAI",
        description="How TrueCostAI computes true AI model cost after quality multipliers, rework rerolls, and monthly credit spoilage.",
        canonical_path="/methodology/",
        body_html=body,
        active_nav="methodology",
        site_url=site_url,
    )


def _render_llms_txt(data: Dict, site_url: str) -> str:
    lines = [
        "# TrueCostAI",
        f"> Live true-cost benchmarks and rework calculators for AI Video, Audio, Script, and Image models ({site_url}).",
        "",
        f"Updated: {data['generated_at']}",
        "Formula: True Cost = Sticker Price * Quality Multiplier * Rework Multiplier * Credit Spoilage",
        "",
        "## Machine-Readable Data",
        f"- Full JSON dataset: {site_url}/benchmarks.json",
        f"- Methodology: {site_url}/methodology/",
        "",
    ]
    for cat in CATEGORY_ORDER:
        meta = CATEGORIES[cat]
        lines.append(f"## {meta['title']} (per {meta['unit_label']})")
        for m in [x for x in data["models"] if x["category"] == cat]:
            lines.append(
                f"- {m['name']} ({m['vendor']}): sticker {_fmt_usd(float(m['sticker_usd']))}, "
                f"true cost {_fmt_usd(float(m['effective_unit_usd']))} (+{float(m['hidden_markup_pct']):.0f}% hidden markup) "
                f"— {site_url}/models/{m['slug']}/"
            )
        lines.append("")
    return "\n".join(lines)


def build_site(*, data: Dict, config_path: Path, out_dir: Path) -> Dict[str, object]:
    cfg = json.loads(config_path.read_text(encoding="utf-8")) if config_path.exists() else {}
    site_url = str(cfg.get("site_url") or "https://truecostai.io").strip().rstrip("/")
    indexnow_key = str(cfg.get("indexnow_key") or "").strip()
    affiliates = load_affiliate_urls(config_path)

    out_dir.mkdir(parents=True, exist_ok=True)
    sitemap_urls: List[str] = []

    def _write(rel: str, content: str, add_sitemap: bool = False) -> None:
        target = out_dir / rel.lstrip("/")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
        if add_sitemap:
            url_path = "/" if rel == "index.html" else "/" + rel.replace("index.html", "")
            sitemap_urls.append(f"{site_url}{url_path}")

    # Homepage & methodology
    _write("index.html", _render_home(data, affiliates, site_url), add_sitemap=True)
    _write("methodology/index.html", _render_methodology(site_url), add_sitemap=True)

    # Categories, models, and alphabetical /vs/ pages
    models: List[Dict] = list(data["models"])
    for cat in CATEGORY_ORDER:
        cat_models = [m for m in models if m["category"] == cat]
        _write(f"{cat}/index.html", _render_category(cat, cat_models, affiliates, site_url), add_sitemap=True)
        for m in cat_models:
            _write(
                f"models/{m['slug']}/index.html",
                _render_model_page(m, cat_models, affiliates, site_url),
                add_sitemap=True,
            )
        for a, b in itertools.combinations(sorted(cat_models, key=lambda x: str(x["slug"])), 2):
            _write(
                f"vs/{a['slug']}-vs-{b['slug']}/index.html",
                _render_vs_page(a, b, affiliates, site_url),
                add_sitemap=True,
            )

    # 404 page
    _write(
        "404.html",
        _page_shell(
            title="404 Not Found — TrueCostAI",
            description="Page not found on TrueCostAI.",
            canonical_path="/404.html",
            body_html='<h1>404 — Page Not Found</h1><p><a href="/">Return to TrueCostAI &rarr;</a></p>',
            site_url=site_url,
        ),
    )

    # Machine-readable endpoints & SEO files
    _write("benchmarks.json", json.dumps(data, indent=2) + "\n")
    _write("llms.txt", _render_llms_txt(data, site_url))
    _write("robots.txt", f"User-agent: *\nAllow: /\n\nSitemap: {site_url}/sitemap.xml\n")

    # Cloudflare Pages _routes.json (avoid burning 100k/day Functions quota on static pages)
    _write(
        "_routes.json",
        json.dumps(
            {
                "version": 1,
                "include": ["/api/*"],
                "exclude": ["/*"],
            },
            indent=2,
        )
        + "\n",
    )

    if indexnow_key:
        _write(f"{indexnow_key}.txt", f"{indexnow_key}\n")

    # Sitemap
    tested_date = str(data.get("tested_date") or "2026-12-20")
    url_entries = "\n".join(
        f"  <url><loc>{escape(u)}</loc><lastmod>{escape(tested_date)}</lastmod></url>"
        for u in sitemap_urls
    )
    sitemap_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        f"{url_entries}\n"
        "</urlset>\n"
    )
    _write("sitemap.xml", sitemap_xml)

    return {"pages": len(sitemap_urls), "out_dir": str(out_dir)}
