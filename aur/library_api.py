import os, uuid
from datetime import datetime
from typing import Dict, Any
from .persistence import load_library, save_library
from .assets import make_placeholder_cover
from .config import BOOKS_DIR, COVERS_DIR
from .formats import extract_pdf_meta, extract_epub_meta

def add_book(uploaded, override_title=None, override_author=None) -> Dict[str, Any]:
    ext = os.path.splitext(uploaded.name)[1].lower()
    if ext not in [".pdf", ".epub"]:
        return {}
    book_id = uuid.uuid4().hex[:12]
    dest = BOOKS_DIR / f"{book_id}{ext}"
    with open(dest, "wb") as f:
        f.write(uploaded.getbuffer())

    size_bytes = dest.stat().st_size
    fmt = "PDF" if ext == ".pdf" else "EPUB"
    meta = extract_pdf_meta(dest) if ext == ".pdf" else extract_epub_meta(dest)
    if override_title:  meta["title"]  = override_title
    if override_author: meta["author"] = override_author

    cover = COVERS_DIR / f"{book_id}.png"
    cover_path = make_placeholder_cover(cover, meta["title"], meta["author"] or "", fmt)

    item = {
        "id": book_id,
        "title": meta["title"],
        "author": meta.get("author"),
        "year": meta.get("year"),
        "format": fmt,
        "size_bytes": size_bytes,
        "upload_time": datetime.now().isoformat(timespec="seconds"),
        "file_path": str(dest),
        "cover_path": cover_path,
        "total_units": int(meta.get("total_units") or 1),
        "progress": 1
    }
    lib = load_library(); lib.append(item); save_library(lib)
    return item

def delete_book(book_id: str):
    lib = load_library()
    keep = []
    for b in lib:
        if b["id"] == book_id:
            try: os.remove(b["file_path"])
            except: pass
            try: os.remove(b["cover_path"])
            except: pass
        else:
            keep.append(b)
    save_library(keep)

def get_book(book_id: str) -> Dict[str, Any]:
    lib = load_library()
    for b in lib:
        if b["id"] == book_id:
            b["last_opened"] = datetime.now().isoformat(timespec="seconds")
            save_library(lib)
            return b
    return {}

def update_progress(book_id: str, unit: int):
    lib = load_library()
    for b in lib:
        if b["id"] == book_id:
            b["progress"] = int(unit)
            if int(unit) == int(b["total_units"]):
                b["finished_at"] = datetime.now().isoformat(timespec="seconds")
            break
    save_library(lib)

def add_bookmark(book_id: str, page: int):
    lib = load_library()
    for b in lib:
        if b["id"] == book_id:
            if "bookmarks" not in b:
                b["bookmarks"] = []
            if page not in b["bookmarks"]:
                b["bookmarks"].append(page)
                b["bookmarks"].sort()
            break
    save_library(lib)

def remove_bookmark(book_id: str, page: int):
    lib = load_library()
    for b in lib:
        if b["id"] == book_id:
            if "bookmarks" in b and page in b["bookmarks"]:
                b["bookmarks"].remove(page)
            break
    save_library(lib)

def get_bookmarks(book_id: str) -> list[int]:
    book = get_book(book_id)
    return book.get("bookmarks", [])

def add_annotation(book_id: str, page: int, text: str, note: str):
    lib = load_library()
    for b in lib:
        if b["id"] == book_id:
            if "annotations" not in b:
                b["annotations"] = []
            annotation = {
                "id": uuid.uuid4().hex[:8],
                "page": page,
                "text": text,
                "note": note,
                "created_at": datetime.now().isoformat(timespec="seconds"),
            }
            b["annotations"].append(annotation)
            break
    save_library(lib)

def update_annotation(book_id: str, annotation_id: str, note: str):
    lib = load_library()
    for b in lib:
        if b["id"] == book_id:
            for ann in b.get("annotations", []):
                if ann["id"] == annotation_id:
                    ann["note"] = note
                    break
            break
    save_library(lib)

def delete_annotation(book_id: str, annotation_id: str):
    lib = load_library()
    for b in lib:
        if b["id"] == book_id:
            b["annotations"] = [ann for ann in b.get("annotations", []) if ann["id"] != annotation_id]
            break
    save_library(lib)

def get_annotations(book_id: str) -> list[dict]:
    book = get_book(book_id)
    return book.get("annotations", [])
