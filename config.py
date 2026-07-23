import os
from dotenv import load_dotenv

load_dotenv()


SECRET_KEY = os.getenv('SECRET_KEY')
if SECRET_KEY is None:
    raise RuntimeError("SECRET_KEY is missing")

from pathlib import Path

UPLOAD_DIR = Path('uploads')


ALLOWED_EXTENSIONS = {
    ".pdf",
    ".txt",
    ".docx",
    ".jpg",
    ".jpeg",
    ".png",
}

MAX_FILE_SIZE = 20 * 1024 * 1024 

MAX_FILENAME_LENGTH = 255

ALLOWED_CONTENT_TYPES = {
    "application/pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "text/plain",
    "image/jpeg",
    "image/png",
}