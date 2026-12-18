#!/usr/bin/env python3
"""web/index.html = template.html + Cards/db.json (názvy, kategórie) + Cards/silhouettes (base64 inline).

Vedľa toho skopíruje Cards/output.pdf -> web/karticky.pdf (ak existuje), nečo tlačidlá „Stiahnuť PDF“ vedú na reálny súbor.

Spusti:  python3 web/_build/build.py
Výstup: web/index.html (samostatný súbor; jediná externá vec sú Google Fonts) + web/karticky.pdf
"""
import base64
import datetime
import json
import math
import os
import pathlib
import shutil

HERE = pathlib.Path(__file__).resolve().parent
WEB = HERE.parent  # ~/Documents/MISC/mydance/web
ROOT = WEB.parent  # ~/Documents/MISC/mydance
CARDS = ROOT / "Cards"
OUT = WEB / "index.html"
PDF_SRC = CARDS / "output.pdf"
PDF_OUT = WEB / "karticky.pdf"

# id kategórie v db.json -> súbor siluety (Cards/silhouettes)
SIL = {"top-rocks": "Toprock.png", "footwork": "Footwork.png", "freeze": "Freeze.png", "moves": "Moves.png"}
PER_PAGE = 9

db = json.loads((CARDS / "db.json").read_text(encoding="utf-8"))
cats = db["categories"]
all_cards = [(c, card) for c in cats for card in c["cards"]]
total = len(all_cards)
pages = math.ceil(total / PER_PAGE)

# Poradie kategórií na webe = poradie setu (Basics.md/PDF si ponecháva svoje)
WEB_ORDER = ["top-rocks", "footwork", "moves", "freeze"]
cat_by_id = {c["id"]: c for c in cats}
cats_web = [cat_by_id[i] for i in WEB_ORDER]

sil_css = "".join(
    f'--sil-{k}:url("data:image/png;base64,{base64.b64encode((CARDS / "silhouettes" / f).read_bytes()).decode()}");'
    for k, f in SIL.items()
)


def esc(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def fcard(name: str, sil: str, color: str) -> str:
    long = " fcard--long" if len(name) > 13 else ""
    return (
        f'<div class="fcard{long}" data-sil="{sil}" data-c="{color}">'
        f'<span class="fcard__sil"></span><span class="fcard__name">{esc(name)}</span></div>'
    )


# --- A4 strana 1 (rovnaké poradie ako Cards/output.pdf) ----------------------------------------
SHEET_P1 = "\n".join(fcard(card["name"], c["id"], c["color"]) for c, card in all_cards[:PER_PAGE])

# --- Vyžrebuj 3 kartičky: zo zaškrtnutých kategórií, zoradené ako set --------------------------
DEFAULT_ON = {"top-rocks", "footwork", "freeze"}  # Akro doma nepôjde - prednastavené vypnuté
deck = [{"name": card["name"], "cat": c["id"], "label": c["label"]} for c, card in all_cards]
DECK_JSON = json.dumps(deck, ensure_ascii=False).replace("</", "<\\/")


def draw_html() -> str:
    chips = "".join(
        f'<button type="button" class="chip{" on" if c["id"] in DEFAULT_ON else ""}" data-cat="{c["id"]}" '
        f'style="--c:var(--{c["color"]})" aria-pressed="{"true" if c["id"] in DEFAULT_ON else "false"}"><i></i>{esc(c["label"])}</button>'
        for c in cats_web
    )
    slots = "".join(
        '<div class="slot"><div class="flip"><div class="face back" aria-hidden="true"></div><div class="face front"></div></div><p class="slot__cat"></p></div>'
        for _ in range(3)
    )
    order_txt = " → ".join(c["label"] for c in cats_web)
    return (
        f'<section class="draw" id="karticky"><div class="wrap draw__grid"><div class="draw__copy">'
        f'<p class="eyebrow">Tréning</p><h2 class="h-site">Nevieš, aký set dať<span class="dot">?</span></h2>'
        f'<p class="sub">Tri kartičky z vybraných kategórií — môžu byť aj z tej istej — zoradené ako set: {esc(order_txt)}. Doma napríklad Akro vynechaj.</p>'
        f'<div class="draw__filters" role="group" aria-label="Kategórie, z ktorých žrebovať">{chips}</div>'
        f'<button type="button" class="btn btn--cta draw__btn">Vyžrebuj 3 kartičky</button></div>'
        f'<div class="draw__board" aria-live="polite">{slots}</div></div></section>'
    )


# --- Hudba: DJ na tréning (SoundCloud) + pieseň na vystúpenie ---------------------------------
DJS = [
    ("Shefak", "Breaks mixy na tréning", "https://soundcloud.com/bboyshfk"),
    ("Edward Goose", "B-boy & b-girl mixy", "https://soundcloud.com/edward-goose"),
    ("DJ Plash", "Poľsko · Red Bull BC One, Paríž 2024", "https://soundcloud.com/plashone"),
    ("Nobunaga", "IBE · World Breaking Classic", "https://soundcloud.com/nobunaga"),
    ("DJ Lean Rock", "Los Angeles · These Are the Breaks!", "https://soundcloud.com/dj-lean-rock"),
]
SONG = {
    "title": "Squeeze Me",
    "artist": "Kraak & Smaak feat. Ben Westbeech",
    "meta": "Plastic People · 2008 · 3:25",
    "links": [
        ("YouTube", "https://www.youtube.com/watch?v=AYeTwfyx0nw"),
        ("Spotify", "https://open.spotify.com/track/1qev18TlW5KOrvlvkhWFF6?si=431bdf8a92c248c9"),
    ],
}


def music_html() -> str:
    rows = "".join(
        f'<li><a href="{u}" target="_blank" rel="noopener"><b>{esc(n)}</b><span>{esc(d)}</span><i>SoundCloud ↗</i></a></li>'
        for n, d, u in DJS
    )
    links = "".join(
        f'<a class="btn btn--ghost" href="{u}" target="_blank" rel="noopener">{esc(t)} ↗</a>' for t, u in SONG["links"]
    )
    return (
        f'<section class="music" id="hudba"><div class="wrap">'
        f'<h2 class="h-site">Hudba<span class="dot">.</span></h2><p class="sub">DJ mixy na tréning a pieseň na vystúpenie.</p>'
        f'<div class="music__grid"><div><p class="music__label">DJ na tréning</p><ul class="dj">{rows}</ul></div>'
        f'<div class="song"><p class="music__label">Pieseň na vystúpenie</p><p class="song__title">{esc(SONG["title"])}</p>'
        f'<p class="song__artist">{esc(SONG["artist"])}</p><p class="song__meta">{esc(SONG["meta"])}</p>'
        f'<div class="song__links">{links}</div></div></div></div></section>'
    )


# --- Videa krokov: manifest z Video/optimize.py -> mriežka podľa kategórie -------------------------
VIDEO_BASE = os.environ.get("VIDEO_BASE", "public/video")  # prepne Video/upload_r2.py; alebo ručne, napr. https://video.mydance.sk
MANIFEST = WEB / "public" / "video" / "manifest.json"


def video_fig(v: dict) -> str:
    srcs = []
    if "av1" in v["sources"]:
        srcs.append(f'<source src="{VIDEO_BASE}/{v["sources"]["av1"]["file"]}" type="video/mp4; codecs=av01.0.08M.08">')
    if "h264" in v["sources"]:
        srcs.append(f'<source src="{VIDEO_BASE}/{v["sources"]["h264"]["file"]}" type="video/mp4; codecs=avc1.64001F,mp4a.40.2">')
    m, s = divmod(int(round(v["duration"])), 60)
    return (
        f'<figure class="vid"><video controls preload="none" playsinline poster="{VIDEO_BASE}/{v["poster"]}">'
        f'{"".join(srcs)}</video>'
        f'<figcaption><b>{esc(v["title"])}</b><span class="cat"><i></i>{esc(v["category"]["label"])}</span></figcaption>'
        f'<span class="dur">{m}:{s:02d}</span></figure>'
    )


def videos_html() -> str:
    head = (
        '<section class="tuts" id="videa"><div class="wrap">'
        '<h2 class="h-site">Videa krokov<span class="dot">.</span>'
    )
    sub = '<p class="sub">Inšpirácia pre vaše domáce tréningy.</p>'
    videos = []
    if MANIFEST.exists():
        videos = json.loads(MANIFEST.read_text(encoding="utf-8")).get("videos", [])
    if not videos:
        return head + '<span class="tag">pripravujeme</span></h2>' + sub + "</div></section>"
    groups: dict[str, list] = {}
    for v in videos:
        groups.setdefault(v["category"]["id"], []).append(v)
    order = [c for c in WEB_ORDER if c in groups] + [c for c in groups if c not in WEB_ORDER]
    parts = []
    for cid in order:
        color = groups[cid][0]["category"]["color"]
        label = next((c["label"] for c in cats if c["id"] == cid), groups[cid][0]["category"]["label"])
        parts.append(
            f'<div class="vid-group" style="--c:var(--{color});--c-x:var(--{color}-x)"><h3><i></i>{esc(label)}</h3>'
            f'<div class="vids">{"".join(video_fig(v) for v in groups[cid])}</div></div>'
        )
    return head + "</h2>" + sub + "".join(parts) + "</div></section>"


# --- spojenie -------------------------------------------------------------------------------------
html = (HERE / "template.html").read_text(encoding="utf-8")
rep = {
    "@@SIL_CSS@@": sil_css,
    "@@TOTAL@@": str(total),
    "@@PAGES@@": str(pages),
    "@@SHEET_P1@@": SHEET_P1,
    "@@DRAW@@": draw_html(),
    "@@MUSIC@@": music_html(),
    "@@VIDEOS@@": videos_html(),
    "@@DECK_JSON@@": DECK_JSON,
    "@@YEAR@@": str(datetime.date.today().year),
}
for k, v in rep.items():
    assert k in html, f"token {k} chýba v šablóne"
    html = html.replace(k, v)
assert "@@" not in html, "ostal nejaký @@token@@"

OUT.write_text(html, encoding="utf-8")
pdf = "ok" if PDF_SRC.exists() else "CHÝBA Cards/output.pdf"
if PDF_SRC.exists():
    shutil.copyfile(PDF_SRC, PDF_OUT)
print(f"{OUT} ({OUT.stat().st_size / 1024:.0f} KB) · karticky.pdf: {pdf}")
print(f"{total} kartičiek, {pages} strán; " + ", ".join(f'{c["label"]}={len(c["cards"])}' for c in cats_web))
