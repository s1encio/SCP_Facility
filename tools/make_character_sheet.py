#!/usr/bin/env python3
"""Builds docs/characters.png and docs/scps.png from the generated sprites."""
from PIL import Image, ImageDraw, ImageFont

f = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 17)
roles = [('dclass', 'D-Class'), ('researcher', 'Researcher'), ('janitor', 'Janitor'), ('guard', 'Guard'),
         ('engineer', 'Engineer'), ('doctor', 'Doctor'), ('employee', 'Ethics'), ('mtf_e11', 'Epsilon-11'),
         ('mtf_eta10', 'Eta-10'), ('mtf_b7', 'Beta-7'), ('mtf_e9', 'Epsilon-9'), ('mtf_n7', 'Nu-7')]
W = 150
c = Image.new('RGBA', (W * len(roles), 30 + W * 3 + 100), (118, 122, 116, 255))
d = ImageDraw.Draw(c)
for i, (r, l) in enumerate(roles):
    d.text((i * W + W / 2 - d.textlength(l, font=f) / 2, 6), l, fill=(240, 238, 232), font=f)
    for j, v in enumerate('sen'):
        im = Image.open(f'assets/people/{r}_{(i + j) % 4}_{v}.png').resize((W, W), Image.LANCZOS)
        c.paste(im, (i * W, 30 + j * W), im)
y = 30 + 3 * W
k = 0
d.text((10, y + 30), "Variants", fill=(240, 238, 232), font=f)
for r in ['dclass', 'researcher', 'doctor', 'engineer', 'janitor', 'employee']:
    for v in range(4):
        im = Image.open(f'assets/people/{r}_{v}_s.png').resize((74, 74), Image.LANCZOS)
        c.paste(im, (110 + k * 74, y + 16), im)
        k += 1
c.save('docs/characters.png')
ids = [('173', 'SCP-173'), ('106', 'SCP-106'), ('096', 'SCP-096'), ('049', 'SCP-049'), ('131', 'SCP-131'),
       ('999', 'SCP-999'), ('500', 'SCP-500'), ('529', 'SCP-529'), ('unknown', 'Unknown')]
c = Image.new('RGBA', (192 * len(ids), 192 + 30 + 170), (118, 122, 116, 255))
d = ImageDraw.Draw(c)
for i, (n, l) in enumerate(ids):
    d.text((i * 192 + 96 - d.textlength(l, font=f) / 2, 6), l, fill=(240, 238, 232), font=f)
    im = Image.open(f'assets/anomalies/{n}.png')
    c.paste(im, (i * 192, 30), im)
im = Image.open('assets/anomalies/914.png').crop((0, 290, 448, 448))
c.paste(im, (20, 30 + 192 + 6), im)
d.text((490, 300), "SCP-914", fill=(240, 238, 232), font=f)
c.save('docs/scps.png')
