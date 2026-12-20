"""
BriefBuddy - step 2
Photo of a German letter -> OCR text -> local LLM -> structured explanation.

Run:  python app\explain_letter.py              (uses samples/test.png)
      python app\explain_letter.py samples\other.png
"""
import json
import sys
from typing import Literal, Optional

import ollama
import pytesseract
from PIL import Image
from pydantic import BaseModel, Field

pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
MODEL = "llama3.2:3b"


# 1. The shape of the answer we want from the LLM.
#    Pydantic turns this into a JSON schema, and Ollama forces the model to follow it.
class LetterInfo(BaseModel):
    sender: str = Field(description="Organisation that sent the letter")
    letter_type: str = Field(description="Type of letter in English, e.g. payment reminder, tax request")
    summary_en: str = Field(description="2-3 sentence explanation in simple English")
    deadline: Optional[str] = Field(description="Deadline exactly as written in the letter (DD.MM.YYYY), or null")
    amount_eur: Optional[float] = Field(description="Amount of money to pay in EUR, or null")
    reference_number: Optional[str] = Field(description="Customer number, Aktenzeichen or similar, or null")
    required_action: str = Field(description="What the reader must do, in simple English")
    urgency: Literal["low", "medium", "high"]


# 2. OCR: read the German text from the image.
def read_letter(image_path: str) -> str:
    text = pytesseract.image_to_string(Image.open(image_path), lang="deu")
    # Drop empty lines and very short junk lines (stray marks, status bars)
    lines = [line.strip() for line in text.splitlines()]
    return "\n".join(line for line in lines if len(line) > 3)


# 3. LLM: explain the letter and fill in the fields.
def explain_letter(letter_text: str) -> LetterInfo:
    prompt = (
        "You help international students understand German official letters.\n"
        "Read the letter below and fill in the fields.\n"
        "Only use information that is actually in the letter. If something is missing, use null.\n\n"
        f"LETTER:\n{letter_text}"
    )
    response = ollama.chat(
        model=MODEL,
        messages=[{"role": "user", "content": prompt}],
        format=LetterInfo.model_json_schema(),  # force structured JSON output
        options={"temperature": 0},             # same input -> same answer
    )
    return LetterInfo.model_validate_json(response.message.content)


# 4. Sanity check: did the model invent a deadline that isn't in the letter?
def check_deadline(info: LetterInfo, letter_text: str) -> None:
    if info.deadline and info.deadline not in letter_text:
        print(f"WARNING: deadline '{info.deadline}' not found in the letter text - check it manually!")


if __name__ == "__main__":
    image_path = sys.argv[1] if len(sys.argv) > 1 else "samples/test.png"

    print("Reading letter with OCR...")
    text = read_letter(image_path)
    print("-" * 50)
    print(text)
    print("-" * 50)

    print("Asking the LLM (this can take 20-60 seconds on a laptop)...")
    info = explain_letter(text)

    print(json.dumps(info.model_dump(), indent=2, ensure_ascii=False))
    check_deadline(info, text)
