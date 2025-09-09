import json, pathlib
from typing import Any, Dict, List
from .config import DATA_DIR, BOOKS_DIR, COVERS_DIR, LIBRARY_FILE, PREFS_FILE

def ensure_data_dirs():
    for p in [DATA_DIR, BOOKS_DIR, COVERS_DIR]:
        pathlib.Path(p).mkdir(parents=True, exist_ok=True)

def _load_json(path: pathlib.Path, default):
    if pathlib.Path(path).exists():
        try:
            return json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
        except Exception:
            return default
    return default

def _save_json(path: pathlib.Path, obj):
    pathlib.Path(path).write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")

def load_library() -> List[Dict[str, Any]]:
    return _load_json(LIBRARY_FILE, [])

def save_library(items: List[Dict[str, Any]]):
    _save_json(LIBRARY_FILE, items)

def load_prefs() -> Dict[str, Any]:
    return _load_json(PREFS_FILE, {"dark": False, "font": 16, "line": 1.5, "margin": 20})

def save_prefs(prefs: Dict[str, Any]):
    _save_json(PREFS_FILE, prefs)
