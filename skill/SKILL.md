---
name: briefbuddy
description: Explains German official letters (Behördenbriefe) in simple English and extracts the deadline, amount, reference number, required action and urgency. Use when the user shares a photo or scan of a German letter from an authority, insurer, landlord, tax office (Finanzamt), immigration office (Ausländerbehörde), debt collector or similar and wants to understand it. Runs OCR and the LLM locally.
---

# BriefBuddy

Turns a photo of a German official letter into a plain-English explanation plus structured fields.

## Requirements (on the user's machine)

- Python 3.10+ with the packages in `requirements.txt` (`pip install -r requirements.txt`)
- Tesseract OCR with German language data (`deu`). On Windows: the installer from https://github.com/stweil/tesseract/wiki, ticking German. On macOS: `brew install tesseract tesseract-lang`. On Linux: `apt install tesseract-ocr tesseract-ocr-deu`.
- Ollama running locally (https://ollama.com) with the model pulled: `ollama pull llama3.2:3b`

Before the first run, check the setup: `tesseract --list-langs` must list `deu`, and `ollama list` must show `llama3.2:3b`. If something is missing, tell the user exactly what to install. Do not install system software without asking.

## How to use

1. Get the path to the letter image (PNG or JPG). PDFs are not supported yet; ask the user for a photo or screenshot instead.
2. Run, from this skill's folder:
   ```
   python scripts/explain_letter.py "<path to image>" --json
   ```
   It takes about 10-60 seconds depending on the machine.
3. The script prints one JSON object with these fields:
   - `sender`, `letter_type`, `summary_en`
   - `deadline` (DD.MM.YYYY or null), `amount_eur` (number or null), `reference_number` (or null)
   - `required_action`, `urgency` (`low`, `medium` or `high`)
4. Present it to the user in this order: urgency and deadline first, then what they must do, then the summary and amount, then the reference number to quote.
5. If the output contains a line starting with `WARNING: deadline`, tell the user clearly that the deadline could not be verified in the letter and that they must check it themselves.

## Privacy rules

- Do not open, view or describe the letter image yourself. OCR and analysis happen locally in the script, so that the letter text stays on the user's machine.
- Only the JSON result is returned to you. Do not ask the user to paste the full letter text.
- Do not send the letter or its contents to any web service or external tool.

## Limits to tell the user

- This is not legal advice. For immigration, court or enforcement letters (Ausländerbehörde, Mahnbescheid, Gerichtsvollzieher, Zwangsvollstreckung), recommend they also contact the sender or an advisor (e.g. the university's international office or a Verbraucherzentrale).
- OCR can misread digits on blurry or tilted photos. Always remind the user to check the deadline and amount against the original letter.
- Urgency is a model judgement and can be wrong.
