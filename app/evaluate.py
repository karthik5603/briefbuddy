"""
Scores BriefBuddy on the fake letters in eval/dataset.json.

Run:  python app/evaluate.py           (full pipeline: image -> OCR -> LLM)
      python app/evaluate.py --no-ocr  (give the LLM the clean text, skip OCR)
      python app/evaluate.py --holdout (letters the prompt was never tuned on)

Comparing both runs shows whether mistakes come from OCR or from the LLM.
"""
import csv
import json
import sys
import time
from pathlib import Path

from explain_letter import MODEL, explain_letter, read_letter

FIELDS = ["deadline", "amount_eur", "reference_number", "urgency"]


def same(field, expected, got):
    """Is the model's answer correct for this field?"""
    if expected is None or got is None:
        return expected is None and got is None
    if field == "amount_eur":
        return abs(float(expected) - float(got)) < 0.01
    if field == "reference_number":
        # ignore spaces and case: "65 150603 C 512" == "65150603c512"
        return str(expected).replace(" ", "").lower() == str(got).replace(" ", "").lower()
    return str(expected).strip() == str(got).strip()


def main():
    use_ocr = "--no-ocr" not in sys.argv
    data_set = "holdout" if "--holdout" in sys.argv else "eval"
    data_file = "eval/holdout.json" if data_set == "holdout" else "eval/dataset.json"
    letters = json.loads(Path(data_file).read_text(encoding="utf-8"))
    correct = {f: 0 for f in FIELDS}
    rows = []

    print(f"Set: {data_set} | Model: {MODEL} | OCR: {'on' if use_ocr else 'off'} | Letters: {len(letters)}\n")

    for letter in letters:
        start = time.time()
        text = read_letter(f"samples/{data_set}/{letter['id']}.png") if use_ocr else letter["text"]
        info = explain_letter(text).model_dump()
        seconds = round(time.time() - start, 1)

        row = {"id": letter["id"], "seconds": seconds}
        marks = []
        for f in FIELDS:
            ok = same(f, letter["expected"][f], info[f])
            correct[f] += ok
            row[f"{f}_expected"] = letter["expected"][f]
            row[f"{f}_got"] = info[f]
            row[f"{f}_ok"] = ok
            marks.append(f"{f}={'OK ' if ok else 'XX '}")
        rows.append(row)
        print(f"{letter['id']} ({seconds}s): " + "  ".join(marks))
        for f in FIELDS:
            if not row[f"{f}_ok"]:
                print(f"    {f}: expected {letter['expected'][f]!r}, got {info[f]!r}")

    n = len(letters)
    print("\n=== RESULTS ===")
    for f in FIELDS:
        print(f"{f:18} {correct[f]}/{n}  ({correct[f] / n:.0%})")

    out = Path(f"eval/results_{data_set}_{MODEL.replace(':', '-')}_{'ocr' if use_ocr else 'no-ocr'}.csv")
    with out.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    print(f"\nDetails saved to {out}")


if __name__ == "__main__":
    main()
