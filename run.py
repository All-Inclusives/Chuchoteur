"""Point d'entree du Chuchoteur."""
import sys
from pathlib import Path


def _boot_log() -> None:
    """En mode fenetre, stdout/stderr sont absents : on les redirige vers un fichier
    avant tout import, pour capturer un eventuel crash de demarrage."""
    import os
    from datetime import datetime

    base = Path(sys.executable).parent if getattr(sys, "frozen", False) else Path(__file__).resolve().parent
    candidates = (base, Path(os.environ.get("LOCALAPPDATA", str(base))) / "Chuchoteur")
    for candidate in candidates:
        try:
            directory = candidate / "logs"
            directory.mkdir(parents=True, exist_ok=True)
            stream = open(directory / "boot.log", "a", encoding="utf-8", buffering=1)
            sys.stdout = stream
            sys.stderr = stream
            print(f"\n--- demarrage {datetime.now():%Y-%m-%d %H:%M:%S} ---")
            return
        except Exception:
            continue


if __name__ == "__main__":
    _boot_log()
    try:
        from chuchoteur.app import main
        sys.exit(main())
    except SystemExit:
        raise
    except Exception:
        import traceback
        traceback.print_exc()
        sys.exit(1)
