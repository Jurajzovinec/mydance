#!/usr/bin/env python3
"""Video/src/*.mov -> web/public/video/*.{mp4,jpg} + manifest.json (pre sekciu „Videa krokov“ v web/index.html).

Pre každé zdrojové video vytvorí:
  - <slug>.jpg        poster (snímok z ~1 s, polovičný rozmer)
  - <slug>.h264.mp4   H.264  (kompatibilita so všetkým, crf 26)
  - <slug>.av1.mp4    AV1    (najmenšia veľkosť, crf 40) - prehliadač si v <video> vyberie prvý, ktorý podporuje
  - +faststart (streamovanie sa začína pred stiahnutím celého súboru), bez metadát z iPhonu,
    krátka strana max 720 px, dlhá max 1280 px, AAC 96 kb/s

Spusti z koreňa repozitára:
  python3 Video/optimize.py                 # všetko; hotové preskočí, ak je výstup novší než zdroj
  python3 Video/optimize.py --force         # prekódovať všetko
  python3 Video/optimize.py --only 009 010  # len súhry s touto predponou mena
  python3 Video/optimize.py --codec h264    # len H.264 (alebo: av1 | both = prednastavené)

Potom:  python3 web/_build/build.py         # manifest.json -> sekcia Videa krokov
Nástroje: ffmpeg 8.x (libx264, libsvtav1) - brew install ffmpeg
"""
from __future__ import annotations

import argparse
import json
import pathlib
import re
import subprocess
import sys
import time

HERE = pathlib.Path(__file__).resolve().parent          # Video/
ROOT = HERE.parent                                      # ~/Documents/MISC/mydance
SRC = HERE / "src"
OUT = ROOT / "web" / "public" / "video"
MANIFEST = OUT / "manifest.json"
VIDEO_EXTS = {".mov", ".mp4", ".m4v"}

# scale = krátka strana max 720, dlhá max 1280, párne rozmery; funguje pre portrét aj krajinu
SCALE = (
    "scale='if(gt(iw,ih),min(1280,iw),min(720,iw))':'if(gt(iw,ih),min(720,ih),min(1280,ih))':"
    "force_original_aspect_ratio=decrease:force_divisible_by=2"
)
# poster: polovičný rozmer (v mriežke je vidno ~200 px široký), jpg q6 -> ~15 KB
SCALE_POSTER = (
    "scale='if(gt(iw,ih),min(640,iw),min(360,iw))':'if(gt(iw,ih),min(360,ih),min(640,ih))':"
    "force_original_aspect_ratio=decrease:force_divisible_by=2"
)
COMMON = ["-map_metadata", "-1", "-map", "0:v:0", "-map", "0:a:0?", "-c:a", "aac", "-b:a", "96k", "-ac", "2",
          "-pix_fmt", "yuv420p", "-movflags", "+faststart"]
CODECS = {
    "h264": ["-c:v", "libx264", "-preset", "slow", "-crf", "26", "-profile:v", "high"],
    "av1": ["-c:v", "libsvtav1", "-preset", "7", "-crf", "40"],
}

# kategória v mene súboru (NNN-<kategoria>-<prvok>) -> id/farba ako v kartičkách
CATEGORY = {
    "top-rock": ("top-rocks", "Top Rocks", "blue"),
    "top-rocks": ("top-rocks", "Top Rocks", "blue"),
    "footwork": ("footwork", "Footwork", "yellow"),
    "freeze": ("freeze", "Freeze", "green"),
    "akro": ("moves", "Akro", "red"),
    "moves": ("moves", "Akro", "red"),
}
NUMBER = {"one": "1", "two": "2", "three": "3", "four": "4", "six": "6", "twelve": "12", "cc": "CC"}


def run(cmd: list[str]) -> None:
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"{' '.join(cmd)}\n{res.stderr.strip()[-800:]}")


def ffprobe(path: pathlib.Path) -> dict:
    res = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration,size:stream=codec_type,width,height",
         "-of", "json", str(path)], capture_output=True, text=True, check=True)
    data = json.loads(res.stdout)
    video = next((s for s in data.get("streams", []) if s.get("codec_type") == "video"), {})
    return {"duration": float(data["format"]["duration"]), "size": int(data["format"]["size"]),
            "width": video.get("width"), "height": video.get("height")}


def parse_name(stem: str) -> tuple[str, str | None]:
    """'008-footwork-six-step' -> ('6 step', 'footwork'); '014-footwork-octopus' -> ('Octopus', 'footwork')."""
    body = re.sub(r"^\d+-", "", stem)
    # kategória = najdlhší známy prefix pred '-' (greedy regex by si zjedol aj prvú slovo prvku)
    cat_key = next((k for k in sorted(CATEGORY, key=len, reverse=True) if body.startswith(k + "-")), None)
    move = body[len(cat_key) + 1:] if cat_key else body
    words = [NUMBER.get(w, w) for w in move.split("-")]
    title = " ".join(words)
    title = title[0].upper() + title[1:] if title else stem
    return title, cat_key


def newer_than(outputs: list[pathlib.Path], source: pathlib.Path) -> bool:
    return all(o.exists() and o.stat().st_mtime >= source.stat().st_mtime for o in outputs)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--force", action="store_true", help="prekódovať aj už hotové")
    ap.add_argument("--only", nargs="*", default=[], help="len súbory s touto predponou (napr. 009 010)")
    ap.add_argument("--codec", choices=["h264", "av1", "both"], default="both")
    args = ap.parse_args()
    codecs = ["h264", "av1"] if args.codec == "both" else [args.codec]

    sources = sorted(p for p in SRC.iterdir() if p.suffix.lower() in VIDEO_EXTS and not p.name.startswith("."))
    if args.only:
        sources = [p for p in sources if any(p.name.startswith(o) for o in args.only)]
    if not sources:
        print(f"V {SRC} nie sú žiadne videá", file=sys.stderr)
        return 1
    OUT.mkdir(parents=True, exist_ok=True)

    manifest_path = MANIFEST
    old = {"videos": []}
    if manifest_path.exists():
        try:
            old = json.loads(manifest_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            old = {"videos": []}
    old_by_slug = {v["slug"]: v for v in old.get("videos", [])}

    results, t0 = [], time.time()
    for src in sources:
        slug = src.stem
        poster = OUT / f"{slug}.jpg"
        files = {c: OUT / f"{slug}.{c}.mp4" for c in codecs}
        title, cat_key = parse_name(slug)
        cat_id, cat_label, cat_color = CATEGORY.get(cat_key or "", ("other", "Iné", "gray"))

        if not args.force and newer_than([poster, *files.values()], src):
            entry = old_by_slug.get(slug)
            if entry and all(c in entry.get("sources", {}) for c in codecs):
                title, cat_key = parse_name(slug)  # názov/kategória vždy prepočítaj (menná konvencia sa môže zmeniť)
                cat_id, cat_label, cat_color = CATEGORY.get(cat_key or "", ("other", "Iné", "gray"))
                entry.update({"title": title, "category": {"id": cat_id, "label": cat_label, "color": cat_color}})
                results.append(entry)
                print(f"= {slug:40s} preskočené (hotové)")
                continue

        t = time.time()
        src_info = ffprobe(src)
        run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", "1", "-i", str(src), "-vf", SCALE_POSTER,
             "-frames:v", "1", "-q:v", "6", str(poster)])
        sources_out = {}
        for c in codecs:
            out = files[c]
            run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(src), "-vf", SCALE,
                 *CODECS[c], *COMMON, str(out)])
            info = ffprobe(out)
            sources_out[c] = {"file": out.name, "size": info["size"], "width": info["width"], "height": info["height"]}
        first = sources_out[codecs[0]]
        entry = {
            "slug": slug, "title": title,
            "category": {"id": cat_id, "label": cat_label, "color": cat_color},
            "duration": round(src_info["duration"], 2),
            "width": first["width"], "height": first["height"],
            "portrait": first["height"] > first["width"],
            "poster": poster.name, "sources": sources_out, "sourceSize": src_info["size"],
        }
        results.append(entry)
        sizes = "  ".join(f"{c} {sources_out[c]['size'] / 1e6:5.2f} MB" for c in codecs)
        saved = 100 * (1 - min(s["size"] for s in sources_out.values()) / src_info["size"])
        print(f"✓ {slug:40s} {src_info['size'] / 1e6:5.2f} MB -> {sizes}  (-{saved:.0f} %, {time.time() - t:.0f} s)")

    results.sort(key=lambda v: v["slug"])
    manifest_path.write_text(json.dumps({"generated": time.strftime("%Y-%m-%dT%H:%M:%S"), "videos": results},
                                        ensure_ascii=False, indent=1), encoding="utf-8")

    src_total = sum(v["sourceSize"] for v in results)
    for c in codecs:
        tot = sum(v["sources"][c]["size"] for v in results if c in v["sources"])
        print(f"\n{c}: {tot / 1e6:.1f} MB  (zdroj {src_total / 1e6:.1f} MB, -{100 * (1 - tot / src_total):.0f} %)")
    print(f"manifest: {manifest_path}  ({len(results)} videí, {time.time() - t0:.0f} s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
