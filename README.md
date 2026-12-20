# BriefBuddy

Explains German official letters (Behördenbriefe) in simple English.

Upload a photo or PDF of a letter -> OCR reads the German text -> a local LLM explains it,
extracts the deadline, amount and required action, and drafts a reply.

**Status:** work in progress.

## Stack
- OCR: Tesseract (German)
- LLM: Ollama (local, privacy-first)
- API: FastAPI
- Validation: Pydantic

> Not legal advice. Always check important letters with the sender or an advisor.
