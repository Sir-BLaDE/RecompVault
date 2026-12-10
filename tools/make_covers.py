#!/usr/bin/env python3
"""Regenerate CPS2 + Namco arcade covers (600x900, dark theme).
CPS2 = art collage, no title list. Namco = art collage + title list.
Art sources: Wikipedia REST summary thumbnails (reliable), local PPM fallback.

Usage: python make_covers.py
Env overrides: RECOMPVAULT_COVERS, RECOMPVAULT_NAMCO, RECOMPVAULT_FONTS.
Requires: Pillow (pip install pillow).
"""
import json, io, os, time
import urllib.request, urllib.parse, urllib.error
from PIL import Image, ImageDraw, ImageFont, ImageEnhance

W, H = 600, 900
# Paths configurable via env vars (defaults match this machine's RecompVault setup).
COVERS_DIR = os.environ.get("RECOMPVAULT_COVERS",
                            r"C:\Users\Gowayn\AppData\Roaming\RecompVault\covers")
NAMCO_ASSETS = os.environ.get("RECOMPVAULT_NAMCO",
                              r"D:\Juegos\-RECOMPILED-DECOMPILED-\Arcade\Namco\windows-release")
FONT_DIR = os.environ.get("RECOMPVAULT_FONTS", r"C:\Windows\Fonts")
UA = {"User-Agent": "RecompVault/1.0 (cover-gen)"}

BG = (16, 16, 24)
BG2 = (24, 24, 34)
ACCENT_CPS2 = (220, 60, 60)
ACCENT_NAMCO = (60, 140, 220)
TEXT = (235, 235, 240)
TEXT_DIM = (170, 170, 185)

def api(params, retries=8):
    url = "https://en.wikipedia.org/w/api.php?" + urllib.parse.urlencode(params)
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=20) as r:
                return json.loads(r.read().decode())
        except urllib.error.HTTPError as e:
            if e.code == 429 or e.code >= 500:
                wait = min(2 ** attempt, 30)
                time.sleep(wait)
                continue
            print(f"  [api] HTTP {e.code} {url[:60]}")
            return None
        except Exception as e:
            print(f"  [api] err {e}")
            time.sleep(min(2 ** attempt, 30))
            continue
    print(f"  [api] exhausted {url[:60]}")
    return None

def fetch_summary_url(title):
    """REST summary -> thumbnail URL (reliable, avoids query-API degradation)."""
    url = "https://en.wikipedia.org/api/rest_v1/page/summary/" + urllib.parse.quote(title)
    for attempt in range(5):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=20) as r:
                d = json.loads(r.read().decode())
            thumb = d.get("thumbnail", {})
            if thumb and thumb.get("source"):
                return thumb["source"]
            return None
        except Exception as e:
            time.sleep(min(2 ** attempt, 15))
            continue
    return None

def fetch_batch(titles):
    """Batched lookup -> dict title->thumbnail URL (via REST summaries)."""
    result = {}
    for t in titles:
        u = fetch_summary_url(t)
        if u:
            result[t] = u
        time.sleep(0.3)
    return result

def download(url):
    for attempt in range(4):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=20) as r:
                return Image.open(io.BytesIO(r.read())).convert("RGB")
        except Exception:
            time.sleep(min(2 ** attempt, 15))
            continue
    return None

def fit_cover(img, w, h):
    iw, ih = img.size
    scale = max(w / iw, h / ih)
    img = img.resize((int(iw * scale), int(ih * scale)), Image.LANCZOS)
    iw, ih = img.size
    x = (iw - w) // 2; y = (ih - h) // 2
    return img.crop((x, y, x + w, y + h))

def font(name, size):
    return ImageFont.truetype(os.path.join(FONT_DIR, name), size)

def rounded(img, radius=8):
    from PIL import Image as _I
    mask = _I.new("L", img.size, 0)
    d = ImageDraw.Draw(mask)
    d.rounded_rectangle((0, 0, *img.size), radius=radius, fill=255)
    return img, mask

def compose_header(draw, title, subtitle, accent):
    band_h = 130
    for y in range(band_h):
        t = y / band_h
        c = tuple(int(a * (1 - t) + b * t) for a, b in zip(BG, BG2))
        draw.line((0, y, W, y + 1), fill=c)
    draw.rectangle((0, band_h - 4, W, band_h), fill=accent)
    f_title = font("arialbd.ttf", 40)
    f_sub = font("arial.ttf", 18)
    draw.text((24, 28), title, font=f_title, fill=TEXT)
    draw.text((24, 82), subtitle, font=f_sub, fill=TEXT_DIM)
    return band_h

def draw_tile(canvas, img, x, y, w, h, accent):
    tile = fit_cover(img, w, h)
    tile = ImageEnhance.Brightness(tile).enhance(0.92)
    tile, mask = rounded(tile, 6)
    canvas.paste(tile, (x, y), mask)
    d = ImageDraw.Draw(canvas)
    d.rounded_rectangle((x, y, x + w, y + h), radius=6, outline=(60, 60, 80), width=2)
    d.rectangle((x, y, x + 40, y + 4), fill=accent)

def local_ppm():
    for name in ("screenshots\\tc2_0000.ppm", "screenshots\\tc2_0001.ppm"):
        p = os.path.join(NAMCO_ASSETS, name)
        if os.path.exists(p):
            try:
                return Image.open(p).convert("RGB")
            except Exception:
                pass
    return None

# ---------------------------------------------------------------- CPS2
CPS2_TITLES = [
    "Street Fighter II", "Super Street Fighter II Turbo", "Street Fighter Alpha 3",
    "Final Fight", "Captain Commando", "Ghosts 'n Goblins", "The Punisher",
    "Night Warriors: Darkstalkers' Revenge", "X-MvsC", "X-Mcota",
    "Capcom vs. SNK", "Gigawing", "Progear", "Mega Man: The Power Battle",
    "Vampire Savior", "Cybots", "Dungeon in Dimension", "Hyper Street Fighter II",
]

def make_cps2():
    canvas = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(canvas)
    band = compose_header(draw, "CPS2 RECOMP",
                           "Capcom CPS2 · Arcade Recomp", ACCENT_CPS2)
    grid_top = band + 16
    grid_h = H - grid_top - 16
    cols, rows = 3, 3
    gap = 10
    cw = (W - 32 - gap * (cols - 1)) // cols
    ch = (grid_h - gap * (rows - 1)) // rows
    urls = fetch_batch(CPS2_TITLES)
    print(f"CPS2: batch returned {len(urls)} titles")
    arts = [(t, download(u)) for t, u in urls.items()]
    arts = [(t, im) for t, im in arts if im is not None]
    print(f"CPS2: fetched {len(arts)} arts")
    for i, (title, img) in enumerate(arts[:cols * rows]):
        r, c = divmod(i, cols)
        x = 16 + c * (cw + gap)
        y = grid_top + r * (ch + gap)
        draw_tile(canvas, img, x, y, cw, ch, ACCENT_CPS2)
    out = os.path.join(COVERS_DIR, "custom_cps2recomp.png")
    canvas.save(out, "PNG", optimize=True)
    print(f"saved {out} ({os.path.getsize(out)} bytes)")
    return out

# ---------------------------------------------------------------- Namco
NAMCO_TITLES = [
    "Time Crisis", "Time Crisis 2", "Crisis Zone", "Ace Driver",
    "Air Combat 22", "Angler King", "Armadillo Racing", "Cyber Commando",
    "Cyber Sled", "Dirt Dash", "Motocross Go", "Prop Cycle", "Rave Racer",
    "Ridge Racer 2", "Tokyo Wars",
]

def make_namco():
    canvas = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(canvas)
    band = compose_header(draw, "NAMCO ARCADE",
                           "Namco Arcade · Recomp", ACCENT_NAMCO)
    grid_top = band + 16
    grid_h = 430
    cols, rows = 3, 2
    gap = 10
    cw = (W - 32 - gap * (cols - 1)) // cols
    ch = (grid_h - gap * (rows - 1)) // rows
    urls = fetch_batch(NAMCO_TITLES)
    print(f"Namco: batch returned {len(urls)} titles")
    arts = [(t, download(u)) for t, u in urls.items()]
    arts = [(t, im) for t, im in arts if im is not None]
    if len(arts) < cols * rows:
        pp = local_ppm()
        if pp is not None:
            arts.append(("Time Crisis 2", pp))
    print(f"Namco: fetched {len(arts)} arts")
    for i, (title, img) in enumerate(arts[:cols * rows]):
        r, c = divmod(i, cols)
        x = 16 + c * (cw + gap)
        y = grid_top + r * (ch + gap)
        draw_tile(canvas, img, x, y, cw, ch, ACCENT_NAMCO)
    list_top = grid_top + grid_h + 18
    d = ImageDraw.Draw(canvas)
    d.rectangle((16, list_top, W - 16, H - 16), fill=BG2)
    d.rounded_rectangle((16, list_top, W - 16, H - 16), radius=6,
                        outline=(60, 60, 80), width=2)
    d.rectangle((16, list_top, 56, list_top + 4), fill=ACCENT_NAMCO)
    f_head = font("arialbd.ttf", 20)
    f_item = font("arial.ttf", 16)
    d.text((28, list_top + 14), "JUEGOS INCLUIDOS", font=f_head, fill=TEXT)
    names = list(NAMCO_TITLES)
    half = (len(names) + 1) // 2
    y0 = list_top + 48
    for i, n in enumerate(names[:half]):
        d.text((28, y0 + i * 22), "\u2022  " + n, font=f_item, fill=TEXT_DIM)
    for i, n in enumerate(names[half:]):
        d.text((W // 2 + 10, y0 + i * 22), "\u2022  " + n, font=f_item, fill=TEXT_DIM)
    out = os.path.join(COVERS_DIR, "custom_namco_arcade.png")
    canvas.save(out, "PNG", optimize=True)
    print(f"saved {out} ({os.path.getsize(out)} bytes)")
    return out

if __name__ == "__main__":
    print("=== CPS2 ===")
    make_cps2()
    print("=== NAMCO ===")
    make_namco()
    print("done")
