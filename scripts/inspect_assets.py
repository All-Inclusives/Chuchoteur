from pathlib import Path
from PIL import Image
for p in Path("Assets").iterdir():
    if p.suffix.lower() in (".jpg", ".jpeg", ".jfif", ".png", ".webp"):
        try:
            im = Image.open(p)
            print(f"{p.name}: {im.size[0]}x{im.size[1]} {im.mode} {im.format}")
        except Exception as e:
            print(p.name, "ERR", e)
