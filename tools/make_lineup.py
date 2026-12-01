"""All anomaly sprites side by side at true relative scale -> docs/scp_lineup.png."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
FONT = ImageFont.truetype("/usr/share/fonts/opentype/inter/Inter-Regular.otf", 11)
# id: world width the sprite was rendered at (see MODELS in gen_anomalies.py)
WIDTHS = {"173": 1.15, "106": 1.25, "096": 1.55, "049": 1.3, "682": 1.95, "131": 1.1, "999": 1.1,
          "529": 1.0, "500": 1.1}
FEET_AT = {"999": 0.78, "682": 0.8}
PX = 300            # pixels per world unit
FEET = 0.93         # feet row as a fraction of sprite height
W, H, GROUND = 3200, 420, 400

img = Image.new("RGBA", (W, H), (68, 68, 66, 255))
d = ImageDraw.Draw(img)
total = sum(WIDTHS.values())
left = 0.0
for i, (sid, w) in enumerate(WIDTHS.items()):
    spr = Image.open(ROOT / f"assets/anomalies/{sid}.png").convert("RGBA")
    size = int(w * PX)
    spr = spr.resize((size, size), Image.LANCZOS)
    cx = int((left + w / 2) / total * (W - 40)) + 20   # slots sized by model width
    left += w
    img.alpha_composite(spr, (cx - size // 2, int(GROUND - size * FEET_AT.get(sid, FEET))))  # clips at top if needed
    d.text((cx, GROUND + 8), f"SCP-{sid}", fill=(220, 220, 215), font=FONT, anchor="mt")
d.line((10, GROUND, W - 10, GROUND), fill=(150, 150, 145), width=1)
img.convert("RGB").save(ROOT / "docs/scp_lineup.png")
print("docs/scp_lineup.png")
