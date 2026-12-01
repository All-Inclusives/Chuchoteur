from pathlib import Path
cfg = Path("models/french/config.yaml").read_text(encoding="utf-8")
cfg = cfg.replace("P:/U_Read_It_2_Me/models/french/model.safetensors", "models/french/model.safetensors")
cfg = cfg.replace("P:/U_Read_It_2_Me/models/french/tokenizer.json", "models/french/tokenizer.json")
Path("models/french/config.portable.yaml").write_text(cfg, encoding="utf-8")
print("ok")
