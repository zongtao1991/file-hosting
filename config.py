import os
from pathlib import Path


class Config:
    BASE_DIR = Path(__file__).resolve().parent
    UPLOAD_FOLDER = os.getenv("UPLOAD_FOLDER", str(BASE_DIR / "uploads"))
    DATABASE_PATH = os.getenv("DATABASE_PATH", str(BASE_DIR / "data" / "files.db"))
    PORT = int(os.getenv("PORT", 7741))
    MAX_CONTENT_LENGTH = int(os.getenv("MAX_CONTENT_LENGTH", 100 * 1024 * 1024))  # 100MB default


config = Config()
