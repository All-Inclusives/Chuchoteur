"""Resout les variables CSS de l'icone puis rasterise en PNG via resvg."""
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
src = ROOT / "Assets" / "chuchoteur-numerique-icone.svg"
svg = src.read_text(encoding="utf-8")

COLORS = {
    "--couleur-fond": "#FFFFFF",
    "--couleur-visage": "#FFFFFF",
    "--couleur-principale": "#1E293B",
    "--couleur-secondaire": "#EA580C",
    "--couleur-accent": "#F97316",
}
for var, value in COLORS.items():
    svg = svg.replace(f"var({var})", value)

# Supprime le bloc :root devenu inutile (resvg ne le supporte pas).
svg = re.sub(r":root\s*\{.*?\}", "", svg, flags=re.S)

rendered_svg = ROOT / "Assets" / "chuchoteur-numerique-icone.rendered.svg"
rendered_svg.write_text(svg, encoding="utf-8")

out = ROOT / "Assets" / "chuchoteur-512.png"
subprocess.run(
    [str(ROOT / "tools" / "resvg" / "resvg.exe"), str(rendered_svg), str(out), "--width", "512"],
    check=True,
)
print("rendu:", out)
