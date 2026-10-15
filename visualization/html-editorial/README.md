# HTML Editorial Trend Visuals

`html-editorial` is an optional visual backend for AI News Digest. It turns the bounded `output/daily-trends.json` contract into a self-contained HTML reading system with three distinct 16:9 editorial frames, PNG screenshots and a contact sheet.

It is not the default backend. Use it when the reader needs to inspect the relationship between a trend, its mechanism and its evidence in a browser, Feishu document or HTMLbox. `imagegen` remains the default image backend; `artist-lottery` remains the museum-grounded art-direction backend; `mck-ppt` remains the consulting-slide backend.

## Render

```bash
python visualization/html-editorial/render_daily_trends.py \
  --trends-json output/daily-trends.json \
  --out-dir output/html-editorial
```

The command writes:

```text
output/html-editorial/index.html
output/html-editorial/trend-1.png
output/html-editorial/trend-2.png
output/html-editorial/trend-3.png
output/html-editorial/contact-sheet.png
output/html-editorial/qa.json
```

PNG screenshots are generated when Google Chrome or Chromium is available. The HTML remains usable without a browser binary. For browser-level checks, open the HTML at desktop and 390px widths and verify that the frames keep a 16:9 ratio, Chinese text is not clipped, and no horizontal overflow appears.

The repeatable DOM and asset check is:

```bash
node visualization/html-editorial/visual_qa.js --dir=output/html-editorial
```

The checker validates the desktop/mobile document, image loading, horizontal overflow, and PNG dimensions. Human review still decides whether the visual mechanism actually explains the trend and whether any decorative element should be deleted.

## Visual contract

The backend reads the latest workspace rules from:

- [`DESIGN_PRINCIPLES.md`](../../DESIGN_PRINCIPLES.md)
- [`daily-imagegen-prompt-architecture.md`](../daily-imagegen-prompt-architecture.md)
- [`artist-lottery/BRAND_VISUAL_CONTRACT.md`](../artist-lottery/BRAND_VISUAL_CONTRACT.md)
- the 2026-10-15 MetaLoop visual pilot's spec/goal: a bounded 16:9 frame, one concrete judgment per screen, 2–3 evidence/mechanism nodes, one limitation or verification question, and a readable text layer below the frame

The rules are:

1. **Judgment before decoration.** Each frame has one disputable trend title, one product or mechanism anchor, a small set of evidence nodes, and an explicit boundary or next observation.
2. **Distinct compositions.** The three frames use different spatial grammars: double-entry boundary, open loop with a verification break, and split task/evidence windows. Do not duplicate one card layout three times.
3. **Evidence stays visible.** The visual layer uses only the bounded trend payload. Full source links and detailed facts remain in the Markdown / Feishu document; the frame must not invent numbers, partnerships or causal claims.
4. **Text is part of the composition.** Titles and labels share the reading path with the mechanism. Do not render a decorative image first and paste a detached title block on top.
5. **Brand and art are separate layers.** Brand controls contrast, grain-like texture, type hierarchy and quiet text zones. An art direction or Lottery mechanism controls spatial relationships and rhythm; it does not replace the brand or the day's evidence.
6. **Mobile is a reading test, not a shrink test.** The 16:9 frame stays stable, while the reading text below remains legible on a narrow viewport. A small screenshot alone does not count as mobile readability.
7. **No false precision.** Heterogeneous metrics are kept in separate windows. A verification break is a meaningful part of the diagram, not a decorative divider.

## Relation to other backends

| Backend | Best for | Output |
| --- | --- | --- |
| `imagegen` | Editorial image + typography with a strong visual subject | Three 16:9 PNGs |
| `artist-lottery` | Art-mechanism-led visual variation with museum provenance | Three 16:9 PNGs + Lottery log |
| `mck-ppt` | Consultant-style decision slides and presentation delivery | PPTX + three PNGs |
| `html-editorial` | Browser / HTMLbox / Feishu screenshot reading with evidence-visible diagrams | HTML + three PNGs + contact sheet |

All backends read the same `daily-trends.json`; none should re-research or rewrite the trend narrative.
