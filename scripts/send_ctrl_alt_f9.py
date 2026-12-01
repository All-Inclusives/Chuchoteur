"""Envoie Ctrl+Alt+F9 au systeme (pour verifier que l'app le recoit)."""
import sys
from pathlib import Path
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from chuchoteur import wininput  # noqa: E402

VK_CONTROL, VK_MENU, VK_F9 = 0x11, 0x12, 0x78

wininput.key_down(VK_CONTROL)
time.sleep(0.05)
wininput.key_down(VK_MENU)
time.sleep(0.05)
wininput.key_down(VK_F9)
time.sleep(0.15)
wininput.key_up(VK_F9)
wininput.key_up(VK_MENU)
wininput.key_up(VK_CONTROL)
print("envoye")
