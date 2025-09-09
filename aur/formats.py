import os
from bs4 import BeautifulSoup
import fitz  # PyMuPDF
from ebooklib import epub
import streamlit as st

def extract_pdf_meta(path):
    doc = fitz.open(path)
    info = doc.metadata or {}
    title = info.get("title") or os.path.splitext(os.path.basename(path))[0]
    author = info.get("author") or None
    year = None
    if info.get("creationDate"):
        year = info["creationDate"][2:6]
    return {"title": title, "author": author, "year": year, "total_units": doc.page_count}

def extract_epub_meta(path):
    bk = epub.read_epub(str(path))
    title = bk.get_metadata("DC", "title")
    authors = bk.get_metadata("DC", "creator")
    date = bk.get_metadata("DC", "date")
    title = title[0][0] if title else os.path.splitext(os.path.basename(path))[0]
    author = authors[0][0] if authors else None
    year = date[0][0][:4] if date else None
    chapters = [i for i in bk.get_items_of_type(9)]  # DOCUMENT
    total = max(1, len(chapters))
    return {"title": title, "author": author, "year": year, "total_units": total}

@st.cache_data(show_spinner=False)
def load_epub_chapter_html(path: str, chapter_index: int) -> str:
    bk = epub.read_epub(path)
    docs = [i for i in bk.get_items_of_type(9)]
    ix = max(0, min(chapter_index-1, len(docs)-1))
    raw = docs[ix].get_body_content().decode("utf-8", errors="ignore")
    soup = BeautifulSoup(raw, "html.parser")
    for tag in soup(["script", "style"]): tag.decompose()
    return str(soup)

@st.cache_data(show_spinner=False)
def get_pdf_page_text(path: str, page: int) -> str:
    doc = fitz.open(path)
    page = max(1, min(page, doc.page_count))
    return doc.load_page(page-1).get_text("text", sort=True)

@st.cache_data(show_spinner=False)
def get_epub_chapter_text(path: str, chapter_index: int) -> str:
    html = load_epub_chapter_html(path, chapter_index)
    soup = BeautifulSoup(html, "html.parser")
    return soup.get_text(separator=" ", strip=True)

@st.cache_data(show_spinner=False)
def render_pdf_page(path: str, page: int, zoom: float = 1.8) -> bytes:
    doc = fitz.open(path)
    page = max(1, min(page, doc.page_count))
    pm = doc.load_page(page-1).get_pixmap(matrix=fitz.Matrix(zoom, zoom), alpha=False)
    return pm.tobytes("png")
