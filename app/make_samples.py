"""
Turns the fake letters in eval/dataset.json into PNG images,
so the evaluation tests the full pipeline (OCR + LLM), like a real scan.

Run once:  python app/make_samples.py
           python app/make_samples.py --holdout
"""
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

FONT = ImageFont.truetype(r"C:\Windows\Fonts\arial.ttf", 30)
SET = "holdout" if "--holdout" in sys.argv else "eval"
DATA_FILE = "eval/holdout.json" if SET == "holdout" else "eval/dataset.json"
OUT_DIR = Path(f"samples/{SET}")
OUT_DIR.mkdir(parents=True, exist_ok=True)

letters = json.loads(Path(DATA_FILE).read_text(encoding="utf-8"))

for letter in letters:
    img = Image.new("RGB", (1240, 1000), "white")   # roughly an A4 page width
    draw = ImageDraw.Draw(img)
    y = 80
    for line in letter["text"].split("\n"):
        draw.text((90, y), line, fill="black", font=FONT)
        y += 44
    path = OUT_DIR / f"{letter['id']}.png"
    img.save(path)
    print("created", path)
