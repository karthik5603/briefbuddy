import pytesseract
from PIL import Image

# Full path, so this works even if Tesseract is not on PATH
pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

text = pytesseract.image_to_string(Image.open("samples/test.png"), lang="deu")
print(text)
