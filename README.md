# TrueCostAI (`truecostai.io`)

Live true-cost benchmarks and rework calculators for AI **Script Writing, Video, Audio, and Image** models.

Headline AI pricing assumes first-try perfection. TrueCostAI models and tracks:

```text
True Cost = Sticker Price * Quality Multiplier * Rework Multiplier * Credit Spoilage
```

## Local Usage

```bash
python3 -m truecostai.cli bench          # generate data/latest.json (use --live with API keys)
python3 -m truecostai.cli build          # build static site into dist/
python3 -m unittest discover -s tests -v # run unit tests
```

## Cloudflare Pages Deploy Settings

- **Build command:** `python3 -m truecostai.cli build`
- **Build output directory:** `dist`
- **Root directory:** `/`
