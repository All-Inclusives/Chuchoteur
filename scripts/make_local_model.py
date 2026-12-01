from pathlib import Path
import glob, shutil, pathlib, urllib.request

base = pathlib.Path(__file__).resolve().parents[1]
dst  = base / "models" / "french"
snap = base / "tools" / "hf-cache" / "hub"

def find(pattern):
    hits = glob.glob(str(snap / "**" / pattern), recursive=True)
    hits = [h for h in hits if "snapshots" in h]
    assert hits, pattern
    return hits[0]

shutil.copy2(find("model.safetensors"), dst / "model.safetensors")
shutil.copy2(find("tokenizer.json"),    dst / "tokenizer.json")
shutil.copy2(find("estelle.safetensors"), dst / "estelle.safetensors")

cfg = urllib.request.urlopen(
    "https://raw.githubusercontent.com/kyutai-labs/pocket-tts/main/pocket_tts/config/french.yaml",
    timeout=30).read().decode("utf-8")
repl = {
 "hf://kyutai/pocket-tts/languages/french/model.safetensors@3e82814a68665eec246ff649b14c71331f955c06":
   str(dst / "model.safetensors").replace("\\", "/"),
 "hf://kyutai/pocket-tts-without-voice-cloning/languages/french/model.safetensors@1e08e6a23401048648a9fdcfde2f89348215c2a7":
   str(dst / "model.safetensors").replace("\\", "/"),
 "hf://kyutai/pocket-tts-without-voice-cloning/languages/french/tokenizer.json@8843db76457a91db32077edf8dfcd1c0e3e755fd":
   str(dst / "tokenizer.json").replace("\\", "/"),
}
for k, v in repl.items():
    assert k in cfg, k
    cfg = cfg.replace(k, v)
(dst / "config.yaml").write_text(cfg, encoding="utf-8")
print("OK")
for f in dst.iterdir():
    print(f"{f.stat().st_size/1e6:8.2f} MB  {f.name}")
