import streamlit as st
from aur.views import library_view, reader_view, settings_view, page_header, history_view, analysis_view, help_view
from aur.persistence import ensure_data_dirs

APP_TITLE = "AuReader"

def main():
    import nltk
    import os

    # Set NLTK data path to a directory within the project's virtual environment
    # This assumes the virtual environment is in .venv
    venv_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".venv")
    nltk_data_path = os.path.join(venv_path, "nltk_data")
    if nltk_data_path not in nltk.data.path:
        nltk.data.path.append(nltk_data_path)

    # Download resources, forcing a re-download
    nltk.download('stopwords', download_dir=nltk_data_path, force=True)
    nltk.download('punkt_tab', download_dir=nltk_data_path, force=True)

    ensure_data_dirs()
    st.set_page_config(page_title=APP_TITLE, page_icon="📖", layout="wide")

    page_header()

    st.sidebar.markdown("### Navigation")
    choice = st.sidebar.radio("", ["My Books", "Reader", "History", "Analysis", "Help", "Settings"], index=0, key="sidebar_nav")

    st.session_state.setdefault("page", "library")
    if choice == "My Books":
        st.session_state["page"] = "library"
    elif choice == "Reader":
        st.session_state["page"] = "reader"
    elif choice == "History":
        st.session_state["page"] = "history"
    elif choice == "Analysis":
        st.session_state["page"] = "analysis"
    elif choice == "Help":
        st.session_state["page"] = "help"
    else:
        st.session_state["page"] = "settings"

    page = st.session_state["page"]
    if page == "library":
        library_view()
    elif page == "reader":
        reader_view()
    elif page == "history":
        history_view()
    elif page == "analysis":
        analysis_view()
    elif page == "help":
        help_view()
    else:
        settings_view()

if __name__ == "__main__":
    main()
