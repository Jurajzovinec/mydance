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


PLAY_SVG = ('<svg viewBox="0 0 24 24" aria-hidden="true" width="12" height="12" style="width:12px;height:12px">'
            '<path d="M7 4v16l13-8z" fill="currentColor"/></svg>')


def music_html() -> str:
    rows = "".join(
        f'<li class="dj">'
        f'<div class="dj__row"><div class="dj__text"><b>{esc(n)}</b><span>{esc(d)}</span></div>'
        f'<div class="dj__actions">'
        f'<button type="button" class="dj__play" data-url="{u}" aria-expanded="false" aria-controls="sc-{i}">{PLAY_SVG}<span>Prehrať mixy</span></button>'
        f'<a class="dj__link" href="{u}" target="_blank" rel="noopener">SoundCloud ↗</a></div></div>'
        f'<div class="dj__player" id="sc-{i}" hidden></div></li>'
        for i, (n, d, u) in enumerate(DJS)
    )
    links = "".join(
        f'<a class="btn btn--ghost" href="{u}" target="_blank" rel="noopener">{esc(t)} ↗</a>' for t, u in SONG["links"]
    )
    return (
        f'<section class="music" id="hudba"><div class="wrap">'
        f'<h2 class="h-site">Hudba</h2><p class="sub">DJ mixy na tréning a pieseň na vystúpenie.</p>'
        f'<div class="music__grid"><div><p class="music__label">DJ na tréning</p><ul class="djlist">{rows}</ul>'
        f'<p class="music__note">Prehrávač sa načíta z SoundCloudu až po kliknutí na „Prehrať mixy“.</p></div>'
        f'<div class="song"><p class="music__label">Pieseň na vystúpenie</p><p class="song__title">{esc(SONG["title"])}</p>'
        f'<p class="song__artist">{esc(SONG["artist"])}</p><p class="song__meta">{esc(SONG["meta"])}</p>'
        f'<div class="song__links">{links}</div></div></div></div></section>'
    )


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
        '<h2 class="h-site">Videa krokov'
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
# ikony aplikácií (24x24 glyf, biely vo farebnom kruhu; Facebook/Instagram rovnaké ako vo footri,
# WhatsApp simple-icons, obálka vlastná) + pozadie kruhu --app-bg pre každý riadok
APP_ICONS = {
    "facebook": '<path d="M13.5 21v-7h2.6l.5-3.2h-3.1V8.6c0-.9.4-1.6 1.7-1.6h1.5V4.2c-.3 0-1.3-.1-2.4-.1-2.4 0-4 1.4-4 4.1v2.6H7.5V14h2.8v7h3.2z"/>',
    "instagram": '<path d="M12 2.5c-2.6 0-2.9 0-4 .1-1 0-1.7.2-2.3.4a4.7 4.7 0 0 0-2.7 2.7c-.2.6-.4 1.3-.4 2.3-.1 1.1-.1 1.4-.1 4s0 2.9.1 4c0 1 .2 1.7.4 2.3a4.7 4.7 0 0 0 2.7 2.7c.6.2 1.3.4 2.3.4 1.1.1 1.4.1 4 .1s2.9 0 4-.1c1 0 1.7-.2 2.3-.4a4.7 4.7 0 0 0 2.7-2.7c.2-.6.4-1.3.4-2.3.1-1.1.1-1.4.1-4s0-2.9-.1-4c0-1-.2-1.7-.4-2.3a4.7 4.7 0 0 0-2.7-2.7c-.6-.2-1.3-.4-2.3-.4-1.1-.1-1.4-.1-4-.1zm0 1.8c2.6 0 2.9 0 3.9.1.9 0 1.4.2 1.8.3.4.2.8.4 1.1.7.3.3.5.7.7 1.1.1.4.3.9.3 1.8.1 1 .1 1.3.1 3.9s0 2.9-.1 3.9c0 .9-.2 1.4-.3 1.8a3 3 0 0 1-.7 1.1 3 3 0 0 1-1.1.7c-.4.1-.9.3-1.8.3-1 .1-1.3.1-3.9.1s-2.9 0-3.9-.1c-.9 0-1.4-.2-1.8-.3a3 3 0 0 1-1.1-.7 3 3 0 0 1-.7-1.1c-.1-.4-.3-.9-.3-1.8-.1-1-.1-1.3-.1-3.9s0-2.9.1-3.9c0-.9.2-1.4.3-1.8.2-.4.4-.8.7-1.1.3-.3.7-.5 1.1-.7.4-.1.9-.3 1.8-.3 1-.1 1.3-.1 3.9-.1zm0 3.1a4.6 4.6 0 1 0 0 9.2 4.6 4.6 0 0 0 0-9.2zm0 7.6a3 3 0 1 1 0-6 3 3 0 0 1 0 6zm5.9-7.8a1.1 1.1 0 1 1-2.2 0 1.1 1.1 0 0 1 2.2 0z"/>',
    "mail": '<path d="M2 6a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2v.4l-10 5.6L2 6.4V6Zm0 2.4 10 5.6 10-5.6V18a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V8.4Z"/>',
    "whatsapp": '<path d="M17.472 14.382c-.297-.149-1.758-.867-2.03-.967-.273-.099-.471-.148-.67.15-.197.297-.767.966-.94 1.164-.173.199-.347.223-.644.075-.297-.15-1.255-.463-2.39-1.475-.883-.788-1.48-1.761-1.653-2.059-.173-.297-.018-.458.13-.606.134-.133.298-.347.446-.52.149-.174.198-.298.298-.497.099-.198.05-.371-.025-.52-.075-.149-.669-1.612-.916-2.207-.242-.579-.487-.5-.669-.51-.173-.008-.371-.01-.57-.01-.198 0-.52.074-.792.372-.272.297-1.04 1.016-1.04 2.479 0 1.462 1.065 2.875 1.213 3.074.149.198 2.096 3.2 5.077 4.487.709.306 1.262.489 1.694.625.712.227 1.36.195 1.871.118.571-.085 1.758-.719 2.006-1.413.248-.694.248-1.289.173-1.413-.074-.124-.272-.198-.57-.347m-5.421 7.403h-.004a9.87 9.87 0 01-5.031-1.378l-.361-.214-3.741.982.998-3.648-.235-.374a9.86 9.86 0 01-1.51-5.26c.001-5.45 4.436-9.884 9.888-9.884 2.64 0 5.122 1.03 6.988 2.898a9.825 9.825 0 012.893 6.994c-.003 5.45-4.437 9.884-9.885 9.884m8.413-18.297A11.815 11.815 0 0012.05 0C5.495 0 .16 5.335.157 11.892c0 2.096.547 4.142 1.588 5.945L.057 24l6.305-1.654a11.882 11.882 0 005.683 1.448h.005c6.554 0 11.89-5.335 11.893-11.893a11.821 11.821 0 00-3.48-8.413Z"/>',
}
CONTACTS = [
    ("Facebook", "facebook.com/eynzweydry", "https://www.facebook.com/eynzweydry", "Facebook ↗", True, "facebook", "#1877f2"),
    ("Instagram", "@jurajzovinec", "https://www.instagram.com/jurajzovinec/", "Instagram ↗", True, "instagram", "radial-gradient(circle at 30% 110%, #fdf497 0%, #fd5949 45%, #d6249f 60%, #285aeb 90%)"),
    ("E-mail", "juraj.zovinecc@gmail.com", "mailto:juraj.zovinecc@gmail.com", "Napísať ↗", False, "mail", "#ea4335"),
    ("WhatsApp", "0915 859 604", "https://wa.me/421915859604", "WhatsApp ↗", True, "whatsapp", "#25d366"),
]


def trainer_html() -> str:
    rows = "".join(
        '<li style="--app-bg:{}"><a href="{}"{}><svg class="app" viewBox="0 0 24 24" aria-hidden="true">{}</svg><b>{}</b><span>{}</span><i>{}</i></a></li>'.format(
            bg, href, ' target="_blank" rel="noopener"' if ext else "", APP_ICONS[app], esc(label), esc(note), tag)
        for label, note, href, tag, ext, app, bg in CONTACTS
    )
    return (
        '<section class="trainer" id="trener"><div class="wrap trainer__grid">'
        '<div><h2 class="h-site">Tréner</h2>'
        '<ul class="trainer__lines"><li>Napíš mi, čo doplniť</li><li>Pošli video</li><li>Spytaj sa na hocičo</li><li>alebo daj vedieť, čo sme ešte netrénovali</li></ul></div>'
        f'<ul class="linklist linklist--apps">{rows}</ul></div></section>'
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
