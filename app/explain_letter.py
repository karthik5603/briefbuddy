"""
BriefBuddy - step 2 (v2: few-shot prompt)
Photo of a German letter -> OCR text -> local LLM -> structured explanation.

Run:  python app/explain_letter.py              (uses samples/test.png)
      python app/explain_letter.py samples/other.png
      python app/explain_letter.py letter.png --json   (only the result, used by the skill)
"""
import json
import re
import sys
from datetime import date
from pathlib import Path
from typing import Literal, Optional

import ollama
import pytesseract
from PIL import Image
from pydantic import BaseModel, Field

WINDOWS_TESSERACT = Path(r"C:\Program Files\Tesseract-OCR\tesseract.exe")
if WINDOWS_TESSERACT.exists():
    pytesseract.pytesseract.tesseract_cmd = str(WINDOWS_TESSERACT)
# on macOS/Linux, Tesseract is found on the PATH
MODEL = "llama3.2:3b"


# 1. The shape of the answer we want from the LLM.
class LetterInfo(BaseModel):
    sender: str = Field(description="Organisation that sent the letter")
    letter_type: str = Field(description="Type of letter, in ENGLISH, e.g. 'payment reminder'")
    summary_en: str = Field(description="2-3 sentences in simple English. Mention the amount and deadline if there are any.")
    deadline: Optional[str] = Field(description="Deadline exactly as written in the letter (DD.MM.YYYY), or null")
    amount_eur: Optional[float] = Field(description="Amount of money to pay in EUR, or null")
    reference_number: Optional[str] = Field(description="Customer number, Aktenzeichen or similar, or null")
    required_action: str = Field(description="What the reader must do, in simple English, including amount and deadline")
    urgency: Literal["low", "medium", "high"]


# 2. Instructions + ONE worked example (few-shot prompting).
#    The example letter is different from the test letter on purpose,
#    so the model learns the STYLE of a good answer, not the content.
SYSTEM_PROMPT = """You help international students in Germany understand official German letters.
Rules:
- Write every text field in simple ENGLISH, never in German.
- Only use information that is actually in the letter. If something is missing, use null.
- summary_en: 2-3 sentences. Say who wrote, what they want, and mention amount and deadline.
- reference_number: German letters label it in many ways, e.g. Kundennummer, Steuernummer,
  Aktenzeichen, Versichertennummer, Mitgliedsnummer, Vorgangsnummer, Beitragsnummer,
  Versicherungsnummer, Mietvertragsnummer. Return ONLY the number itself, without the label.
- If there is no deadline or amount, return JSON null (not the text "null").
- urgency:
  high   = deadline within 7 days, OR legal consequences (Mahnbescheid, Vollstreckung, Pfändung, court)
  medium = something must be done or paid by a deadline more than 7 days away
  low    = information only, nothing to do
  A normal bill, tax assessment or fine with a deadline is medium, not high.
  A request to send a document or attend an appointment is medium, not low.
"""

EXAMPLE_LETTER = """ARD ZDF Deutschlandradio Beitragsservice
Beitragsnummer: 512 893 774
Zahlungsaufforderung
Für den Zeitraum 01.10.2026 bis 31.12.2026 ist ein Betrag von 55,08 EUR fällig.
Bitte zahlen Sie bis zum 15.01.2027."""

EXAMPLE_ANSWER = {
    "sender": "ARD ZDF Deutschlandradio Beitragsservice",
    "letter_type": "payment request (broadcasting fee)",
    "summary_en": "The broadcasting fee service (often called GEZ) asks you to pay the TV and radio fee "
                  "for October to December 2026. You need to pay 55.08 EUR by 15.01.2027.",
    "deadline": "15.01.2027",
    "amount_eur": 55.08,
    "reference_number": "512 893 774",
    "required_action": "Transfer 55.08 EUR to the Beitragsservice by 15.01.2027, using your Beitragsnummer as reference.",
    "urgency": "medium",
}


# 3. OCR: read the German text from the image.
def read_letter(image_path: str) -> str:
    text = pytesseract.image_to_string(Image.open(image_path), lang="deu")
    lines = [line.strip() for line in text.splitlines()]
    return "\n".join(line for line in lines if len(line) > 3)


# 4. LLM: explain the letter and fill in the fields.
def explain_letter(letter_text: str) -> LetterInfo:
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT + f"\nToday's date is {date.today():%d.%m.%Y}."},
        # the worked example: a fake user question + the ideal answer
        {"role": "user", "content": f"LETTER:\n{EXAMPLE_LETTER}"},
        {"role": "assistant", "content": json.dumps(EXAMPLE_ANSWER, ensure_ascii=False)},
        # the real letter
        {"role": "user", "content": f"LETTER:\n{letter_text}"},
    ]
    response = ollama.chat(
        model=MODEL,
        messages=messages,
        format=LetterInfo.model_json_schema(),
        options={"temperature": 0},
    )
    return clean_up(LetterInfo.model_validate_json(response.message.content))


# 5. Cleanup: fix small formatting mistakes the model makes.
#    Rules in code are 100% reliable - don't ask the LLM for what code can do.
EMPTY_VALUES = {"", "null", "none", "n/a", "-"}


def clean_up(info: LetterInfo) -> LetterInfo:
    # the word "null" instead of a real empty value
    for field in ("deadline", "reference_number"):
        value = getattr(info, field)
        if value is not None and value.strip().lower() in EMPTY_VALUES:
            setattr(info, field, None)
    # "Aktenzeichen: 26-1234567-0-3" -> "26-1234567-0-3"
    if info.reference_number and ":" in info.reference_number:
        info.reference_number = info.reference_number.split(":")[-1].strip()
    return info


# 6. Sanity check: did the model invent a deadline that isn't in the letter?
def check_deadline(info: LetterInfo, letter_text: str) -> None:
    if info.deadline and info.deadline not in letter_text:
        print(f"WARNING: deadline '{info.deadline}' not found in the letter text - check it manually!")


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    json_only = "--json" in sys.argv
    image_path = args[0] if args else "samples/test.png"

    if not json_only:
        print("Reading letter with OCR...")
    text = read_letter(image_path)
    if not json_only:
        print("-" * 50)
        print(text)
        print("-" * 50)
        print("Asking the LLM (this can take 20-60 seconds on a laptop)...")

    info = explain_letter(text)
    print(json.dumps(info.model_dump(), indent=2, ensure_ascii=False))
    check_deadline(info, text)
