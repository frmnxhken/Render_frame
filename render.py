"""Render HTML PMV (GSAP) jadi MP4.  Pakai: python render.py file.html [--portrait]"""
import argparse, base64, pathlib, re, subprocess, tempfile
from playwright.sync_api import sync_playwright

ap = argparse.ArgumentParser()
ap.add_argument("html")
ap.add_argument("--portrait", action="store_true", help="1080x1920 (default 1440x1080, 4:3)")
ap.add_argument("--fps", type=int, default=60)
ap.add_argument("--seconds", type=float, help="render sebagian aja buat tes")
ap.add_argument("-o", "--out", default="hasil.mp4")
a = ap.parse_args()

src = pathlib.Path(a.html).resolve()
m = re.search(r'<audio id="audio"[^>]*base64,([^"]+)', src.read_text(encoding="utf-8"))
audio = pathlib.Path(tempfile.gettempdir()) / "audio_render.mp3"
audio.write_bytes(base64.b64decode(m.group(1)))

w, h = (720, 1280) if a.portrait else (960, 720)
with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page(viewport={"width": w, "height": h}, device_scale_factor=1.5)
    page.goto(src.as_uri(), wait_until="networkidle")
    page.add_style_tag(content="#hud{display:none!important}")
    page.evaluate("""async () => {
        await document.fonts.ready;
        await Promise.all([...document.images].map(i => i.decode().catch(() => {})));
    }""")
    total = int((a.seconds or page.evaluate("END")) * a.fps)
    ff = subprocess.Popen(
        ["ffmpeg", "-y", "-loglevel", "error",
         "-f", "image2pipe", "-framerate", str(a.fps), "-i", "-",
         "-i", str(audio),
         "-c:v", "libx264", "-preset", "slow", "-crf", "18", "-pix_fmt", "yuv420p",
         "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", a.out],
        stdin=subprocess.PIPE)
    for i in range(total):
        page.evaluate("t => { masterTL.time(t) }", i / a.fps)
        ff.stdin.write(page.screenshot(type="jpeg", quality=95))
        if i % a.fps == 0:
            print(f"\r{i}/{total} frame", end="", flush=True)
    ff.stdin.close()
    ff.wait()
    browser.close()
print("\nSelesai:", a.out)
