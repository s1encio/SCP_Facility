"""Model sheet for one anomaly: big render, silhouette, menu portrait, in-game size and palette.

    python3 tools/make_sheet.py 173 "#464440" "#9E1210" "#3C7044" "#4A2A1A"
"""
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
FONT = ImageFont.truetype("/usr/share/fonts/opentype/inter/Inter-Regular.otf", 11)


def main(sid, colours):
    spr = Image.open(ROOT / f"assets/anomalies/{sid}.png").convert("RGBA")
    sheet = Image.new("RGB", (1100, 640), (234, 232, 227))
    d = ImageDraw.Draw(sheet)
    d.text((20, 10), f"SCP-{sid} - game model", fill=(30, 30, 30), font=FONT)

    big = Image.new("RGBA", (576, 576), (110, 110, 108, 255))
    big.alpha_composite(spr.resize((576, 576), Image.LANCZOS))
    sheet.paste(big.convert("RGB"), (20, 40))

    d.text((620, 10), "silhouette", fill=(30, 30, 30), font=FONT)
    a = np.asarray(spr)[:, :, 3] > 150
    sil = Image.fromarray(np.where(a, 20, 234).astype(np.uint8)).convert("RGB")
    sheet.paste(sil.resize((288, 288), Image.NEAREST), (620, 40))

    pp = ROOT / f"assets/ui/portrait_{sid}.png"
    if pp.exists():                      # only the big humanoids have menu art
        por = Image.open(pp).convert("RGB")
        por.thumbnail((200, 200))
        sheet.paste(por, (880, 40))
        d.text((880, 46 + por.height), "menu / loading art", fill=(30, 30, 30), font=FONT)

    small = Image.new("RGBA", (128, 128), (58, 60, 62, 255))
    small.alpha_composite(spr.resize((128, 128), Image.LANCZOS))
    sheet.paste(small.convert("RGB"), (620, 360))
    d.text((620, 500), "in-game size", fill=(30, 30, 30), font=FONT)

    for i, c in enumerate(colours):
        y = 360 + i * 55
        d.rectangle((800, y, 840, y + 40), fill=c, outline=(90, 90, 90))
        d.text((850, y + 13), c.upper(), fill=(30, 30, 30), font=FONT)
    out = ROOT / f"docs/scp{sid}_sheet.png"
    sheet.save(out)
    print(out)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
