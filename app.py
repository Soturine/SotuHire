"""Streamlit entry point for the SotuHire guided workflow."""

from dotenv import load_dotenv
from modules.storage.backup import recover_interrupted_restore
from modules.ui.pages import render_app

load_dotenv()


if __name__ == "__main__":
    recover_interrupted_restore()
    render_app()
