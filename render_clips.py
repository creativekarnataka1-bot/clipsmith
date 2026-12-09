#!/usr/bin/env python3
"""Render3 vertical9:16 clips from relay_artifacts/source.mp4 with burned-in
bilingual captions (bold English + romanized Kannada, warm-yellow keywords,
dark translucent rounded panel), hook titles, source credit, and SRT sidecars."""
import os, re, shutil, subprocess, zipfile
from PIL import Image, ImageDraw, ImageFont

SRC = "relay_artifacts/source.mp4"
OUT = "clips"
FF = ".venv/lib/python3.11/site-packages/imageio_ffmpeg/binaries/ffmpeg-linux-x86_64-v9.0.2"
FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_REG = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"

W, H = 720, 1280
PANEL_BOTTOM = 1178          # panel's lower edge; ~100px breathing room below
CAP_MAX_W = 660
YELLOW = (255, 205, 74, 255)
WHITE = (255, 255, 255, 255)
ROM_COL = (232, 232, 232, 255)
PANEL_FILL = (12, 12, 16, 168)
CREDIT = "Source: @Samsameer_insta · YouTube"

CLIPS = [
    dict(
        name="clip1_gun_16lakh.mp4",
        start=1023.8, end=1056.5,
        title="The ₹16 Lakh Gun That Can Break Your Finger",
        cues=[
            (1023.8, 1027.1, "Couldn't tell when the six bullets run out",
             "gass, aaru bullet yavaga khali aaguthe antane gottagalla", ["six", "bullets"]),
            (1027.1, 1031.0, "In the movies they go pa-pa-pa-pa — here? No.",
             "ee movies alli nodtalla pat-pat-pat-pat hodithaare, aatharalla illa", ["pa-pa-pa-pa"]),
            (1031.0, 1034.5, "Here every single bullet is counted",
             "illi ondondu bulletge lekka ide", ["counted"]),
            (1034.5, 1037.8, "Every bullet has weightage, oh!",
             "ondondu bulletgeunu weightage ide, oo", ["weightage"]),
            (1037.8, 1044.0, "₹16 LAKH for this gun… okay appa!",
             "16 lakshaantha ee gunge… okay appa", ["₹16", "lakh"]),
            (1044.0, 1047.4, "If the recoil comes, it'll break my finger",
             "idhu reverse bandu nanna berulu gogiyuthe, tap antha", ["break", "finger"]),
            (1047.4, 1049.8, "It's so hard, guys",
             "tumba kashta ide, guys", ["so hard"]),
            (1049.8, 1056.5, "This gun has FORCE — rap! It hit my finger",
             "ee gunu it has force, rap antha berulu hodithu", ["force"]),
        ],
    ),
    dict(
        name="clip2_airbnb_28k.mp4",
        start=1309.5, end=1341.5,
        title="₹28,000 Airbnb in Goa Looked DISGUSTING",
        cues=[
            (1309.5, 1312.2, "How much did these people charge me, I mean…",
             "jaagadavaru eshtu duddu thogondiddare antha", ["how much"]),
            (1312.2, 1315.3, "Almost ₹28,000 for TWO NIGHTS!",
             "almost two nights ge nanna hathra 28000 thogondiddare", ["₹28,000", "two nights"]),
            (1315.3, 1318.5, "Look at the sofa — how dirty it is!",
             "look at the sofa, eshtu galija aagide", ["dirty"]),
            (1318.5, 1323.3, "Look, look at the bed — FULL of dirt!",
             "nodi nodi bed nodi, full galija", ["full", "dirt"]),
            (1323.3, 1326.9, "Look at the pillow cover — I'm still",
             "nodi pillow cover nodi, I am still", ["pillow", "cover"]),
            (1326.9, 1328.7, "Thinking of just leaving from here",
             "thinking, illindh horatibidona antha because", ["leaving"]),
            (1328.7, 1331.0, "The rating is so low — I didn't even see it",
             "rating tumba kammi ide, idharadu nanu nodilla", ["so low"]),
            (1331.0, 1334.4, "I booked in a hurry — now seeing all this…",
             "nanu book madbokandre urgent alli madbitte, ivaga idella nodtha", ["hurry"]),
            (1334.4, 1337.6, "They got it right — the rating shows it",
             "idre correctagi kottiddare, rating kanistha ide", ["rating", "shows"]),
            (1337.6, 1341.5, "I've been to so many Airbnb beaches!",
             "I have been to I love Airbnb beach, nanu tumba hogidheenalla", ["so many"]),
        ],
    ),
    dict(
        name="clip3_car_60lakh.mp4",
        start=595.0, end=624.0,
        title="Why This ₹60 Lakh SUV Owns Goa's Roads",
        cues=[
            (595.0, 599.6, "Ayyo, I just love looking at this car",
             "ayyo, car nodire tumba ishta aagtide nanage", ["love"]),
            (599.6, 601.8, "Look, it's got everything in it",
             "nodi, eneno ide idharalli", ["everything"]),
            (601.8, 604.0, "But the point is — ₹60 LAKH, guys!",
             "but point enu andre, idakke 60 laksha guys", ["₹60", "lakh"]),
            (604.0, 605.4, "Feels like way too much",
             "tumba jaasti anisuthe nanage", ["too much"]),
            (605.4, 608.3, "But sometimes… the ROAD PRESENCE though!",
             "ondondu saari but adhu idhu road presence", ["road presence"]),
            (608.3, 611.9, "It's got this crazy killer look, guys",
             "hange ide guys, kadakkagi kadari thara crazy", ["crazy"]),
            (611.9, 614.6, "Looks VERY nice on the streets",
             "ide looks very nice on streets", ["very nice"]),
            (614.6, 618.7, "Get the colour grill done — it'll look awesome",
             "innu colour grill madisibitre, sakadagi iruthe", ["awesome"]),
            (618.7, 624.0, "Ate too much — now I'm sleepy, still an hour+ to roam!",
             "hotta tumba thindbitvi, ige nidde bartha ide, ondu ganteyavaru suttadabeku elladaru",
             ["sleepy"]),
        ],
    ),
]

f_en = ImageFont.truetype(FONT_BOLD, 44)
f_en_s = ImageFont.truetype(FONT_BOLD, 40)
f_rom = ImageFont.truetype(FONT_REG, 27)
f_title = ImageFont.truetype(FONT_BOLD, 50)
f_credit = ImageFont.truetype(FONT_REG, 21)


def wrap(text, font, maxw):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if font.getlength(t) <= maxw:
            cur = t
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def mark_keys(tokens, keys):
    out = []
    for t in tokens:
        tl = t.lower()
        hit = False
        for k in keys:
            k = k.lower()
            if k in tl or tl.strip(".,!?…'\"") in [kk.strip(".,!?…'\"") for kk in k.split()]:
                hit = True
                break
        out.append(hit)
    return out


def draw_tokens(d, xy, tokens, flags, font, fill, key_fill):
    x, y = xy
    for tok, key in zip(tokens, flags):
        col = key_fill if key else fill
        d.text((x, y), tok, font=font, fill=col)
        x += font.getlength(tok + " ")
    return x


def make_caption_png(en, rom, keys, path):
    en_lines = wrap(en, f_en, CAP_MAX_W - 56)
    rom_lines = wrap(rom, f_rom, CAP_MAX_W - 56)
    en_lh, rom_lh = 54, 36
    pad = 24
    inner_w = max(
        max((f_en.getlength(l) for l in en_lines), default=0),
        max((f_rom.getlength(l) for l in rom_lines), default=0),
    )
    w = min(int(inner_w) + pad * 2, CAP_MAX_W)
    h = pad + en_lh * len(en_lines) + 8 + rom_lh * len(rom_lines) + pad
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([0, 0, w - 1, h - 1], radius=26, fill=PANEL_FILL)
    y = pad - 6
    for li, line in enumerate(en_lines):
        toks = line.split()
        flags = mark_keys(toks, keys)
        total = sum(f_en.getlength(t + " ") for t in toks) - f_en.getlength(" ")
        x = (w - total) / 2
        # shadow
        draw_tokens(d, (x + 2, y + 3), toks, flags, f_en, (0, 0, 0, 140), (0, 0, 0, 140))
        draw_tokens(d, (x, y), toks, flags, f_en, WHITE, YELLOW)
        y += en_lh
    y += 8
    for line in rom_lines:
        toks = line.split()
        total = sum(f_rom.getlength(t + " ") for t in toks) - f_rom.getlength(" ")
        x = (w - total) / 2
        draw_tokens(d, (x, y), toks, [False] * len(toks), f_rom, ROM_COL, ROM_COL)
        y += rom_lh
    img.save(path)
    return w, h


def make_title_png(title, path):
    lines = wrap(title, f_title, W - 80)
    lh = 62
    h = lh * len(lines) + 20
    img = Image.new("RGBA", (W, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    y = 8
    for line in lines:
        tw = f_title.getlength(line)
        x = (W - tw) / 2
        d.text((x + 3, y + 4), line, font=f_title, fill=(0, 0, 0, 165))
        # yellow accent for money/number tokens
        xx = x
        for tok in line.split():
            key = bool(re.search(r"[₹0-9]", tok)) or tok.upper() in ("DISGUSTING", "FORCE")
            d.text((xx, y), tok, font=f_title, fill=YELLOW if key else WHITE)
            xx += f_title.getlength(tok + " ")
        y += lh
    img.save(path)
    return h


def make_credit_png(path):
    tw = f_credit.getlength(CREDIT)
    img = Image.new("RGBA", (int(tw) + 8, 32), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.text((4, 4), CREDIT, font=f_credit, fill=(255, 255, 255, 168))
    img.save(path)
    return img.size


def srt_ts(t):
    ms = int(round(t * 1000))
    h, rem = divmod(ms, 3600000)
    m, rem = divmod(rem, 60000)
    s, ms = divmod(rem, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def render(clip):
    name, start, end = clip["name"], clip["start"], clip["end"]
    dur = end - start
    tmp = os.path.join(OUT, "_png_" + name.replace(".mp4", ""))
    os.makedirs(tmp, exist_ok=True)
    caps = []
    srt = []
    for i, (t0, t1, en, rom, keys) in enumerate(clip["cues"]):
        p = os.path.join(tmp, f"cap{i:02d}.png")
        w, h = make_caption_png(en, rom, keys, p)
        y = PANEL_BOTTOM - h
        caps.append((p, round(t0 - start, 3), round(t1 - start, 3), y, w, h))
        srt.append(f"{i+1}\n{srt_ts(t0-start)} --> {srt_ts(t1-start)}\n{en}\n{rom}\n")
    title_p = os.path.join(tmp, "title.png")
    th = make_title_png(clip["title"], title_p)
    credit_p = os.path.join(tmp, "credit.png")
    cw, ch = make_credit_png(credit_p)

    srt_path = os.path.join(OUT, name.replace(".mp4", ".srt"))
    with open(srt_path, "w", encoding="utf-8") as f:
        f.write("\n".join(srt))

    # filter graph: inputs =0 src,1 title,2 credit,3.. caps
    parts = []
    n = len(caps)
    parts.append("[0:v]split=2[bgin][fgin];")
    parts.append(
        f"[bgin]scale={W}:{H}:force_original_aspect_ratio=increase,"
        f"crop={W}:{H},gblur=sigma=26[bg];"
    )
    parts.append(f"[fgin]scale={W}:-2[fg];")
    parts.append("[bg][fg]overlay=(W-w)/2:(H-h)/2,setsar=1[v00];")
    parts.append("[v00][1:v]overlay=(W-w)/2:36[v0];")
    parts.append("[v0][2:v]overlay=(W-w)/2:H-40[v1];")
    prev = "v1"
    for i, (p, a, b, y, w, h) in enumerate(caps):
        nxt = f"v{i+2}"
        parts.append(
            f"[{prev}][{3+i}:v]overlay=(W-w)/2:{y}:enable='between(t,{a},{max(b-0.04, a+0.1):.3f})'[{nxt}];"
        )
        prev = nxt
    # feed still PNGs as extra inputs
    inputs = ["-ss", f"{start:.3f}", "-i", SRC,
              "-loop", "1", "-t", f"{dur:.3f}", "-i", title_p,
              "-loop", "1", "-t", f"{dur:.3f}", "-i", credit_p]
    for p, *_ in caps:
        inputs += ["-loop", "1", "-t", f"{dur:.3f}", "-i", p]
    fc = "".join(parts).rstrip(";")
    out_mp4 = os.path.join(OUT, name)
    cmd = [FF, "-y", "-loglevel", "error", *inputs,
           "-filter_complex", fc, "-map", f"[{prev}]", "-map", "0:a",
           "-t", f"{dur:.3f}",
           "-c:v", "libx264", "-preset", "medium", "-crf", "20",
           "-pix_fmt", "yuv420p", "-r", "30",
           "-c:a", "aac", "-b:a", "128k",
           "-movflags", "+faststart", out_mp4]
    print("rendering", name, f"({dur:.1f}s, {n} cues)...")
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        print(r.stderr[-4000:])
        raise SystemExit(f"ffmpeg failed for {name}")
    print("  ok:", os.path.getsize(out_mp4), "bytes")
    shutil.rmtree(tmp, ignore_errors=True)


def main():
    os.makedirs(OUT, exist_ok=True)
    for c in CLIPS:
        render(c)
    readme = f"""# Goa vlog clips — bIMSGogGMgc

Source: "Goa Ali En nam Plan ? | Samsameer_insta" (YouTube,27:32, Kannada)
https://youtu.be/bIMSGogGMgc

## Clips (vertical9:16,720x1280, original audio)
1. {CLIPS[0]['name']} — {CLIPS[0]['title']} (00:{int(CLIPS[0]['start']//60):02d}:{CLIPS[0]['start']%60:04.1f}–00:{int(CLIPS[0]['end']//60):02d}:{CLIPS[0]['end']%60:04.1f} of source)
2. {CLIPS[1]['name']} — {CLIPS[1]['title']} (21:49.5–22:21.5)
3. {CLIPS[2]['name']} — {CLIPS[2]['title']} (09:55.0–10:24.0)

Each MP4 has burned-in captions: bold English translation (key words in warm
yellow) with the romanized Kannada line beneath, on a dark translucent rounded
panel low in frame; a small source credit sits top-right. A matching bilingual
SRT sidecar (English + romanized) ships with each clip.

Full-frame landscape source over a softly blurred portrait background — no
cropping of the original picture. Audio is the original track (AAC-encoded).
"""
    with open(os.path.join(OUT, "README.md"), "w", encoding="utf-8") as f:
        f.write(readme)
    zpath = "bIMSGogGMgc_clips.zip"
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
        for c in CLIPS:
            z.write(os.path.join(OUT, c["name"]), c["name"])
            z.write(os.path.join(OUT, c["name"].replace(".mp4", ".srt")),
                    c["name"].replace(".mp4", ".srt"))
        z.write(os.path.join(OUT, "README.md"), "README.md")
    print("zip:", zpath, os.path.getsize(zpath), "bytes")


if __name__ == "__main__":
    main()
