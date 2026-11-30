#!/usr/bin/env python3
"""
TidyNest Finds — Pro Pure-Code Motion-Graphics Viral Short Generator ($0 cost!)
Renders a 30fps 1080x1920 animated motion-graphics Short with:
- Eased cubic animations, floating product frames, animated rating counters & before/after bars
- Pure-math copyright-free warm lo-fi ambient chord bed (11% volume)
- Crisp US English storytelling voiceover (en-US-AriaNeural) + Hormozi yellow karaoke captions
- Direct upload to YouTube Shorts via YouTube Data API v3
"""

import asyncio
import json
import math
import os
import struct
import subprocess
import urllib.parse
import urllib.request
import wave
from datetime import datetime, timezone
from pathlib import Path

import edge_tts
import imageio_ffmpeg
from PIL import Image, ImageDraw, ImageFont

WORKSPACE = Path(r"d:\Anti_\home-finds-studio")
PRODUCTS_PATH = WORKSPACE / "data" / "products.json"
PUBLISHED_PATH = WORKSPACE / "data" / "published-videos.json"
OUT_DIR = WORKSPACE / "youtube-shorts-ready"
TMP_DIR = WORKSPACE / ".autopilot_tmp" / "motion_ep2"
OUT_DIR.mkdir(parents=True, exist_ok=True)
TMP_DIR.mkdir(parents=True, exist_ok=True)

FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()

CLIENT_ID = os.environ.get("YOUTUBE_CLIENT_ID", "").strip()
CLIENT_SECRET = os.environ.get("YOUTUBE_CLIENT_SECRET", "").strip()
REFRESH_TOKEN = os.environ.get("YOUTUBE_REFRESH_TOKEN", "").strip()

W, H = 1080, 1920
FPS = 30


def ease_out_cubic(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return 1.0 - (1.0 - t) ** 3


def load_font(size: int, bold: bool = True):
    candidates = (
        [r"C:\Windows\Fonts\segoeuib.ttf", r"C:\Windows\Fonts\arialbd.ttf"]
        if bold
        else [r"C:\Windows\Fonts\segoeui.ttf", r"C:\Windows\Fonts\arial.ttf"]
    )
    for c in candidates:
        if os.path.exists(c):
            return ImageFont.truetype(c, size=size)
    return ImageFont.load_default()


F_PILL = load_font(34, True)
F_BIG = load_font(74, True)
F_MED = load_font(48, True)
F_BODY = load_font(36, False)
F_NUM = load_font(104, True)
F_SMALL = load_font(30, True)


def fmt_ass_time(sec: float) -> str:
    sec = max(0.0, sec)
    h = int(sec // 3600)
    m = int((sec % 3600) // 60)
    s = sec % 60
    return f"{h}:{m:02d}:{s:05.2f}"


def write_hormozi_ass(word_events, out_ass: Path):
    header = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,Arial Black,72,&H00FFFFFF,&H0000D4FF,&H00101010,&H80000000,-1,0,0,0,100,100,0,0,1,7,3,2,64,64,340,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    lines = [header]
    chunk_size = 3
    for i in range(0, len(word_events), chunk_size):
        chunk = word_events[i : i + chunk_size]
        for j, (w_start, w_end, _) in enumerate(chunk):
            next_start = chunk[j + 1][0] if j + 1 < len(chunk) else (
                word_events[i + chunk_size][0] if i + chunk_size < len(word_events) else w_end + 0.35
            )
            seg_end = max(w_end, min(next_start, w_end + 0.45))
            parts = []
            for k, (_, _, word) in enumerate(chunk):
                clean = word.replace("{", "").replace("}", "").upper()
                if k == j:
                    parts.append(r"{\c&H0038D9FF&\fscx110\fscy110}" + clean + r"{\c&H00FFFFFF&\fscx100\fscy100}")
                else:
                    parts.append(clean)
            lines.append(f"Dialogue: 0,{fmt_ass_time(w_start)},{fmt_ass_time(seg_end)},Cap,,0,0,0,,{' '.join(parts)}\n")
    out_ass.write_text("".join(lines), encoding="utf-8")


def generate_lofi_bed(out_wav: Path, duration_sec: float):
    """Synthesize a smooth, warm, copyright-free ambient lo-fi chord bed in pure Python."""
    sr = 44100
    total_samples = int(sr * duration_sec)
    # Warm lo-fi major 7th chord progression (Cmaj7 -> Am7 -> Fmaj7 -> G6)
    chords = [
        [261.63, 329.63, 392.00, 493.88],
        [220.00, 261.63, 329.63, 392.00],
        [174.61, 220.00, 261.63, 329.63],
        [196.00, 246.94, 329.63, 392.00],
    ]
    bar_sec = 4.0
    frames = bytearray()
    for n in range(total_samples):
        t = n / sr
        chord = chords[int(t // bar_sec) % len(chords)]
        bar_t = t % bar_sec
        env = min(1.0, bar_t / 0.25) * min(1.0, (bar_sec - bar_t) / 0.35)
        # Gentle rhythmic pulse every 0.5s
        pulse = 0.75 + 0.25 * math.sin(2.0 * math.pi * 2.0 * t)
        val = 0.0
        for freq in chord:
            val += math.sin(2.0 * math.pi * freq * t) * 0.14
        # Soft sub-bass
        val += math.sin(2.0 * math.pi * (chord[0] * 0.5) * t) * 0.18
        sample = max(-1.0, min(1.0, val * env * pulse))
        frames += struct.pack("<h", int(sample * 24000))

    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(bytes(frames))


def prep_rounded_img(path: Path, w: int, h: int, radius: int = 36) -> Image.Image:
    img = Image.open(path).convert("RGB")
    iw, ih = img.size
    scale = max(w / iw, h / ih)
    nw, nh = int(iw * scale), int(ih * scale)
    resized = img.resize((nw, nh), Image.Resampling.LANCZOS)
    cropped = resized.crop(((nw - w) // 2, (nh - h) // 2, (nw - w) // 2 + w, (nh - h) // 2 + h))
    rgba = cropped.convert("RGBA")
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, w, h], radius=radius, fill=255)
    rgba.putalpha(mask)
    return rgba


async def synthesize_with_timestamps(text: str, out_mp3: Path):
    communicate = edge_tts.Communicate(text, voice="en-US-AriaNeural", rate="+8%", boundary="WordBoundary")
    word_events = []
    with open(out_mp3, "wb") as f:
        async for chunk in communicate.stream():
            if chunk["type"] == "audio":
                f.write(chunk["data"])
            elif chunk["type"] == "WordBoundary":
                start = chunk["offset"] / 10_000_000.0
                dur = chunk["duration"] / 10_000_000.0
                word_events.append((start, start + dur, chunk["text"]))
    return word_events


def main():
    products = json.loads(PRODUCTS_PATH.read_text(encoding="utf-8"))
    p_vtop = next(p for p in products if "B08ZK5WDWN" in p["affiliateUrl"])
    p_bins = next(p for p in products if "B08RSPW3B8" in p["affiliateUrl"])
    p_cans = next(p for p in products if "B0BS9NWMQN" in p["affiliateUrl"])

    img_vtop = prep_rounded_img(WORKSPACE / "public" / p_vtop["imageUrl"].lstrip("/"), 760, 760, 40)
    img_bins = prep_rounded_img(WORKSPACE / "public" / p_bins["imageUrl"].lstrip("/"), 440, 440, 32)
    img_cans = prep_rounded_img(WORKSPACE / "public" / p_cans["imageUrl"].lstrip("/"), 440, 440, 32)

    # 80% psychology/value (The Chinese Decanting Rule) + 20% natural Sunday Reset product tie-in
    voiceover = (
        "Why does your pantry look messy again just two days after you clean it? "
        "It is not because you are disorganized. It is called visual noise: dozens of bright clashing brand boxes trick your brain into seeing chaos. "
        "That is why Asian home organizers follow the Decanting Rule: strip away loud cardboard packaging and switch to one uniform clear palette. "
        "Start with a twenty-four piece airtight canister set rated four point seven stars by twenty-nine thousand buyers, "
        "then add clear pull-out fridge bins and a slim can dispenser so nothing ever expires in the back. "
        "Would you try the Decanting Rule this Sunday? Comment yes or no below, and check our Sunday Reset Guide in the description or bio!"
    )

    vo_mp3 = TMP_DIR / "vo.mp3"
    ass_path = TMP_DIR / "captions.ass"
    music_wav = TMP_DIR / "lofi.wav"
    word_events = asyncio.run(synthesize_with_timestamps(voiceover, vo_mp3))
    write_hormozi_ass(word_events, ass_path)

    total_dur = (word_events[-1][1] + 0.7) if word_events else 28.0
    generate_lofi_bed(music_wav, total_dur + 1.0)

    total_frames = int(math.ceil(total_dur * FPS))
    raw_video = TMP_DIR / "motion_raw.mp4"

    # Pipe raw RGB24 frames directly to FFmpeg (fast, zero temp PNG disk bloat!)
    proc = subprocess.Popen(
        [
            FFMPEG, "-y",
            "-f", "rawvideo", "-vcodec", "rawvideo",
            "-s", f"{W}x{H}", "-pix_fmt", "rgb24", "-r", str(FPS),
            "-i", "-",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
            str(raw_video),
        ],
        stdin=subprocess.PIPE,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    # Beat timestamps (in seconds)
    b1, b2, b3, b4 = 5.5, 12.0, 19.5, 25.0

    for f_idx in range(total_frames):
        t = f_idx / FPS
        p_all = t / total_dur

        canvas = Image.new("RGB", (W, H), "#131110")
        draw = ImageDraw.Draw(canvas)

        # Subtle moving ambient accent orbs
        ox1 = int(540 + 260 * math.sin(t * 0.55))
        oy1 = int(420 + 120 * math.cos(t * 0.45))
        draw.ellipse([ox1 - 280, oy1 - 280, ox1 + 280, oy1 + 280], fill="#241B16")

        ox2 = int(540 - 240 * math.cos(t * 0.4))
        oy2 = int(1250 + 100 * math.sin(t * 0.5))
        draw.ellipse([ox2 - 300, oy2 - 300, ox2 + 300, oy2 + 300], fill="#17242A")

        # Top animated master progress bar
        draw.rounded_rectangle([60, 72, W - 60, 84], radius=6, fill="#2E2925")
        fill_w = max(14, int((W - 120) * p_all))
        draw.rounded_rectangle([60, 72, 60 + fill_w, 84], radius=6, fill="#E5956E")

        # Top series pill
        pill = "EP. 2  •  THE DECANTING RULE (去包装)"
        pb = draw.textbbox((0, 0), pill, font=F_PILL)
        pw = (pb[2] - pb[0]) + 68
        draw.rounded_rectangle([(W - pw) // 2, 120, (W + pw) // 2, 186], radius=33, fill="#B84A27")
        draw.text((W // 2, 153), pill, font=F_PILL, fill="#FFFFFF", anchor="mm")

        # BEAT 1 (0 -> b1): Animated Visual Noise Meter
        if t < b1:
            e = ease_out_cubic(t / 0.8)
            cy = int(320 + (1.0 - e) * 140)
            draw.rounded_rectangle([72, cy, W - 72, cy + 780], radius=44, fill="#1E1A17", outline="#38302A", width=3)
            draw.text((W // 2, cy + 110), "VISUAL NOISE LEVEL", font=F_PILL, fill="#E5956E", anchor="mm")

            pct = int(94 * ease_out_cubic(min(1.0, t / 2.2)))
            draw.text((W // 2, cy + 250), f"{pct}%", font=F_NUM, fill="#FF6B57", anchor="mm")

            # Animated red danger meter bar
            draw.rounded_rectangle([140, cy + 365, W - 140, cy + 415], radius=25, fill="#2D2622")
            bw_fill = max(40, int((W - 280) * (pct / 100.0)))
            draw.rounded_rectangle([140, cy + 365, 140 + bw_fill, cy + 415], radius=25, fill="#FF5A45")

            draw.text((W // 2, cy + 520), "Loud Brand Boxes =", font=F_MED, fill="#FAF6F0", anchor="mm")
            draw.text((W // 2, cy + 590), "Instant Brain Clutter", font=F_MED, fill="#D5C8B8", anchor="mm")
            draw.text((W // 2, cy + 695), "Even 48 hours after cleaning", font=F_BODY, fill="#9C8F82", anchor="mm")

        # BEAT 2 (b1 -> b2): Animated Before ❌ vs After ✅ Card Slide
        elif t < b2:
            lt = t - b1
            e1 = ease_out_cubic(lt / 0.7)
            e2 = ease_out_cubic(max(0.0, (lt - 1.4) / 0.7))

            # Card 1 slides from left
            x1 = int(72 - (1.0 - e1) * 420)
            draw.rounded_rectangle([x1, 280, x1 + W - 144, 620], radius=36, fill="#281918", outline="#6E2E2A", width=3)
            draw.text((x1 + 56, 355), "BEFORE  ❌", font=F_PILL, fill="#FF6B57")
            draw.text((x1 + 56, 425), "20 Clashing Cardboard Boxes", font=F_MED, fill="#FAF6F0")
            draw.text((x1 + 56, 505), "Stale cereal, hidden expiration dates, wasted space", font=F_BODY, fill="#CBB8B4")

            # Card 2 slides from right
            x2 = int(72 + (1.0 - e2) * 420)
            draw.rounded_rectangle([x2, 680, x2 + W - 144, 1060], radius=36, fill="#162620", outline="#3E7A61", width=3)
            draw.text((x2 + 56, 755), "THE DECANTING RULE  ✅", font=F_PILL, fill="#6EE7B7")
            draw.text((x2 + 56, 825), "1 Uniform Clear Palette", font=F_MED, fill="#FAF6F0")
            draw.text((x2 + 56, 905), "See every staple at a glance + airtight freshness", font=F_BODY, fill="#B9D8CA")
            draw.text((x2 + 56, 975), "Saves 30% shelf space instantly", font=F_BODY, fill="#6EE7B7")

        # BEAT 3 (b2 -> b3): Floating Vtopmart 24-Piece Showcase + Animated 4.7★ Counter
        elif t < b3:
            lt = t - b2
            e = ease_out_cubic(lt / 0.75)
            float_y = int(math.sin(lt * 2.6) * 12)
            iy = int(250 + (1.0 - e) * 160 + float_y)

            # Soft frame behind product
            draw.rounded_rectangle([154, iy - 6, 154 + 772, iy + 766], radius=44, fill="#2A241F", outline="#E5956E", width=4)
            canvas.paste(img_vtop, (160, iy), img_vtop)

            # Animated rating counter pill
            rating_val = 4.7 * ease_out_cubic(min(1.0, lt / 1.4))
            rev_val = int(29000 * ease_out_cubic(min(1.0, lt / 1.6)))
            draw.rounded_rectangle([120, 1065, W - 120, 1210], radius=32, fill="#FDF3E3")
            draw.text((W // 2, 1112), f"★ {rating_val:.1f}  •  {rev_val:,}+ AMAZON REVIEWS", font=F_PILL, fill="#9A5B13", anchor="mm")
            draw.text((W // 2, 1166), "Vtopmart 24-Piece Airtight Pantry Set", font=F_SMALL, fill="#181512", anchor="mm")

        # BEAT 4 (b3 -> b4): Dual Split-Screen Slide-In (Fridge Bins + Can Dispenser)
        elif t < b4:
            lt = t - b3
            e1 = ease_out_cubic(lt / 0.65)
            e2 = ease_out_cubic(max(0.0, (lt - 0.6) / 0.65))

            lx = int(72 - (1.0 - e1) * 450)
            draw.rounded_rectangle([lx - 4, 280, lx + 444, 830], radius=36, fill="#1E1B18", outline="#3D362F", width=3)
            canvas.paste(img_bins, (lx, 286), img_bins)
            draw.text((lx + 220, 758), "6-Pack Fridge Bins", font=F_SMALL, fill="#FAF6F0", anchor="mm")
            draw.text((lx + 220, 800), "SPACE SAVER · 4.7★", font=F_SMALL, fill="#6EE7B7", anchor="mm")

            rx = int(W - 72 - 440 + (1.0 - e2) * 450)
            draw.rounded_rectangle([rx - 4, 340, rx + 444, 890], radius=36, fill="#1E1B18", outline="#3D362F", width=3)
            canvas.paste(img_cans, (rx, 346), img_cans)
            draw.text((rx + 220, 818), "Can Dispenser (2-Pack)", font=F_SMALL, fill="#FAF6F0", anchor="mm")
            draw.text((rx + 220, 860), "UNDER $25 · 4.6★", font=F_SMALL, fill="#E5956E", anchor="mm")

            draw.rounded_rectangle([120, 960, W - 120, 1120], radius=32, fill="#1E1A17", outline="#E5956E", width=3)
            draw.text((W // 2, 1018), "ZERO EXPIRED FOOD IN THE BACK", font=F_PILL, fill="#FAF6F0", anchor="mm")
            draw.text((W // 2, 1072), "Complete 3-Piece Sunday Reset System", font=F_BODY, fill="#D4C7B8", anchor="mm")

        # BEAT 5 (b4 -> end): Pulsing CTA + Comment Prompt
        else:
            lt = t - b4
            pulse = 1.0 + 0.03 * math.sin(lt * 8.0)
            draw.rounded_rectangle([80, 310, W - 80, 1130], radius=44, fill="#1F1B18", outline="#E5956E", width=4)
            draw.text((W // 2, 430), "WOULD YOU TRY THIS", font=F_BIG, fill="#FAF6F0", anchor="mm")
            draw.text((W // 2, 520), "THIS SUNDAY?", font=F_BIG, fill="#E5956E", anchor="mm")
            draw.text((W // 2, 650), "Comment YES or NO below 👇", font=F_MED, fill="#D5C9BC", anchor="mm")

            bw_cta = int(760 * pulse)
            bh_cta = int(124 * pulse)
            draw.rounded_rectangle(
                [(W - bw_cta) // 2, 770 - bh_cta // 2, (W + bw_cta) // 2, 770 + bh_cta // 2],
                radius=62,
                fill="#B84A27",
            )
            draw.text((W // 2, 770), "SUNDAY RESET GUIDE IN BIO →", font=F_PILL, fill="#FFFFFF", anchor="mm")
            draw.text((W // 2, 960), "tidynest-finds-515f.vercel.app/links", font=F_BODY, fill="#6EE7B7", anchor="mm")

        # Bottom brand watermark
        draw.text((W // 2, 1840), "TidyNest Finds  •  tidynest-finds-515f.vercel.app/links", font=F_SMALL, fill="#8D8176", anchor="mm")

        proc.stdin.write(canvas.tobytes())

    proc.stdin.close()
    proc.wait()

    # Final composite: Burn Hormozi captions + mix 11% lo-fi music + 100% voiceover
    out_mp4 = OUT_DIR / "motion-ep2-chinese-decanting-rule.mp4"
    ass_escaped = ass_path.as_posix().replace(":", r"\:")
    subprocess.run(
        [
            FFMPEG, "-y",
            "-i", str(raw_video),
            "-i", str(vo_mp3),
            "-i", str(music_wav),
            "-filter_complex",
            f"[0:v]subtitles='{ass_escaped}'[v];"
            "[1:a]volume=1.0[vo];[2:a]volume=0.11[bg];[vo][bg]amix=inputs=2:duration=first:dropout_transition=2[a]",
            "-map", "[v]", "-map", "[a]",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
            "-c:a", "aac", "-b:a", "192k",
            "-shortest", "-movflags", "+faststart",
            str(out_mp4),
        ],
        check=True,
        capture_output=True,
    )
    print(f"BUILT_MOTION_SHORT: {out_mp4} ({out_mp4.stat().st_size} bytes, {total_dur:.1f}s)")

    # Upload directly to YouTube Shorts
    token_data = urllib.parse.urlencode({
        "client_id": CLIENT_ID,
        "client_secret": CLIENT_SECRET,
        "refresh_token": REFRESH_TOKEN,
        "grant_type": "refresh_token",
    }).encode("utf-8")
    req = urllib.request.Request("https://oauth2.googleapis.com/token", data=token_data, method="POST")
    with urllib.request.urlopen(req, timeout=20) as resp:
        access_token = json.loads(resp.read().decode("utf-8"))["access_token"]

    title = "Why Your Pantry Gets Messy in 48 Hours (The Decanting Rule) ✨ #shorts"
    description = (
        "The Asian 'Decanting Rule' (去包装) removes visual noise from loud brand boxes so your kitchen stays calm and organized.\n\n"
        "✨ Shop the 3-Piece Sunday Fridge & Pantry Reset Guide (Vtopmart 24-Piece Set + Clear Fridge Bins + Can Dispenser):\n"
        "👉 https://tidynest-finds-515f.vercel.app/collections/sunday-fridge-pantry-reset-essentials\n\n"
        "🏠 Browse all 19 curated Amazon home finds:\n"
        "👉 https://tidynest-finds-515f.vercel.app/links\n\n"
        "Would you try the Decanting Rule this Sunday? Comment YES or NO below!\n\n"
        "As an Amazon Associate I earn from qualifying purchases.\n"
        "#shorts #pantryorganization #sundayreset #kitchenorganization #minimalisthome #amazonfinds #fridgereset"
    )

    metadata = json.dumps({
        "snippet": {
            "title": title[:100],
            "description": description,
            "tags": ["shorts", "pantryorganization", "sundayreset", "kitchenorganization", "minimalisthome", "amazonfinds"],
            "categoryId": "26",
            "defaultLanguage": "en",
            "defaultAudioLanguage": "en-US",
        },
        "status": {
            "privacyStatus": "public",
            "selfDeclaredMadeForKids": False,
        },
    }).encode("utf-8")

    init_req = urllib.request.Request(
        "https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status",
        data=metadata,
        headers={
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json; charset=UTF-8",
            "X-Upload-Content-Length": str(out_mp4.stat().st_size),
            "X-Upload-Content-Type": "video/mp4",
        },
        method="POST",
    )
    with urllib.request.urlopen(init_req, timeout=30) as init_resp:
        upload_url = init_resp.headers.get("Location")

    video_bytes = out_mp4.read_bytes()
    put_req = urllib.request.Request(
        upload_url,
        data=video_bytes,
        headers={"Content-Type": "video/mp4", "Content-Length": str(len(video_bytes))},
        method="PUT",
    )
    with urllib.request.urlopen(put_req, timeout=180) as put_resp:
        res = json.loads(put_resp.read().decode("utf-8"))

    vid = res["id"]
    print(f"PUBLISHED_MOTION_SHORT: https://youtube.com/shorts/{vid}")

    pub = json.loads(PUBLISHED_PATH.read_text(encoding="utf-8"))
    pub.setdefault("published", []).append({
        "asin": "COL-SUNDAY-FRIDGE-RESET",
        "slug": "sunday-fridge-pantry-reset-essentials",
        "youtubeVideoId": vid,
        "engine": "pure-code-motion-graphics-lofi",
        "publishedAt": datetime.now(timezone.utc).isoformat(),
    })
    PUBLISHED_PATH.write_text(json.dumps(pub, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
