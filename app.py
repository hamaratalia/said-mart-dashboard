
from pathlib import Path
import streamlit as st
import streamlit.components.v1 as components

# Konfigurasi halaman Streamlit
st.set_page_config(
    page_title="Dashboard Said Mart",
    page_icon="🛒",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# Mengambil lokasi folder proyek
BASE_DIR = Path(__file__).parent

# Mengambil file HTML
HTML_PATH = BASE_DIR / "dashboard_said_mart.html"

# Memastikan file HTML tersedia
if not HTML_PATH.exists():
    st.error("File dashboard_said_mart.html tidak ditemukan!")
    st.stop()

# Membaca seluruh isi HTML
with open(HTML_PATH, "r", encoding="utf-8") as file:
    html_code = file.read()

# Menghilangkan ruang kosong bawaan Streamlit
st.markdown("""
    <style>
        .block-container {
            padding-top: 0rem;
            padding-bottom: 0rem;
            padding-left: 0rem;
            padding-right: 0rem;
            max-width: 100%;
        }

        header[data-testid="stHeader"] {
            display: none;
        }

        footer {
            display: none;
        }

        [data-testid="stAppViewContainer"] {
            padding: 0;
        }
    </style>
""", unsafe_allow_html=True)

# Memanggil HTML sebagai tampilan utama
components.html(
    html_code,
    height=1500,
    scrolling=True
)
