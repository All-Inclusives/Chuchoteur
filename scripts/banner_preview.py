from pathlib import Path
from PIL import Image
src = Path("Assets/Banner_Chuchoteur_Numérique.jpg")
img = Image.open(src).convert("RGB")
out = Path("samples/Banner_Chuchoteur_Numerique.png")
img.save(out)
print("saved", out, img.size)
# couleurs dominantes (hors blanc)
small = img.resize((128, 70))
from collections import Counter
counts = Counter(small.getdata())
for color, n in counts.most_common(8):
    print(color, n)
