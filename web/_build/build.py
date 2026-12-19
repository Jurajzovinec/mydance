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

VIDEO_BASE = os.environ.get("VIDEO_BASE", "public/video")  # prepne Video/upload_r2.py; alebo ručne, napr. https://video.mydance.sk
MANIFEST = WEB / "public" / "video" / "manifest.json"


def load_videos() -> dict:
    """(id kategórie, názov karty) -> zoznam variácií videí z manifest.json (Video/optimize.py)."""
    if not MANIFEST.exists():
        return {}
    out: dict = {}
    for v in json.loads(MANIFEST.read_text(encoding="utf-8")).get("videos", []):
        sources = []
        if "av1" in v["sources"]:
            sources.append({"src": f'{VIDEO_BASE}/{v["sources"]["av1"]["file"]}', "type": "video/mp4; codecs=av01.0.08M.08"})
        if "h264" in v["sources"]:
            sources.append({"src": f'{VIDEO_BASE}/{v["sources"]["h264"]["file"]}', "type": "video/mp4; codecs=avc1.64001F,mp4a.40.2"})
        key = (v["category"]["id"], v.get("card", v["title"]).casefold())
        out.setdefault(key, []).append({"poster": f'{VIDEO_BASE}/{v["poster"]}', "sources": sources,
                                        "duration": v["duration"], "variation": v.get("variation")})
    return out


VIDEOS = load_videos()

sil_css = "".join(
    f'--sil-{k}:url("data:image/png;base64,{base64.b64encode((CARDS / "silhouettes" / f).read_bytes()).decode()}");'
    for k, f in SIL.items()
)


def esc(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


# --- Vyžrebuj 3 kartičky: zo zaškrtnutých kategórií, zoradené ako set --------------------------
DEFAULT_ON = {"top-rocks", "footwork", "freeze"}  # Akro doma nepôjde - prednastavené vypnuté
deck = [{"name": card["name"], "cat": c["id"], "label": c["label"], "videos": VIDEOS.get((c["id"], card["name"].casefold()), [])}
        for c, card in all_cards]
# Kroky, ktoré sme ešte netrénovali: klik na kartu = toast + výmena za trénovanú kartu z tej istej kategórie
NOT_TRAINED = {
    ("footwork", "12 step"), ("top-rocks", "Shuffle"), ("footwork", "Pretzel"),
    ("footwork", "Vonkajší sweep"), ("footwork", "Vnútorný sweep"),
    ("moves", "Flare"), ("moves", "Windmill"),
    ("freeze", "Chill"), ("freeze", "Elbow freeze"), ("freeze", "Nike freeze"), ("freeze", "Invert"),
}
_card_keys = {(c["id"], card["name"]) for c, card in all_cards}
_unknown = sorted(k for k in NOT_TRAINED if k not in _card_keys)
assert not _unknown, f"NOT_TRAINED obsahuje neznáme karty: {_unknown}"
for d in deck:
    d["trained"] = (d["cat"], d["name"]) not in NOT_TRAINED
WITH_VIDEO = sum(1 for d in deck if d["videos"])
MULTI = sum(1 for d in deck if len(d["videos"]) > 1)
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
        f'<h2 class="h-site">Nevieš, aký set dať<span class="dot">?</span></h2>'
        f'<p class="sub">Tri kartičky z vybraných kategórií — môžu byť aj z tej istej — zoradené ako set: {esc(order_txt)}. Doma napríklad Akro vynechaj.</p>'
        f'<div class="draw__filters" role="group" aria-label="Kategórie, z ktorých žrebovať">{chips}</div>'
        f'<button type="button" class="btn btn--cta draw__btn">Vyžrebuj 3 kartičky</button></div>'
        f'<div class="draw__board" aria-live="polite">{slots}</div></div>'
        '<div class="toast" role="status" aria-live="polite"></div>'
        '<div class="modal" hidden><div class="modal__backdrop" data-close></div>'
        '<div class="modal__box" role="dialog" aria-modal="true" aria-labelledby="modal-title">'
        '<button type="button" class="modal__close" data-close aria-label="Zavrieť">×</button><div class="modal__body"></div></div></div>'
        '</section>'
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
        f'<div class="music__grid"><div><p class="music__label">DJ na tréning</p><ul class="linklist">{rows}</ul></div>'
        f'<div class="song"><p class="music__label">Pieseň na vystúpenie</p><p class="song__title">{esc(SONG["title"])}</p>'
        f'<p class="song__artist">{esc(SONG["artist"])}</p><p class="song__meta">{esc(SONG["meta"])}</p>'
        f'<div class="song__links">{links}</div></div></div></div></section>'
    )


# --- Videa krokov: manifest z Video/optimize.py -> mriežka podľa kategórie -------------------------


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


# --- Tréner: kontakt -------------------------------------------------------------------------
CONTACTS = [
    ("Facebook", "facebook.com/eynzweydry", "https://www.facebook.com/eynzweydry", "Facebook ↗", True),
    ("Instagram", "@jurajzovinec", "https://www.instagram.com/jurajzovinec/", "Instagram ↗", True),
    ("E-mail", "juraj.zovinecc@gmail.com", "mailto:juraj.zovinecc@gmail.com", "Napísať ↗", False),
    ("WhatsApp", "0915 859 604", "https://wa.me/421915859604", "WhatsApp ↗", True),
]


def trainer_html() -> str:
    rows = "".join(
        '<li><a href="{}"{}><b>{}</b><span>{}</span><i>{}</i></a></li>'.format(
            href, ' target="_blank" rel="noopener"' if ext else "", esc(label), esc(note), tag)
        for label, note, href, tag, ext in CONTACTS
    )
    return (
        '<section class="trainer" id="trener"><div class="wrap trainer__grid">'
        '<div><h2 class="h-site">Tréner<span class="dot">.</span></h2>'
        '<ul class="trainer__lines"><li>Napíš mi, čo doplniť</li><li>Pošli video</li><li>Spytaj sa na hocičo</li><li>alebo daj vedieť, čo sme ešte netrénovali</li></ul></div>'
        f'<ul class="linklist">{rows}</ul></div></section>'
    )


# --- spojenie -------------------------------------------------------------------------------------
html = (HERE / "template.html").read_text(encoding="utf-8")
rep = {
    "@@SIL_CSS@@": sil_css,
    "@@PAGES@@": str(pages),
    "@@DRAW@@": draw_html(),
    "@@MUSIC@@": music_html(),
    "@@VIDEOS@@": videos_html(),
    "@@TRAINER@@": trainer_html(),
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
print(f"{WITH_VIDEO}/{len(deck)} kariet má video, {MULTI} s viacerými variáciami ({VIDEO_BASE})")
print(f"Netrénované: {sum(1 for d in deck if not d['trained'])} kariet")
