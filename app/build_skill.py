"""
Builds the Agensi/agent skill package: dist/briefbuddy-skill.zip

Run:  python app/build_skill.py

The zip contains SKILL.md at the root, the main script and requirements.txt,
so the skill always uses the latest version of app/explain_letter.py.
"""
import zipfile
from pathlib import Path

OUT = Path("dist/briefbuddy-skill.zip")
OUT.parent.mkdir(exist_ok=True)

files = {
    "skill/SKILL.md": "SKILL.md",
    "app/explain_letter.py": "scripts/explain_letter.py",
    "requirements.txt": "requirements.txt",
}

with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as z:
    for source, name_in_zip in files.items():
        z.write(source, name_in_zip)
        print("added", name_in_zip)

print("built", OUT)
