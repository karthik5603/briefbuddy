# BriefBuddy

Explains German official letters (Behördenbriefe) in simple English.

Take a photo of a letter from the Finanzamt, your health insurance, the Ausländerbehörde or your landlord. BriefBuddy reads the German text, tells you in plain English what it's about, and pulls out the parts that matter: **the deadline, the amount, the reference number, and what you need to do.**

Everything runs **locally on your machine**. The letter never leaves your computer, which matters when it contains your name, address, tax number or residence status.

**Available as an AI agent skill:** BriefBuddy is published on [Agensi](https://www.agensi.io/skills/briefbuddy-explain-german-official-letters), so you can run it from Claude Code, Cursor, Codex CLI and other agents that support SKILL.md.

> ⚠️ BriefBuddy is not legal advice. Always double-check important letters, especially deadlines, with the sender or an advisor.

## Example

Input: a photo of a German payment reminder.

```json
{
  "sender": "Stadtwerke Leipzig GmbH",
  "letter_type": "payment reminder",
  "summary_en": "Stadtwerke Leipzig GmbH is reminding you to pay the outstanding amount of 84.50 EUR. You need to transfer the amount by 10.01.2027.",
  "deadline": "10.01.2027",
  "amount_eur": 84.5,
  "reference_number": "4471-2289",
  "required_action": "Transfer 84.50 EUR to Stadtwerke Leipzig GmbH by 10.01.2027, using your Kundennummer as reference.",
  "urgency": "medium"
}
```

## How it works

```
Photo of letter -> Tesseract OCR (German) -> local LLM via Ollama -> structured JSON
                                                     |
                                    cleanup rules + deadline check
```

1. **OCR:** Tesseract reads the German text from the image.
2. **LLM:** a small local model (Llama 3.2 3B via Ollama) explains the letter. A few-shot example and clear rules guide the answer, and a Pydantic schema forces structured JSON output.
3. **Cleanup in code:** simple rules fix formatting mistakes the model makes (for example the text "null" instead of an empty value, or a label like "Aktenzeichen:" left in the reference number).
4. **Deadline check:** if the model returns a deadline that does not appear in the letter, BriefBuddy warns you, which catches made-up dates.

## Evaluation

I tested BriefBuddy on synthetic letters where the correct answers are known.

- **Test set (10 letters):** tax office, health insurance, immigration office, debt collection, registration office, utility costs, pension insurance, parking fine, tax assessment, health insurance arrears. I used this set to improve the prompt.
- **Hold-out set (5 letters):** written separately and never used for tuning, to check that the improvements weren't just fitted to the test set. It includes harder cases such as amounts written as `1.250,00 €` and reference labels the prompt doesn't list (`Az.`, `Geschäftszeichen`, `Matrikelnummer`).

| Field | Test set (v1, first prompt) | Test set (final) | Hold-out set |
|---|---|---|---|
| Deadline | 8/10 | 10/10 | 5/5 |
| Amount | 10/10 | 10/10 | 5/5 |
| Reference number | 6/10 | 9/10 | 5/5 |
| Urgency | 9/10 | 9/10 | 5/5 |

**What I learned**

- **The errors came from the LLM, not from OCR.** Running the same letters with clean text instead of OCR did not improve the scores.
- **Code beats prompts for simple rules.** Two lines of cleanup code fixed the deadline errors completely, while prompt changes alone were less reliable.
- **Interpretation is the hard part.** Amounts were always right, but urgency stayed tricky. The small model still rates a normal tax assessment as "high", probably because the word "Bescheid" sounds serious.

**Limitations**

- 15 letters is a small test, so these numbers show the approach works, not that it is perfect.
- The test images are clean, computer-generated text. Real phone photos with shadows, folds or tables are not tested yet.
- OCR can misread digits (in one test it read 2026 as 2926), and the LLM copies such mistakes faithfully.

Reproduce the results:

```
python app/make_samples.py
python app/make_samples.py --holdout
python app/evaluate.py
python app/evaluate.py --holdout
python app/evaluate.py --no-ocr
```

## Setup (Windows)

1. **Python 3.10+**
2. **Tesseract OCR** with German language data: [Windows installer](https://github.com/stweil/tesseract/wiki) (tick *German* under *Additional language data*)
3. **Ollama:** [ollama.com/download](https://ollama.com/download), then:
   ```
   ollama pull llama3.2:3b
   ```
4. **Project:**
   ```
   git clone https://github.com/karthik5603/briefbuddy.git
   cd briefbuddy
   python -m venv venv
   venv\Scripts\activate
   pip install -r requirements.txt
   ```

A laptop with 16 GB RAM is enough. No GPU is needed, and one letter takes about 10-15 seconds.

## Usage

```
python app/explain_letter.py path/to/letter.png
```

## Roadmap

- [ ] Test with real phone photos and add image cleanup (deskew, contrast)
- [ ] Compare a bigger model (e.g. Qwen 7B) against Llama 3.2 3B
- [ ] FastAPI backend and a simple upload page
- [ ] Draft a short reply to the letter in German
- [ ] Export deadlines to a calendar (.ics)

## Tech stack

Python · Tesseract · Ollama (Llama 3.2 3B) · Pydantic · SKILL.md (agent skill)
