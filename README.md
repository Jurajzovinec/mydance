# mydance

Kartičky, hudba a videá krokov pre breakdance — tréningový web pre tanečníkov MyDANCE.

## Čo je tu

| Priečinok | Obsah |
|---|---|
| `Cards/` | Tlačiteľné kartičky základov breakdance (9 × 5 cm, 9 kariet na A4): `Basics.md` → `db.json` → `output.pdf` (TypeScript + Playwright). Farby a siluety kategórií v `Cards/src/config.ts`. |
| `web/` | Web (`index.html`): download kartičiek, žrebovač setu, DJ mixy na tréning, pieseň na vystúpenie, videá krokov streamované z Cloudflare R2. Build: `web/_build/`. |
| `Video/` | `optimize.py` — iPhone HEVC `.mov` → web-ready AV1 + H.264 MP4 s posterom; `upload_r2.py` — upload do R2 + rebuild webu. |
| `web/concepts/` | Archív trojvariantového dizajnového prieskumu (z neho vznikol konečný design). |

## Ako buildiť

```bash
# kartičky - potrebuje Breakdance/Basics.md (symlink do Obsidian vaultu, nie je v repozitári)
cd Cards && npm install && npm run cards          # -> db.json, output.pdf

# videá - potrebuje Video/src/*.mov (originály nie sú v repozitári), ffmpeg 8.x (libx264, libsvtav1)
python3 Video/optimize.py                          # -> web/public/video/*.{av1.mp4,h264.mp4,jpg} + manifest.json
python3 Video/upload_r2.py                         # upload do R2 + rebuild webu; credentials v .env (nie v repozitári)

# web
python3 web/_build/build.py                        # VIDEO_BASE=public/video (default) alebo URL bucketu
```

## Kategórie (poradie setu)

Top Rocks (modrá) → Footwork (žltá) → Akro (červená) → Freeze (zelená).

© stegousaurus s.r.o.
