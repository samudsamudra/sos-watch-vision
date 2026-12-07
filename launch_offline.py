import os
from pathlib import Path
import sys

from main import main


if __name__ == "__main__":
    os.chdir(Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent)))
    if "--smoke-test" in sys.argv:
        import numpy as np
        from detection.person_tracker import PersonTracker

        tracker = PersonTracker(device="cpu")
        result = tracker.process(np.zeros((320, 320, 3), dtype=np.uint8))
        assert result["count"] == 0
        print("Bundled model loaded and inference passed.")
    else:
        try:
            exit_code = main()
            if exit_code and getattr(sys, "frozen", False):
                input("Tekan Enter untuk menutup.")
            raise SystemExit(exit_code)
        except Exception as error:
            print(f"SOS Watch gagal dijalankan: {error}", file=sys.stderr)
            if getattr(sys, "frozen", False):
                input("Tekan Enter untuk menutup.")
            raise
