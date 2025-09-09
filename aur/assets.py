from PIL import Image, ImageDraw, ImageFont
import streamlit as st
from .config import ACCENT

def inject_css(dark: bool, font: int, line: float, margin: int, **kwargs):
    fg = "#e5e7eb" if dark else "#111827"
    bg = "#111827" if dark else "#ffffff"
    st.markdown(f"""
        <style>
          :root {{
            --au-fg: {fg};
            --au-bg: {bg};
            --au-accent: {ACCENT};
          }}
          .au-reader {{
            color: var(--au-fg);
            background: var(--au-bg);
            font-size: {font}px;
            line-height: {line};
            padding: {margin}px;
            border-radius: 16px;
            box-shadow: 0 2px 14px rgba(0,0,0,.06);
          }}
          .au-chip {{
            background:#f3f4f6;border-radius:9999px;
            padding:.2rem .55rem;font-size:.75rem;color:#374151;
          }}
          .au-card {{
            border:1px solid #eee;border-radius:14px;overflow:hidden;background:#fff;
            box-shadow:0 2px 8px rgba(0,0,0,.04);
          }}
          .st-emotion-cache-16txtl3 a, a {{ color: {ACCENT}; }}
          .au-btn-primary button {{ background:{ACCENT}!important;border:none!important; }}
        </style>
        """, unsafe_allow_html=True)

def human_size(nbytes: int) -> str:
    try:
        return f"{nbytes/(1024**2):.2f} MB"
    except Exception:
        return "—"

def _text_dimensions(draw, text, font):
    bbox = draw.textbbox((0, 0), text, font=font)
    return bbox[2]-bbox[0], bbox[3]-bbox[1]

def make_placeholder_cover(dest, title: str, author: str, fmt: str) -> str:
    w, h = 600, 900
    img = Image.new("RGB", (w, h), "#f5f5f7")
    d = ImageDraw.Draw(img)
    try:
        title_font = ImageFont.truetype("arial.ttf", 42)
        author_font = ImageFont.truetype("arial.ttf", 28)
        tag_font = ImageFont.truetype("arial.ttf", 24)
    except:
        title_font = ImageFont.load_default()
        author_font = ImageFont.load_default()
        tag_font = ImageFont.load_default()

    d.rectangle([10,10,w-10,h-10], outline="#e3e3e6", width=4)

    t = (title or "Untitled")[:40]
    tw, th = _text_dimensions(d, t, title_font)
    d.text(((w-tw)/2, 160), t, fill="#222", font=title_font)

    a = (author or "Unknown author")[:40]
    aw, ah = _text_dimensions(d, a, author_font)
    d.text(((w-aw)/2, 230), a, fill="#666", font=author_font)

    tag = (fmt or "").upper()
    d.rounded_rectangle([w/2-80, h-90, w/2+80, h-50], radius=18, fill="#fdecec")
    tw, th = _text_dimensions(d, tag, tag_font)
    d.text((w/2 - tw/2, h-88+8), tag, fill=ACCENT, font=tag_font)

    img.save(dest)
    return str(dest)
