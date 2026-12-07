from getpass import getpass
from hmac import compare_digest


DEMO_KEY = b"htskelompok2josjis"


def require_license():
    try:
        key = getpass("Masukkan license key SOS Watch: ")
    except (EOFError, KeyboardInterrupt):
        print("\nAktivasi dibatalkan.")
        return False

    if not compare_digest(key.encode("utf-8"), DEMO_KEY):
        print("License key salah. Buka kembali aplikasi untuk mencoba lagi.")
        return False
    return True
