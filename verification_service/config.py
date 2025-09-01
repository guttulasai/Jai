# verification_service/config.py

import os

def _load_dotenv(path: str = ".env"):
    if not os.path.exists(path):
        return
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip())

_load_dotenv()

class Settings:
    HOST: str = os.getenv("HOST", "127.0.0.1")
    PORT: int = int(os.getenv("PORT", "8013"))

    # Verification rule settings
    MIN_REPLY_LENGTH: int = int(os.getenv("MIN_REPLY_LENGTH", "3"))
    MAX_REPLY_LENGTH: int = int(os.getenv("MAX_REPLY_LENGTH", "2000"))
    MAX_TOP_SPOTS: int = int(os.getenv("MAX_TOP_SPOTS", "5"))

settings = Settings()
