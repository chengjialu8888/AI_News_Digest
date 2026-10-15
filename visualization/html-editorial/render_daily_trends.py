#!/usr/bin/env python3
"""Render Goal 9 trend data as an optional three-screen editorial HTML asset.

The renderer is deliberately data-first: it reads the bounded ``daily-trends.json``
contract and never re-researches the report.  It produces a self-contained HTML
preview and, when Google Chrome is available, 16:9 PNG screenshots.
"""

from __future__ import annotations

import argparse
import html
import json
import shutil
import subprocess
from pathlib import Path
from urllib.parse import quote


CHROME_CANDIDATES = (
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Google Chrome Canary.app/Contents/MacOS/Google Chrome Canary",
    "/usr/bin/google-chrome",
    "/usr/bin/chromium",
)


def compact(value: object, limit: int, fallback: str = "") -> str:
    text = " ".join(str(value or fallback).split())
    if len(text) <= limit:
        return text
    return text[: limit - 1].rstrip("，。；、:： ") + "…"


def trend_value(trend: dict, *keys: str, fallback: str = "") -> str:
    for key in keys:
        value = trend.get(key)
        if value:
            return str(value)
    return fallback


def evidence_text(trend: dict) -> str:
    evidence = trend.get("evidence") or []
    labels = []
    for item in evidence[:3]:
        if isinstance(item, dict):
            labels.append(compact(item.get("title") or item.get("source"), 54))
        else:
            labels.append(compact(item, 54))
    return "；".join(label for label in labels if label)


def normalize_trends(payload: dict) -> list[dict]:
    """Accept the current Goal 9 schema and the previous visual-spec shape."""
    trends = payload.get("trends")
    if isinstance(trends, list) and trends:
        return trends[:3]
    legacy = payload.get("images")
    if isinstance(legacy, list):
        normalized = []
        for item in legacy[:3]:
            normalized.append(
                {
                    "title": " ".join(str(item.get("short_title") or item.get("aria_label") or "趋势").split()),
                    "core": item.get("anchor") or item.get("motif") or "待补充趋势判断",
                    "critical": item.get("boundary") or item.get("source_critical") or "保留事实边界，区分发布热闹与结构变化。",
                    "next_watch": item.get("source_critical") or "观察下一步是否出现可验证的采用、价格或迁移信号。",
                    "variable": "编辑机制",
                    "evidence": [{"title": title} for title in item.get("source_title", "").split("；") if title],
                }
            )
        return normalized
    return []


def safe(value: object) -> str:
    return html.escape(str(value or ""), quote=True)


def make_node(title: str, body: str, class_name: str) -> str:
    return (
        f'<div class="node {class_name}"><strong>{safe(title)}</strong>'
        f'<span>{safe(compact(body, 148))}</span></div>'
    )


def make_frame(trend: dict, index: int) -> str:
    title = compact(trend_value(trend, "title", "headline", fallback=f"趋势 {index}"), 54)
    core = trend_value(trend, "core", "desc", "summary", fallback="待补充趋势判断")
    critical = trend_value(trend, "critical", "judgment", fallback="保留事实边界，区分发布热闹与结构变化。")
    next_watch = trend_value(trend, "next_watch", "watch", fallback="观察下一步是否出现可验证的采用、价格或迁移信号。")
    variable = trend_value(trend, "variable", fallback="结构变量")
    evidence = evidence_text(trend) or "保留日报正文中的原始来源"
    signal = trend_value(trend, "signal", fallback="●")

    if index == 1:
        content = f"""
          <div class="route route-a"></div><div class="route route-b"></div><div class="boundary"></div>
          {make_node("核心机制", core, "gate-a")}
          {make_node("验证边界", critical, "gate-b")}
          <div class="node limit"><strong>下一步看什么</strong><span>{safe(compact(next_watch, 138))}</span></div>
        """
    elif index == 2:
        content = f"""
          <div class="lane lane-a"></div><div class="lane lane-b"></div><div class="approval"></div>
          {make_node("信号进入路径", core, "a1")}
          {make_node("结构变量", f"{variable}：{critical}", "a2")}
          {make_node("证据节点", evidence, "b1")}
          {make_node("验证断点", next_watch, "b2")}
          <div class="node limit"><span class="tag">限制</span><span>{safe(compact(critical, 168))}</span></div>
        """
    else:
        content = f"""
          <div class="window w1"><h3>发生了什么</h3><p>{safe(compact(core, 176))}</p></div>
          <div class="window w2"><h3>为什么重要</h3><p>{safe(compact(critical, 176))}</p></div>
          <div class="price"><div class="tag">证据窗口</div>
            <div class="row"><span>结构变量</span><strong>{safe(compact(variable, 18))}</strong></div>
            <div class="row"><span>来源线索</span><strong>{safe(compact(evidence, 38))}</strong></div>
            <p class="small">不把异质口径合并成一个漂亮但不存在的排名。</p>
          </div>
          <div class="node limit"><strong>下周观察</strong><span>{safe(compact(next_watch, 150))}</span></div>
        """

    return f"""
      <article class="panel" data-shot="{index}">
        <section class="frame s{index}" aria-label="{safe(title)}">
          <div class="screen-label">Trend {index:02d} / editorial reading</div>
          <div class="signal">{safe(signal)} <span>{safe(variable)}</span></div>
          <h2>{safe(title)}</h2>
          {content}
          <div class="source"><span>证据：{safe(compact(evidence, 112))}</span><span>边界：{safe(compact(critical, 90))}</span></div>
        </section>
        <div class="reading"><h3>阅读文本</h3><p>{safe(compact(core, 280))} {safe(compact(critical, 180))}</p></div>
      </article>
    """


def build_html(payload: dict) -> str:
    trends = normalize_trends(payload)
    while len(trends) < 3:
        trends.append({"title": f"趋势 {len(trends) + 1}", "core": "待补充"})
    date = safe(payload.get("date", ""))
    title = safe(payload.get("title", "AI 日报每日关键趋势"))
    frames = "\n".join(make_frame(trend, index) for index, trend in enumerate(trends, 1))
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<style>
:root {{ --ink:#f2eee4; --muted:rgba(242,238,228,.70); --paper:#11100e; --red:#f05a4f; --blue:#4d86ff; --yellow:#e7bd51; --green:#5fcf91; --violet:#9b78e8; --line:rgba(242,238,228,.36); --font:Inter,ui-sans-serif,system-ui,-apple-system,BlinkMacSystemFont,"PingFang SC","Noto Sans CJK SC","Microsoft YaHei",sans-serif; }}
*{{box-sizing:border-box}} html,body{{margin:0;background:#090807;color:var(--ink);font-family:var(--font);font-weight:400}} body{{overflow-x:hidden}} a{{color:inherit}} .page{{width:min(100%,1800px);margin:0 auto;padding:28px 42px 58px}} .mast{{display:grid;grid-template-columns:1fr auto;gap:20px;align-items:end;margin-bottom:24px;border-bottom:1px solid var(--line);padding-bottom:14px}} .mast h1{{margin:0;font-size:64px;line-height:.96;font-weight:500;letter-spacing:-.04em}} .mast h1 span{{font-size:28px;letter-spacing:.02em}} .mast p{{margin:0;max-width:460px;color:var(--muted);font-size:14px;line-height:1.5}} .deck{{display:grid;gap:30px}} .frame{{position:relative;aspect-ratio:16/9;width:100%;overflow:hidden;background:#15120f;border:1px solid rgba(242,238,228,.44);isolation:isolate}} .frame::before{{content:"";position:absolute;inset:0;z-index:-1;opacity:.20;background-image:linear-gradient(90deg,rgba(255,255,255,.22) 1px,transparent 1px),linear-gradient(rgba(255,255,255,.16) 1px,transparent 1px);background-size:52px 52px}} .frame::after{{content:"";pointer-events:none;position:absolute;inset:0;opacity:.16;background-image:repeating-linear-gradient(0deg,rgba(255,255,255,.12) 0 1px,transparent 1px 5px);mix-blend-mode:screen}} .screen-label{{position:absolute;top:3.5%;left:3.6%;font-size:13px;letter-spacing:.12em;color:var(--muted);text-transform:uppercase}} .signal{{position:absolute;right:3.6%;top:3.5%;font-size:13px;color:var(--muted);letter-spacing:.06em}} .signal span{{margin-left:7px}} h2{{position:absolute;margin:0;top:10%;left:3.6%;width:64%;font-size:70px;line-height:1.02;letter-spacing:-.045em;font-weight:500}} .node,.window,.price{{position:absolute;border:1px solid rgba(242,238,228,.64);padding:1.1% 1.25%;background:rgba(12,10,8,.68)}} .node strong,.window h3{{display:block;margin:0 0 .45em;font-size:18px;font-weight:500}} .node span,.window p{{display:block;margin:0;color:var(--muted);font-size:14px;line-height:1.38}} .source{{position:absolute;left:3.6%;right:3.6%;bottom:3.2%;display:flex;justify-content:space-between;gap:18px;border-top:1px solid rgba(242,238,228,.27);padding-top:.7%;color:rgba(242,238,228,.70);font-size:12px;line-height:1.35}} .route,.lane{{position:absolute;height:2px;transform-origin:left center;background:rgba(242,238,228,.76)}} .boundary{{position:absolute;left:43%;top:18%;width:15%;height:61%;border-left:3px solid var(--red);border-right:3px solid var(--green)}} .boundary::before{{content:"入口边界";position:absolute;top:42%;left:-65%;width:230%;text-align:center;transform:rotate(-90deg);color:var(--muted);font-size:14px;letter-spacing:.10em}} #unused{{display:none}} .s1{{background:#17120f}} .s1 h2{{width:58%}} .s1 .route-a{{left:10%;top:47%;width:25%;background:var(--blue);transform:rotate(-8deg)}} .s1 .route-b{{left:61%;top:68%;width:25%;background:var(--yellow);transform:rotate(-12deg)}} .s1 .gate-a{{left:7%;top:48%;width:28%;border-color:var(--blue)}} .s1 .gate-b{{right:7%;top:54%;width:30%;border-color:var(--yellow)}} .s1 .limit{{right:7%;top:20%;width:29%;border-color:var(--red)}} .s2{{background:#12131a}} .s2 h2{{width:73%}} .s2 .lane-a{{left:8%;top:40%;width:36%;background:var(--violet)}} .s2 .lane-b{{right:8%;top:40%;width:36%;background:var(--yellow)}} .s2 .a1{{left:8%;top:44%;width:18%;border-color:var(--violet)}} .s2 .a2{{left:29%;top:52%;width:18%;border-color:var(--violet)}} .s2 .b1{{right:29%;top:44%;width:18%;border-color:var(--yellow)}} .s2 .b2{{right:8%;top:52%;width:18%;border-color:var(--yellow)}} .approval{{position:absolute;left:46.5%;top:36%;width:7%;height:31%;border:3px solid var(--red);background:repeating-linear-gradient(-45deg,rgba(240,90,79,.40) 0 8px,transparent 8px 16px)}} .approval::after{{content:"验证断点";position:absolute;top:104%;left:-40%;width:180%;text-align:center;color:var(--red);font-size:14px}} .s2 .limit{{left:9%;top:75%;width:82%;border-color:var(--red)}} .tag{{display:inline-block;border:1px solid currentColor;padding:3px 7px;border-radius:999px;font-size:12px;letter-spacing:.08em}} .s3{{background:#101614}} .s3 h2{{width:68%}} .window{{top:39%;width:28%;height:30%;padding:1.2%}} .window h3{{font-size:20px}} .w1{{left:6%;border-color:var(--blue)}} .w2{{left:38%;border-color:var(--green)}} .price{{right:5%;top:25%;width:24%;height:49%;border:2px solid var(--yellow);padding:1.2%;background:rgba(231,189,81,.08)}} .price .row{{display:grid;grid-template-columns:1fr auto;gap:8px;border-bottom:1px solid rgba(242,238,228,.28);padding:9px 0;font-size:14px}} .price strong{{color:var(--yellow);font-weight:500}} .small{{color:var(--muted);font-size:12px;line-height:1.4}} .s3 .limit{{left:6%;top:74%;width:62%;border-color:var(--red)}} .reading{{display:grid;grid-template-columns:minmax(180px,.35fr) 1fr;gap:18px;margin-top:10px;padding-top:14px;border-top:1px solid rgba(242,238,228,.22);color:var(--muted)}} .reading h3{{margin:0;font-size:16px;font-weight:500;color:var(--ink)}} .reading p{{margin:0;font-size:15px;line-height:1.62}} .contact .page{{max-width:none;padding:18px}} .contact .mast,.contact .reading{{display:none}} .contact .deck{{grid-template-columns:repeat(3,1fr);gap:14px}} .contact .frame{{box-shadow:none}} .shot .page{{max-width:none;padding:0}} .shot .mast,.shot .reading{{display:none}} .shot .deck{{display:block}} .shot .panel{{display:none}} .shot .panel.active{{display:block}} .shot .frame{{width:100vw;height:100vh;aspect-ratio:auto;border:0}}
@media(max-width:700px){{.page{{padding:16px 12px 40px}}.mast{{grid-template-columns:1fr;gap:10px}}.mast h1{{font-size:30px}}.deck{{gap:30px}}h2{{top:9%;left:4%;width:80%;font-size:24px}}.screen-label,.signal,.source{{font-size:8px}}.node strong,.window h3{{font-size:10px}}.node span,.window p,.small{{font-size:8px}}.node{{padding:2.2%}}.reading{{grid-template-columns:1fr;gap:8px}}.reading p{{font-size:15px;line-height:1.7}}.s1 .gate-a,.s1 .gate-b,.s2 .a1,.s2 .a2,.s2 .b1,.s2 .b2{{width:29%}}.s1 .limit,.s2 .limit,.s3 .limit{{width:42%}}.s3 .window{{height:29%}}.s3 .price{{width:28%;font-size:8px}}.price .row{{font-size:8px;padding:5px 0}}.tag{{font-size:8px}}}}
</style>
</head>
<body>
<main class="page">
  <header class="mast"><h1>{title}<br><span>{date}</span></h1><p>可选 HTML 编辑可视化：三屏 16:9、一个判断一个画面、证据边界留在画面内，完整来源与事实细节回到日报正文。</p></header>
  <section class="deck">{frames}</section>
</main>
<script>
(function () {{
  const params = new URLSearchParams(location.search);
  const shot = params.get('shot');
  if (params.get('contact') === '1') document.body.classList.add('contact');
  if (shot) {{ document.body.classList.add('shot'); document.querySelectorAll('.panel').forEach(p => p.classList.toggle('active', p.dataset.shot === shot)); }}
  if (params.get('qa') === '1') {{
    const visible = el => {{ const style = getComputedStyle(el); const r = el.getBoundingClientRect(); return style.display !== 'none' && style.visibility !== 'hidden' && r.width > 0 && r.height > 0; }};
    const frames = [...document.querySelectorAll('.frame')].filter(visible).map(f => {{ const r = f.getBoundingClientRect(); return {{ width: Math.round(r.width), height: Math.round(r.height), ratio: +(r.width / r.height).toFixed(4) }}; }});
    const qa = {{ viewport: {{ width: innerWidth, height: innerHeight }}, scrollWidth: document.documentElement.scrollWidth, clientWidth: document.documentElement.clientWidth, horizontalOverflow: document.documentElement.scrollWidth > document.documentElement.clientWidth + 1, imagesComplete: [...document.images].every(img => img.complete && img.naturalWidth !== 0), frameCount: frames.length, frameRatios: frames, activeShot: shot || null }};
    const pre = document.createElement('pre'); pre.id = 'qa-output'; pre.textContent = JSON.stringify(qa); document.body.appendChild(pre);
  }}
}})();
</script>
</body>
</html>
"""


def find_chrome() -> str | None:
    for candidate in CHROME_CANDIDATES:
        if Path(candidate).exists():
            return candidate
    return shutil.which("google-chrome") or shutil.which("chromium")


def screenshot(chrome: str, html_path: Path, output: Path, width: int, height: int, query: str) -> None:
    url = f"file://{quote(str(html_path.resolve()))}{query}"
    subprocess.run(
        [chrome, "--headless=new", "--no-first-run", "--disable-gpu", "--hide-scrollbars", f"--window-size={width},{height}", f"--screenshot={output}", url],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )


def png_size(path: Path) -> dict:
    if not path.exists():
        return {"file": path.name, "exists": False}
    data = path.read_bytes()
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        return {"file": path.name, "exists": True, "valid_png": False}
    return {"file": path.name, "exists": True, "valid_png": True, "width": int.from_bytes(data[16:20], "big"), "height": int.from_bytes(data[20:24], "big")}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--trends-json", required=True, type=Path)
    parser.add_argument("--out-dir", required=True, type=Path)
    args = parser.parse_args()
    payload = json.loads(args.trends_json.read_text(encoding="utf-8"))
    args.out_dir.mkdir(parents=True, exist_ok=True)
    html_path = args.out_dir / "index.html"
    html_path.write_text(build_html(payload), encoding="utf-8")

    chrome = find_chrome()
    rendered = False
    if chrome:
        for index in range(1, 4):
            screenshot(chrome, html_path, args.out_dir / f"trend-{index}.png", 1600, 900, f"?shot={index}")
        screenshot(chrome, html_path, args.out_dir / "contact-sheet.png", 1920, 660, "?contact=1")
        rendered = True

    pngs = [png_size(args.out_dir / f"trend-{index}.png") for index in range(1, 4)]
    pngs.append(png_size(args.out_dir / "contact-sheet.png"))
    qa = {
        "renderer": "html-editorial",
        "renderer_version": "2026-10-15",
        "source": str(args.trends_json),
        "html": str(html_path),
        "chrome_screenshots": rendered,
        "pngs": pngs,
        "trend_pngs_16x9": all(p.get("width", 0) * 9 == p.get("height", 0) * 16 for p in pngs[:3]),
        "dom_qa": "run visualization/html-editorial/visual_qa.js after rendering",
        "result": "rendered" if rendered else "html-only",
    }
    (args.out_dir / "qa.json").write_text(json.dumps(qa, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(qa, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
