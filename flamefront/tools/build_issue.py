#!/usr/bin/env python3
"""Build one Flame Front issue page and the issue list.

usage (from the site root): python flamefront/tools/build_issue.py flamefront/001
writes flamefront/001/index.html (public page; figure and code embedded, code also
as its own file) and rewrites flamefront/issues.json, which the archive page and
the Apps Script that emails members read.
"""
import base64
import html
import json
import re
import sys
from datetime import date
from pathlib import Path

E = html.escape


def a(url, label):
    return f'<a href="{E(url)}" target="_blank" rel="noopener">{E(label)}</a>'


def build(folder: Path) -> Path:
    d = json.loads((folder / "issue.json").read_text(encoding="utf-8"))
    n = int(d["number"])
    day = date.fromisoformat(d["date"])
    when = day.strftime("%A %-d %B %Y")
    L, C = d["lead"], d["code"]

    code_bytes = (folder / C["file"]).read_bytes()
    code_uri = "data:text/x-python;base64," + base64.b64encode(code_bytes).decode()
    fig_path = folder / C["figure"]
    fig_uri = "data:image/png;base64," + base64.b64encode(fig_path.read_bytes()).decode()

    body = "".join(f"<p>{E(p)}</p>" for p in L["body"])
    lead_src = " · ".join(a(s["url"], s["label"]) for s in L["sources"])
    score = "".join(
        f'<li><b>{E(s["value"])}</b><span>{E(s["label"])}</span></li>' for s in d["scoreboard"])
    stories = "".join(
        f'<article class="story"><span class="kick">{E(s["kicker"])}</span>'
        f'<h3>{E(s["headline"])}</h3><p>{E(s["body"])}</p>'
        f'<p class="src">{a(s["source"]["url"], s["source"]["label"])}</p></article>'
        for s in d["stories"])
    briefs = "".join(
        f'<li>{E(b["text"])} {a(b["url"], "Source")}</li>' for b in d.get("briefs", []))
    pos = "".join(
        f'<tr><td class="lvl">{E(p["level"])}</td><td><b>{E(p["title"])}</b>'
        f'<small>{E(p["host"])} · {E(p["country"])}</small></td>'
        f'<td class="dl">{E(p["deadline"])}</td><td>{a(p["url"], "Advert")}</td></tr>'
        for p in d["positions"])

    page = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>The Flame Front · No. {n} · {E(day.strftime('%-d %B %Y'))}</title>
<link href="https://aayontar.github.io/flamefront/fonts/fonts.css" rel="stylesheet">
<style>
:root{{--red:#d7261e;--ink:#111;--paper:#f6f1e7;--line:#1112;--mute:#5b5750;--sun:#ffd23f}}
*{{box-sizing:border-box}}html{{background:#2a2622}}
body{{margin:0;font:17px/1.5 Newsreader,Georgia,"Times New Roman",serif;color:var(--ink)}}
.sheet{{max-width:1180px;margin:0 auto;background:var(--paper);padding:0 0 28px;box-shadow:0 0 40px #0008}}
h1,h2,h3,.kick,.strip,.mast,.big,.score b,.lvl,.btn,th{{font-family:Archivo,"Arial Narrow",Arial,sans-serif;font-stretch:68%}}
a{{color:var(--red)}}
.strip{{display:flex;justify-content:space-between;gap:12px;flex-wrap:wrap;padding:8px 28px;font-size:14px;font-weight:700;letter-spacing:.08em;text-transform:uppercase;border-bottom:3px solid var(--ink)}}
.mast{{background:var(--red);color:#fff;display:flex;align-items:center;justify-content:space-between;gap:16px;padding:10px 28px 6px}}
.mast h1{{margin:0;font-size:clamp(54px,11vw,138px);line-height:.86;font-weight:900;letter-spacing:-.01em;text-transform:uppercase}}
.mast p{{margin:0;font-size:17px;font-weight:700;text-transform:uppercase;letter-spacing:.06em;text-align:right;max-width:210px;line-height:1.15}}
.grid{{display:grid;grid-template-columns:minmax(0,2fr) minmax(0,1fr);gap:0;border-bottom:3px solid var(--ink)}}
.lead{{padding:22px 28px;border-right:1px solid var(--ink)}}
.kick{{display:inline-block;background:var(--ink);color:#fff;font-weight:800;font-size:15px;letter-spacing:.1em;text-transform:uppercase;padding:3px 9px}}
.lead h2{{font-size:clamp(46px,7.6vw,104px);line-height:.88;margin:12px 0 14px;font-weight:900;text-transform:uppercase;letter-spacing:-.015em}}
.hero{{background:var(--ink);color:#fff;display:flex;align-items:flex-end;gap:18px;padding:18px 22px;margin:0 0 16px}}
.big{{font-size:clamp(90px,16vw,200px);font-weight:900;line-height:.8;color:var(--sun);letter-spacing:-.03em}}
.hero span{{font:700 19px/1.2 Archivo,Arial,sans-serif;text-transform:uppercase;letter-spacing:.04em;max-width:260px}}
.stand{{font-size:22px;line-height:1.3;font-weight:600;margin:0 0 12px}}
.cols{{columns:2 260px;column-gap:26px;column-rule:1px solid var(--line)}}
.cols p{{margin:0 0 10px;text-align:justify;hyphens:auto}}
.src{{font-size:13.5px;color:var(--mute)}}
aside{{padding:22px 22px}}
.score{{background:var(--ink);color:#fff;padding:14px 16px;margin-bottom:18px}}
.score h3{{margin:0 0 8px;font-size:24px;text-transform:uppercase;color:var(--sun);letter-spacing:.04em}}
.score ul{{list-style:none;margin:0;padding:0}}
.score li{{display:grid;grid-template-columns:96px 1fr;gap:10px;align-items:baseline;padding:7px 0;border-top:1px solid #fff3}}
.score b{{font-size:30px;font-weight:900;color:#fff}}
.score span{{font-size:14.5px;line-height:1.3;color:#ddd}}
.story{{border-top:3px solid var(--ink);padding-top:10px;margin-bottom:16px}}
.story h3{{font-size:34px;line-height:.95;margin:8px 0;text-transform:uppercase;font-weight:900}}
.story p{{margin:0 0 6px;font-size:16px}}
.code{{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.05fr);gap:24px;padding:22px 28px;background:#fff;border-bottom:3px solid var(--ink)}}
.code h2{{font-size:clamp(34px,5vw,60px);line-height:.9;margin:8px 0 10px;text-transform:uppercase;font-weight:900}}
.code .kick{{background:var(--red)}}
.code img{{width:100%;height:auto;border:1px solid var(--line)}}
.code pre{{background:#111;color:#f3f3f3;padding:10px 12px;font:14px/1.45 ui-monospace,Consolas,monospace;overflow:auto;margin:10px 0}}
.btn{{display:inline-block;background:var(--red);color:#fff;text-decoration:none;font-weight:900;font-size:22px;text-transform:uppercase;letter-spacing:.05em;padding:10px 18px;margin:4px 0 10px}}
.btn:hover{{background:#a81a14}}
.stamp{{display:inline-block;border:3px solid #1f7a3a;color:#1f7a3a;font:900 16px Archivo,Arial,sans-serif;font-stretch:68%;letter-spacing:.12em;padding:2px 8px;transform:rotate(-3deg);margin-right:8px}}
.result{{font-size:19px;font-weight:600}}
.transfer{{padding:22px 28px}}
.transfer h2{{font-size:clamp(34px,5vw,56px);margin:0 0 4px;text-transform:uppercase;font-weight:900;line-height:.9}}
.transfer table{{width:100%;border-collapse:collapse;font-size:16px}}
.transfer th{{text-align:left;font-size:14px;letter-spacing:.1em;text-transform:uppercase;border-bottom:3px solid var(--ink);padding:6px 8px}}
.transfer td{{border-bottom:1px solid var(--line);padding:9px 8px;vertical-align:top}}
.transfer small{{display:block;color:var(--mute);font-size:14px}}
.lvl{{font-weight:900;font-size:20px;color:var(--red);white-space:nowrap}}
.dl{{font-weight:600;white-space:nowrap}}
.note{{font-size:13.5px;color:var(--mute);margin:8px 0 0}}
.briefs{{padding:0 28px}}.briefs h3{{font-size:24px;text-transform:uppercase;margin:6px 0}}
.briefs ul{{margin:0;padding-left:18px}}
footer p{{margin:0 0 8px}}footer{{padding:16px 28px 0;font-size:13.5px;color:var(--mute);border-top:1px solid var(--line);margin-top:18px}}
.sheet,.sheet *{{overflow-wrap:anywhere}}
@media(max-width:860px){{.grid,.code{{grid-template-columns:minmax(0,1fr)}}.lead{{border-right:0;border-bottom:1px solid var(--ink)}}.cols{{columns:1}}
.strip,.mast,.lead,aside,.code,.transfer,.briefs,footer{{padding-left:16px;padding-right:16px}}
.transfer thead{{display:none}}.transfer tr{{display:block;border-bottom:1px solid var(--line);padding:8px 0}}.transfer td{{display:block;border:0;padding:2px 0}}.dl{{white-space:normal}}
.hero{{flex-wrap:wrap}}}}
@media print{{html{{background:#fff}}.sheet{{box-shadow:none}}}}
</style></head>
<body><div class="sheet">
<div class="strip"><span>No. {n} · {E(when)}</span><span>Fortnightly · Free · Every issue in your inbox</span><span>aayontar.github.io</span></div>
<header class="mast"><h1>The Flame Front</h1><p>What moved in combustion, every 15 days</p></header>

<div class="grid">
 <section class="lead">
  <span class="kick">{E(L["kicker"])}</span>
  <h2>{E(L["headline"])}</h2>
  <div class="hero"><div class="big">{E(L["big"])}</div><span>{E(L["big_caption"])}</span></div>
  <p class="stand">{E(L["standfirst"])}</p>
  <div class="cols">{body}</div>
  <p class="src">Sources: {lead_src}</p>
 </section>
 <aside>
  <div class="score"><h3>Scoreboard</h3><ul>{score}</ul></div>
  {stories}
 </aside>
</div>

<section class="code">
 <div>
  <span class="kick">Code of the fortnight · {E(C["id"])}</span>
  <h2>{E(C["title"])}</h2>
  <p>{E(C["summary"])}</p>
  <p class="result">{E(C["result"])}</p>
  <a class="btn" href="{code_uri}" download="{E(C["file"])}">Download the code</a> <code>{E(C["file"])}</code>
  <pre>{E(C["run"])}</pre>
  <p><span class="stamp">TESTED</span>{E(C["tested"])}</p>
 </div>
 <figure style="margin:0"><img src="{fig_uri}" alt="{E(C["result"])}"><figcaption class="src">Figure made by the script itself.</figcaption></figure>
</section>

<section class="transfer">
 <h2>Transfer window</h2>
 <p class="src" style="margin-top:0">PhD and MSc positions in combustion abroad, collected for this issue.</p>
 <table><thead><tr><th>Level</th><th>Position</th><th>Deadline</th><th></th></tr></thead><tbody>{pos}</tbody></table>
 <p class="note">Always read the original advert before applying: deadlines and conditions can change after this issue goes out.</p>
</section>

{"<section class='briefs'><h3>Briefly</h3><ul>" + briefs + "</ul></section>" if briefs else ""}

<footer><p>The Flame Front · No. {n} · covers {E(d["period"])} · a free, non-commercial letter edited by A. A. Yontar, Tarsus University. Share it freely. Get every issue by email: <a href="https://aayontar.github.io/#join">aayontar.github.io/#join</a> · <a href="https://aayontar.github.io/flamefront/">All issues</a></p>
<p>How this issue is made: news items are short summaries in our own words of the linked sources, which remain the reference; read them for the full story. Figures and code are our own. Company, product and journal names belong to their owners and are used only to report the news; no endorsement is implied. The issue was drafted with the help of an AI assistant and checked and approved by the editor before sending. Spotted an error? Write to alperyontar17@gmail.com and we correct it in the next issue.</p></footer>
</div></body></html>"""

    out = folder / "index.html"
    out.write_text(page, encoding="utf-8")
    check(page, d, out)
    write_list(folder.parent)
    return out


def check(page, d, out):
    errs = []
    for p in d["positions"]:
        if not p["url"].startswith("https://"):
            errs.append("position url not https: " + p["url"])
    if len(d["positions"]) < 2:
        errs.append("fewer than 2 positions")
    if len(page.encode()) > 2_000_000:
        errs.append("page larger than 2 MB")
    if errs:
        raise SystemExit("CHECK FAILED:\n" + "\n".join(errs))
    print(f"built {out} ({len(page.encode()) / 1024:.0f} KB)")


def write_list(root: Path):
    """flamefront/issues.json: newest first; read by the archive page and the Apps Script."""
    site = "https://aayontar.github.io/flamefront/"
    items = []
    for f in sorted(root.glob("[0-9][0-9][0-9]/issue.json"), reverse=True):
        d = json.loads(f.read_text(encoding="utf-8"))
        nnn = f.parent.name
        items.append({
            "number": int(d["number"]), "date": d["date"],
            "headline": d["lead"]["headline"], "kicker": d["lead"]["kicker"],
            "standfirst": d["lead"]["standfirst"],
            "url": site + nnn + "/",
            "code": {"title": d["code"]["title"], "file": d["code"]["file"],
                     "url": site + nnn + "/" + d["code"]["file"], "result": d["code"]["result"]},
            "positions": [{k: p[k] for k in ("level", "title", "host", "country", "deadline", "url")}
                          for p in d["positions"]],
        })
    (root / "issues.json").write_text(json.dumps({"issues": items}, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"wrote {root / 'issues.json'} ({len(items)} issues)")


if __name__ == "__main__":
    build(Path(sys.argv[1]))
