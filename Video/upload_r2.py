#!/usr/bin/env python3
"""Nahra web/public/video/*.{mp4,jpg} do Cloudflare R2 (S3-kompatibilné API cez aws cli)
a prebuilduje web/index.html s odkazmi na R2.

Credentials daj do ~/Documents/MISC/mydance/.env (je v .gitignore) - NIE do chatu:
  R2_ACCOUNT_ID=<Account ID z Cloudflare dashboardu>
  R2_ACCESS_KEY_ID=<Access Key ID z R2 API tokenu>
  R2_SECRET_ACCESS_KEY=<Secret Access Key>
  R2_BUCKET=<meno bucketu>
  R2_PUBLIC_BASE=https://video.mydance.sk      # vlastná doména bucketu; alebo https://pub-xxxx.r2.dev (len na testy, rate-limited)

Token: Cloudflare dashboard -> R2 -> Manage R2 API Tokens -> Create API Token -> Object Read & Write,
       scoped na konkrétny bucket. Vlastnú doménu pripojíš v buckete -> Settings -> Public access
       (musí byť zóna v tom istom Cloudflare účte).

Spusti z koreňa repozitára:
  python3 Video/upload_r2.py --dry-run           # len vypíše príkazy, nič nepotrebuje
  python3 Video/upload_r2.py                     # nahra (Content-Type + Cache-Control) a prebuilduje web/index.html
  python3 Video/upload_r2.py --no-build          # len upload
  python3 Video/upload_r2.py --build-only        # len prebuildovať web s R2_PUBLIC_BASE (po zmene na vlastnú doménu)
  python3 Video/upload_r2.py --cors --origin https://mydance.sk   # CORS pre budúci hls.js / fetch; natívne <video> ho nepotrebuje

Prepnutie späť na lokálne súbory:  VIDEO_BASE=public/video python3 web/_build/build.py
"""
from __future__ import annotations

import argparse
import json
import os
import pathlib
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent  # Video/
ROOT = HERE.parent
SRC = ROOT / "web" / "public" / "video"
ENV_FILE = ROOT / ".env"
BUILD = ROOT / "web" / "_build" / "build.py"
CTYPES = {".mp4": "video/mp4", ".jpg": "image/jpeg"}
CACHE_MEDIA = "public, max-age=604800"  # 7 dní; pri prekódovaní pod rovnakým menom sa cache obmedzí na týždeň


def load_env(path: pathlib.Path) -> dict:
    env = {}
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            env[k.strip()] = v.strip().strip('"').strip("'")
    return env


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dry-run", action="store_true", help="len vypísať príkazy")
    ap.add_argument("--no-build", action="store_true", help="neprebudovať web/index.html po uploade")
    ap.add_argument("--build-only", action="store_true", help="len prebuildovať web s R2_PUBLIC_BASE z .env (napr. po pripojení vlastnej domény)")
    ap.add_argument("--cors", action="store_true", help="len nastaviť CORS politiku bucketu a skončiť")
    ap.add_argument("--origin", default="*", help="Allowed origin pre CORS, napr. https://mydance.sk")
    args = ap.parse_args()

    cfg = {**os.environ, **load_env(ENV_FILE)}
    need = ["R2_ACCOUNT_ID", "R2_ACCESS_KEY_ID", "R2_SECRET_ACCESS_KEY", "R2_BUCKET", "R2_PUBLIC_BASE"]
    missing = [k for k in need if not cfg.get(k)]
    if missing and not args.dry_run:
        print(f"Chýba v {ENV_FILE}: {', '.join(missing)}")
        return 1
    account = cfg.get("R2_ACCOUNT_ID", "<ACCOUNT_ID>")
    bucket = cfg.get("R2_BUCKET", "<BUCKET>")
    base = cfg.get("R2_PUBLIC_BASE", "https://<PUBLIC_BASE>").rstrip("/")
    endpoint = f"https://{account}.r2.cloudflarestorage.com"
    env = {**os.environ, "AWS_ACCESS_KEY_ID": cfg.get("R2_ACCESS_KEY_ID", ""),
           "AWS_SECRET_ACCESS_KEY": cfg.get("R2_SECRET_ACCESS_KEY", ""), "AWS_DEFAULT_REGION": "auto"}

    def aws(*a: str) -> str:
        cmd = ["aws", "--endpoint-url", endpoint, *a]
        if args.dry_run:
            print("   " + " ".join(cmd))
            return "{}"
        res = subprocess.run(cmd, env=env, capture_output=True, text=True)
        if res.returncode != 0:
            print(res.stderr.strip()[-600:], file=sys.stderr)
            raise SystemExit(1)
        return res.stdout

    if args.cors:
        policy = {"CORSRules": [{"AllowedOrigins": [args.origin], "AllowedMethods": ["GET", "HEAD"],
                                 "AllowedHeaders": ["*"], "MaxAgeSeconds": 3000}]}
        aws("s3api", "put-bucket-cors", "--bucket", bucket, "--cors-configuration", json.dumps(policy))
        print(f"CORS nastavené pre origin {args.origin} na buckete {bucket}")
        return 0

    if args.build_only:
        subprocess.run([sys.executable, str(BUILD)], env={**os.environ, "VIDEO_BASE": base}, check=True)
        print(f"web/index.html ukazuje na {base}")
        return 0
    files = sorted(p for p in SRC.iterdir() if p.suffix in CTYPES and not p.name.startswith("."))
    if not files:
        print(f"Nič na nahratie v {SRC} (spusti najprv python3 Video/optimize.py)")
        return 1
    print(f"{len(files)} súborov -> s3://{bucket}/   ({base})")
    total = 0
    for f in files:
        ctype = CTYPES[f.suffix]
        aws("s3api", "put-object", "--bucket", bucket, "--key", f.name, "--body", str(f),
            "--content-type", ctype, "--cache-control", CACHE_MEDIA)
        size = f.stat().st_size
        total += size
        print(f"   ↑ {f.name:46s} {size / 1e6:6.2f} MB  {ctype}")
    if args.dry_run:
        print(f"(dry-run) potom: VIDEO_BASE={base} python3 web/_build/build.py")
        return 0
    n = len(json.loads(aws("s3api", "list-objects-v2", "--bucket", bucket) or "{}").get("Contents", []))
    print(f"Nahrané {total / 1e6:.1f} MB; v buckete je {n} objektov.")
    if args.no_build:
        return 0
    subprocess.run([sys.executable, str(BUILD)], env={**os.environ, "VIDEO_BASE": base}, check=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
