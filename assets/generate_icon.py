"""Generate a simple icon for KIIP Snipping Tool.

Run:  python assets/generate_icon.py
Requires: pip install Pillow
"""

try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError:
    print("Pillow not installed. Run: pip install Pillow")
    raise SystemExit(1)

import os

SIZE = 256
img = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
draw = ImageDraw.Draw(img)

# Blue circle background
draw.ellipse([16, 16, SIZE - 16, SIZE - 16], fill=(0, 100, 220, 240))

# White scissors / snip icon (simplified)
# Draw a "K" letter for KIIP
try:
    font = ImageFont.truetype("segoeui.ttf", 140)
except OSError:
    font = ImageFont.load_default()

bbox = draw.textbbox((0, 0), "K", font=font)
tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
x = (SIZE - tw) // 2 - bbox[0]
y = (SIZE - th) // 2 - bbox[1]
draw.text((x, y), "K", fill=(255, 255, 255), font=font)

# Save as ICO
out = os.path.join(os.path.dirname(__file__), "icon.ico")
img.save(out, format="ICO", sizes=[(256, 256), (128, 128), (64, 64), (48, 48), (32, 32), (16, 16)])
print(f"Icon saved: {out}")
