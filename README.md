# Gezahegn AI

A Streamlit web app for research, analytics, and document/file Q&A powered by the Gemini API.

- **Live App:** https://gezahegn-ai.streamlit.app/
- **Focus Areas:** Biostatistics, survey methodology, GLMs, ordinal regression, MEAL, R, Stata, and Python
- **Supported Uploads:** CSV, XLSX/XLS, PDF, DOCX, PPTX, TXT, MD, R, DO, PY, JSON, PNG, JPG, JPEG, and WEBP

## Setup
Add `GEMINI_API_KEY` to **Streamlit Secrets** (for Streamlit Community Cloud) or a local `.env` file, then install dependencies and run:

```bash
pip install -r requirements.txt
streamlit run app.py
