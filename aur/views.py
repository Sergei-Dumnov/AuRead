import time, pandas as pd, streamlit as st
from .config import ACCENT
from .persistence import load_prefs, save_prefs, load_library
from .assets import inject_css, human_size
from .library_api import add_book, delete_book, get_book, update_progress, add_bookmark, remove_bookmark, get_bookmarks, add_annotation, update_annotation, delete_annotation, get_annotations
from .formats import get_pdf_page_text, get_epub_chapter_text, render_pdf_page, load_epub_chapter_html
import pyttsx3
import tempfile

def page_header():
    st.markdown(f"""
        <div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:.5rem">
          <div style="display:flex;align-items:center;">
            <span style="font-size:1.5rem; margin-right: 0.5rem;">📖</span>
            <strong style="font-size:1.15rem">AuReader</strong>
          </div>
          <div style="display:flex;gap:1rem;">
            <a href="#" onclick="window.location.reload()">My Books</a>
            <span style="opacity:.45">Discover</span>
            <a href="#settings">Settings</a>
          </div>
        </div>
        <hr style="margin:0 0 1rem 0; border: none; border-top:1px solid #eee"/>
    """, unsafe_allow_html=True)

def library_view():
    lib = load_library()
    q = st.text_input("Search by title or author", "", placeholder="Search your library by title or author")
    view = st.radio(
        "View",
        ["Grid", "List"],
        index=0,
        horizontal=True,
        key="library_view_mode"
    )

    with st.expander("Upload Book", expanded=False):
        up = st.file_uploader("Select a PDF or EPUB", type=["pdf","epub"])
        c1, c2 = st.columns(2)
        t = c1.text_input("Title (optional)")
        a = c2.text_input("Author (optional)")
        if st.button("Upload", type="primary"):
            if not up: st.warning("Choose a file first.")
            else:
                add_book(up, t or None, a or None)
                st.rerun()

    if q:
        lib = [b for b in lib if q.lower() in (b["title"] or "").lower()
               or q.lower() in (b.get("author") or "").lower()]

    st.caption(f"{len(lib)} {'book' if len(lib)==1 else 'books'}")

    if view == "Grid":
        if not lib:
            st.info("No books yet—upload a PDF or EPUB.")
            return
        cols = st.columns(5)
        for i, b in enumerate(lib):
            with cols[i % 5]:
                with st.container(border=True):
                    st.image(b["cover_path"], use_container_width=True)
                    st.markdown(f"**{b['title']}**")
                    st.caption(b.get("author") or "Unknown author")
                    c1, c2 = st.columns(2)
                    with c1:
                        if st.button("Read", key=f"read_{b['id']}", type="primary"):
                            st.session_state["current_book"] = b["id"]
                            st.session_state["page"] = "reader"
                            st.rerun()
                    with c2:
                        if st.button("Delete", key=f"del_{b['id']}", type="secondary"):
                            delete_book(b["id"]); st.rerun()
                    st.markdown(
                        f"<span class='au-chip'>{b['format']}</span> &nbsp; "
                        f"<span class='au-chip'>{human_size(b['size_bytes'])}</span>",
                        unsafe_allow_html=True
                    )

    else:
        if lib:
            df = pd.DataFrame([{
                "Title": b["title"], "Author": b.get("author"), "Year": b.get("year"),
                "Format": b["format"], "Size": human_size(b["size_bytes"]),
                "Uploaded": b["upload_time"], "ID": b["id"]
            } for b in lib])
            st.dataframe(df, use_container_width=True, hide_index=True)
            sel = st.text_input("Open by ID", "")
            c1, c2 = st.columns(2)
            if c1.button("Read by ID") and sel:
                st.session_state["current_book"] = sel; st.session_state["page"]="reader"; st.rerun()
            if c2.button("Delete by ID") and sel:
                delete_book(sel); st.rerun()
        else:
            st.info("No books yet—upload a PDF or EPUB.")

def reader_view():
    prefs = load_prefs()
    inject_css(**prefs)
    bid = st.session_state.get("current_book")
    book = get_book(bid) if bid else {}
    if not book:
        st.warning("No book selected.")
        return

    st.markdown(f"### {book['title']}")
    st.caption(book.get("author") or "")
    total = max(1, int(book["total_units"]))

    engine = pyttsx3.init()
    voices = engine.getProperty('voices')
    voice_map = {v.name: v.id for v in voices}

    colA, colB, colC = st.columns([2,2,1])
    with colA:
        if st.button("← Back to Library", use_container_width=True):
            st.session_state["page"] = "library"; st.rerun()
    with colB:
        if st.button("▶️ Read Aloud", use_container_width=True):
            text_to_read = ""
            if book["format"] == "PDF":
                text_to_read = get_pdf_page_text(book["file_path"], page=int(book["progress"]))
            else:
                text_to_read = get_epub_chapter_text(book["file_path"], chapter_index=int(book["progress"]))

            if text_to_read:
                with st.spinner("Generating audio..."):
                    engine.setProperty('rate', prefs.get('rate', 150))
                    engine.setProperty('voice', voice_map.get(prefs.get('voice')))
                    fp = tempfile.NamedTemporaryFile(delete=False, suffix=".mp3")
                    fp.close()
                    try:
                        engine.save_to_file(text_to_read, fp.name)
                        engine.runAndWait()
                        st.audio(fp.name)
                    finally:
                        import os
                        os.unlink(fp.name)
            else:
                st.toast("No text to read on this page.")

    with colC:
        bookmarks = get_bookmarks(bid)
        is_bookmarked = int(book["progress"]) in bookmarks
        if st.button("🔖 Bookmark", use_container_width=True, type="primary" if is_bookmarked else "secondary"):
            if is_bookmarked:
                remove_bookmark(bid, int(book["progress"]))
            else:
                add_bookmark(bid, int(book["progress"]))
            st.rerun()

    st.divider()

    nav1, nav2, nav3 = st.columns([1,2,1])
    with nav1:
        if st.button("Previous"):
            new_u = max(1, int(book["progress"]) - 1)
            update_progress(book["id"], new_u); st.rerun()
    with nav2:
        current = int(book["progress"])
        u = st.slider(" ", min_value=1, max_value=total, value=current, label_visibility="collapsed")
        if u != current:
            update_progress(book["id"], u); st.rerun()
        st.caption(f"{u} of {total}")
    with nav3:
        if st.button("Next"):
            new_u = min(total, int(book["progress"]) + 1)
            update_progress(book["id"], new_u); st.rerun()

    if book["format"] == "PDF":
        png = render_pdf_page(book["file_path"], page=int(get_book(bid)["progress"]))
        st.markdown("<div class='au-reader'>", unsafe_allow_html=True)
        st.image(png, use_container_width=True)
        st.markdown("</div>", unsafe_allow_html=True)
    else:
        html = load_epub_chapter_html(book["file_path"], chapter_index=int(get_book(bid)["progress"]))
        st.markdown(f"<div class='au-reader'>{html}</div>", unsafe_allow_html=True)

    if bookmarks:
        st.markdown("**Bookmarks**")
        for b in bookmarks:
            if st.button(f"Page {b}"):
                update_progress(bid, b)
                st.rerun()

    st.divider()
    with st.expander("Reader Preferences", expanded=False):
        c1, c2, c3, c4 = st.columns(4)
        dark = c1.toggle("Dark Mode", value=prefs["dark"])
        font = c2.slider("Font Size", 12, 24, prefs["font"])
        line = c3.slider("Line Spacing", 1.0, 2.0, step=0.1, value=float(prefs["line"]))
        margin = c4.slider("Page Margin", 0, 40, int(prefs["margin"]))
        
        rate = st.slider("Speech Rate", 50, 300, prefs.get('rate', 150))
        voice_name = st.selectbox("Voice", list(voice_map.keys()), index=list(voice_map.keys()).index(prefs.get('voice')) if prefs.get('voice') in voice_map else 0)

        cc1, cc2, cc3, cc4 = st.columns(4)
        if cc1.button("Compact (1.2)"): line = 1.2
        if cc2.button("Standard (1.5)"): line = 1.5
        if cc3.button("Generous (1.8)"): line = 1.8
        if cc4.button("Save Preferences", type="primary"):
            new = {"dark": bool(dark), "font": int(font), "line": float(line), "margin": int(margin), "rate": int(rate), "voice": voice_name}
            save_prefs(new); st.success("Saved"); time.sleep(0.5); st.rerun()

    st.divider()
    with st.expander("Annotations", expanded=True):
        st.markdown("**Add Annotation**")

        if "annotation_text" not in st.session_state:
            st.session_state.annotation_text = ""
        if "annotation_note" not in st.session_state:
            st.session_state.annotation_note = ""

        def submit_annotation():
            if st.session_state.annotation_text:
                add_annotation(
                    bid,
                    int(book["progress"]),
                    st.session_state.annotation_text,
                    st.session_state.annotation_note
                )
                st.session_state.annotation_text = ""
                st.session_state.annotation_note = ""
            else:
                st.warning("Please enter text to save.")

        st.text_area("Text to save", key="annotation_text")
        st.text_area("Note (optional)", key="annotation_note")

        st.button("Add Annotation", on_click=submit_annotation)

        st.markdown("**Your Annotations**")
        annotations = get_annotations(bid)
        if not annotations:
            st.info("No annotations for this book yet.")
        else:
            for ann in annotations:
                st.markdown(f"**Page {ann['page']}**")
                st.markdown(f"> {ann['text']}")
                if ann['note']:
                    st.markdown(f"*Note: {ann['note']}*")
                if st.button("Delete", key=f"delete_annotation_{ann['id']}"):
                    delete_annotation(bid, ann['id'])
                    st.rerun()

    st.divider()
    with st.expander("Explain Text", expanded=False):
        text_to_explain = st.text_input("Enter a word or phrase to explain")
        if st.button("Explain"):
            if text_to_explain:
                import wikipedia
                try:
                    summary = wikipedia.summary(text_to_explain, sentences=3)
                    st.write(f"**Explanation for {text_to_explain}**")
                    st.write(summary)
                except wikipedia.exceptions.PageError:
                    st.warning("Could not find a Wikipedia page for the given text.")
                except wikipedia.exceptions.DisambiguationError as e:
                    st.warning(f"The given text is ambiguous. Please be more specific. Options: {e.options[:5]}")
                except Exception as e:
                    st.error(f"An unexpected error occurred: {e}")
            else:
                st.warning("Please enter a word or phrase to explain.")

def settings_view():
    st.markdown("<a name='settings'></a>", unsafe_allow_html=True)
    st.subheader("Reading Preferences")
    prefs = load_prefs()
    dark = st.toggle("Dark Mode", value=prefs["dark"])
    font = st.slider("Font Size", 12, 24, prefs["font"])
    line = st.slider("Line Spacing", 1.0, 2.0, step=0.1, value=float(prefs["line"]))
    margin = st.slider("Page Margin", 0, 40, int(prefs["margin"]))
    c1, c2, c3, c4 = st.columns(4)
    if c1.button("Compact (1.2)"): line = 1.2
    if c2.button("Standard (1.5)"): line = 1.5
    if c3.button("Generous (1.8)"): line = 1.8
    if c4.button("Save", type="primary"):
        save_prefs({"dark": bool(dark), "font": int(font), "line": float(line), "margin": int(margin)})
        st.success("Saved")

def history_view():
    st.subheader("Reading History")
    lib = load_library()

    recently_opened = sorted([b for b in lib if "last_opened" in b], key=lambda x: x["last_opened"], reverse=True)
    finished_books = sorted([b for b in lib if "finished_at" in b], key=lambda x: x["finished_at"], reverse=True)

    st.markdown("### Recently Opened")
    if not recently_opened:
        st.info("No books opened recently.")
    else:
        for b in recently_opened[:10]:
            st.markdown(f"- **{b['title']}** (last opened {b['last_opened']})")

    st.markdown("### Finished Books")
    if not finished_books:
        st.info("No books finished yet.")
    else:
        for b in finished_books:
            st.markdown(f"- **{b['title']}** (finished on {b['finished_at']})")

def analysis_view():
    st.subheader("Text Analysis")
    lib = load_library()
    book_titles = [b["title"] for b in lib]
    selected_title = st.selectbox("Select a book to analyze", book_titles)

    if selected_title:
        book = next((b for b in lib if b["title"] == selected_title), None)
        if book:
            if st.button("Analyze"):
                with st.spinner("Analyzing book..."):
                    full_text = ""
                    if book["format"] == "PDF":
                        for i in range(1, int(book["total_units"]) + 1):
                            full_text += get_pdf_page_text(book["file_path"], page=i)
                    else:
                        for i in range(1, int(book["total_units"]) + 1):
                            full_text += get_epub_chapter_text(book["file_path"], chapter_index=i)

                    from nltk.corpus import stopwords
                    from nltk.tokenize import word_tokenize
                    from nltk.probability import FreqDist
                    import pandas as pd

                    stop_words = set(stopwords.words('english'))
                    words = word_tokenize(full_text.lower())
                    words = [word for word in words if word.isalpha() and word not in stop_words]

                    fdist = FreqDist(words)
                    df = pd.DataFrame(fdist.most_common(20), columns=["Word", "Frequency"])

                    st.bar_chart(df.set_index("Word"))
                    st.dataframe(df)

def help_view():
    st.subheader("How to Use AuReader")

    st.markdown("""
    Welcome to AuReader, your personal ebook reader! Here's a quick guide to get you started:

    ### My Books
    This is your library. You can:
    - **Upload Books:** Use the "Upload Book" expander to add PDF or EPUB files from your computer.
    - **Search:** Find books by title or author using the search bar.
    - **View Modes:** Switch between "Grid" and "List" views to browse your library.
    - **Read:** Click the "Read" button on a book card (Grid view) or enter its ID (List view) to open it in the reader.
    - **Delete:** Remove books from your library using the "Delete" button or by ID.

    ### Reader
    This is where you read your books.
    - **Navigation:** Use the "Previous" and "Next" buttons or the slider to move between pages/chapters.
    - **Read Aloud:** Click "▶️ Read Aloud" to listen to the current page/chapter. You can adjust speech rate and voice in "Reader Preferences".
    - **Bookmark:** Click "🔖 Bookmark" to save your current page. Click it again to remove the bookmark.
    - **Bookmarks List:** Below the reader, you'll see a list of your saved bookmarks. Click on a bookmark to jump directly to that page.
    - **Annotations:** Use the "Annotations" expander to save text passages and add notes. You can delete unwanted annotations.
    - **Explain Text:** Use the "Explain Text" expander to get a Wikipedia summary for a word or phrase.

    ### History
    See your recently opened and finished books.

    ### Analysis
    Analyze the text of your books. Select a book and click "Analyze" to see the most frequent words.

    ### Settings
    Customize your reading experience, including dark mode, font size, line spacing, and page margins.
    """)
