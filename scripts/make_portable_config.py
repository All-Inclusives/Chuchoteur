from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "models" / "french" / "config.yaml"
TARGET = ROOT / "models" / "french" / "config.portable.yaml"

# Les chemins du modele sont relatifs a la racine du projet : la config de
# reference reste donc valable quel que soit l'emplacement du dossier.
text = CONFIG.read_text(encoding="utf-8")
text = text.replace("models/french/model.safetensors", "models/french/model.safetensors")
text = text.replace("models/french/tokenizer.json", "models/french/tokenizer.json")
TARGET.write_text(text, encoding="utf-8")
print("ok ->", TARGET.relative_to(ROOT))
