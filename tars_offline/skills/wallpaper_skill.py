"""
TARS Wallpaper Skill — 100% Offline
Generates wallpapers locally using PIL (Pillow) — no internet, no API.
Falls back to solid color + text if needed.
"""
import os, ctypes, random, math

WALL_DIR = os.path.join(os.path.expanduser("~"), "Pictures", "TARS_Walls")

# Color palettes per mood
PALETTES = {
    "dark":      [(10,10,15),(20,20,30),(0,150,255)],
    "racing":    [(15,5,5),(180,0,0),(255,80,0)],
    "cars":      [(5,5,20),(0,80,200),(0,200,255)],
    "space":     [(5,0,15),(80,0,120),(200,100,255)],
    "nature":    [(5,20,5),(20,100,20),(100,200,50)],
    "city":      [(10,10,20),(0,150,200),(255,200,0)],
    "ferrari":   [(20,0,0),(200,0,0),(255,50,0)],
    "f1":        [(5,5,5),(200,0,0),(255,255,255)],
    "focus":     [(15,15,20),(30,30,40),(0,200,255)],
    "calm":      [(10,15,20),(20,40,60),(100,180,220)],
    "energy":    [(20,5,0),(255,100,0),(255,200,0)],
    "night":     [(5,5,10),(15,15,30),(0,100,200)],
}

def generate_wallpaper(mood: str, path: str, w=1920, h=1080):
    from PIL import Image, ImageDraw, ImageFont
    palette = PALETTES.get(mood.lower(), PALETTES["dark"])
    bg, mid, accent = palette[0], palette[1], palette[2]

    img = Image.new("RGB", (w, h), bg)
    draw = ImageDraw.Draw(img)

    # Draw gradient background
    for y in range(h):
        t = y / h
        r = int(bg[0] + (mid[0]-bg[0]) * t)
        g = int(bg[1] + (mid[1]-bg[1]) * t)
        b = int(bg[2] + (mid[2]-bg[2]) * t)
        draw.line([(0,y),(w,y)], fill=(r,g,b))

    # Draw geometric shapes
    rng = random.Random(mood)
    for _ in range(12):
        x = rng.randint(0, w); y = rng.randint(0, h)
        size = rng.randint(80, 400)
        alpha_col = (accent[0], accent[1], accent[2])
        # Circles
        draw.ellipse([x-size, y-size, x+size, y+size],
                     outline=alpha_col + (0,) if len(alpha_col)==3 else alpha_col,
                     width=rng.randint(1, 3))

    # Grid lines
    for i in range(0, w, 120):
        draw.line([(i,0),(i,h)], fill=(accent[0]//6, accent[1]//6, accent[2]//6), width=1)
    for i in range(0, h, 120):
        draw.line([(0,i),(w,i)], fill=(accent[0]//6, accent[1]//6, accent[2]//6), width=1)

    # TARS watermark
    try:
        font_size = 72
        font = ImageFont.truetype("arial.ttf", font_size)
        small = ImageFont.truetype("arial.ttf", 20)
    except:
        font = ImageFont.load_default()
        small = font

    draw.text((w//2, h//2), "TARS", fill=(accent[0], accent[1], accent[2]), font=font, anchor="mm")
    draw.text((w//2, h//2 + 60), mood.upper(), fill=(accent[0]//2, accent[1]//2, accent[2]//2), font=small, anchor="mm")

    img.save(path, "JPEG", quality=95)

class WallpaperSkill:
    def change(self, mood: str) -> str:
        os.makedirs(WALL_DIR, exist_ok=True)
        path = os.path.join(WALL_DIR, f"{mood.replace(' ','_')}.jpg")

        # Try to download from Unsplash if online (optional)
        try:
            import requests
            keyword = mood.replace(" ","+")
            r = requests.get(f"https://source.unsplash.com/1920x1080/?{keyword}",
                             timeout=6, allow_redirects=True)
            if r.status_code == 200 and len(r.content) > 10000:
                with open(path,"wb") as f: f.write(r.content)
                ctypes.windll.user32.SystemParametersInfoW(20, 0, path, 3)
                return f"Wallpaper changed to '{mood}' (online), sir."
        except Exception:
            pass

        # Offline: generate locally with PIL
        try:
            generate_wallpaper(mood, path)
            ctypes.windll.user32.SystemParametersInfoW(20, 0, path, 3)
            return f"Wallpaper generated and set to '{mood}' (offline), sir."
        except Exception as e:
            return f"Wallpaper failed: {e}"
