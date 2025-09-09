import pathlib
ACCENT = "#E53E3E"
ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA_DIR   = ROOT / "data"
BOOKS_DIR  = DATA_DIR / "books"
COVERS_DIR = DATA_DIR / "covers"
LIBRARY_FILE = DATA_DIR / "library.json"
PREFS_FILE   = DATA_DIR / "preferences.json"
APP_TITLE = "AuReader"
