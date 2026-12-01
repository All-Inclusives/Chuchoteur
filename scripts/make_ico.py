"""Genere les declinaisons PNG et l'ICO multi-tailles depuis le rendu 512."""
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
assets = ROOT / "Assets"
source = Image.open(assets / "chuchoteur-512.png").convert("RGBA")

for size in (256, 128, 96, 64, 48, 40, 32, 24, 16):
    source.resize((size, size), Image.LANCZOS).save(assets / f"chuchoteur-{size}.png")

base = source.resize((256, 256), Image.LANCZOS)
base.save(
    assets / "chuchoteur-numerique.ico",
    format="ICO",
    sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)],
)
print("ICO et PNG generes")
for path in sorted(assets.glob("chuchoteur-*")):
    print(f"  {path.name}: {path.stat().st_size / 1024:.1f} KB")
