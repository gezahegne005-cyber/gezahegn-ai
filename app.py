import io
import os

from docx import Document
from dotenv import load_dotenv
from google import genai
from google.genai import types
import pandas as pd
from PIL import Image
from pptx import Presentation
from pypdf import PdfReader
import streamlit as st

load_dotenv()

st.set_page_config(page_title="Gezahegn AI", layout="wide")
st.title("Gezahegn AI")

api_key = st.secrets.get("GEMINI_API_KEY") or os.getenv("GEMINI_API_KEY")
if not api_key:
    st.error("Add GEMINI_API_KEY to Streamlit Secrets or a .env file first.")
    st.stop()

client = genai.Client(api_key=api_key)

# Sidebar settings
with st.sidebar:
    st.header("Settings")
    model_name = st.selectbox(
        "Model",
        ["gemini-3.5-flash-lite", "gemini-2.5-pro"],
        index=0,
    )
    use_persona = st.checkbox(
        "Biostatistics / MEAL / R & Stata persona",
        value=True,
    )
    system_instruction = (
        "You are Gezahegn AI, a rigorous research and analytics assistant specializing in "
        "biostatistics, survey methodology, generalized linear models, ordinal regression, "
        "public health analytics, MEAL, R, Stata, and Python. Be clear, structured, and accurate."
        if use_persona
        else "You are Gezahegn AI, a helpful assistant."
    )
    if st.button("Clear chat"):
        st.session_state.messages = []
        st.rerun()

    # Initialize chat history
    if "messages" not in st.session_state:
        st.session_state.messages = []

    # Export chat as Markdown
    if st.session_state.messages:
        md_lines = ["# Gezahegn AI Chat Export\n"]
        for msg in st.session_state.messages:
            role = "User" if msg["role"] == "user" else "Assistant"
            md_lines.append(f"## {role}\n\n{msg['content']}\n")
        st.download_button(
            "Export chat (.md)",
            data="\n".join(md_lines),
            file_name="gezahegn_ai_chat.md",
            mime="text/markdown",
        )

# Render previous messages
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

# File uploader (supports documents, spreadsheets, code, and images)
uploaded_files = st.file_uploader(
    "Attach files",
    type=[
        "csv", "xlsx", "xls", "pdf", "docx", "pptx", "txt", "md",
        "r", "do", "py", "json", "png", "jpg", "jpeg", "webp",
    ],
    accept_multiple_files=True,
)

IMAGE_EXTS = {"png", "jpg", "jpeg", "webp"}


def parse_uploaded_file(file, max_chars: int = 15000):
    name = file.name
    ext = name.rsplit(".", 1)[-1].lower() if "." in name else ""
    raw = file.getvalue()
    try:
        if ext in IMAGE_EXTS:
            img = Image.open(io.BytesIO(raw))
            return ("image", img)
        if ext == "pdf":
            reader = PdfReader(io.BytesIO(raw))
            pages = [page.extract_text() or "" for page in reader.pages]
            text = "\n".join(pages)
        elif ext in {"xlsx", "xls"}:
            sheets = pd.read_excel(io.BytesIO(raw), sheet_name=None)
            parts = []
            for sheet_name, df in sheets.items():
                parts.append(f"### Sheet: {sheet_name}\n{df.to_csv(index=False)}")
            text = "\n\n".join(parts)
        elif ext == "docx":
            doc = Document(io.BytesIO(raw))
            text = "\n".join(p.text for p in doc.paragraphs if p.text.strip())
        elif ext == "pptx":
            prs = Presentation(io.BytesIO(raw))
            slides = []
            for i, slide in enumerate(prs.slides, start=1):
                lines = [shape.text for shape in slide.shapes if shape.has_text_frame]
                slides.append(f"### Slide {i}\n" + "\n".join(lines))
            text = "\n\n".join(slides)
        else:
            text = raw.decode("utf-8", errors="replace")
    except Exception as exc:
        return ("text", f"[Could not read {name}: {exc}]")

    if len(text) > max_chars:
        text = text[:max_chars] + f"\n... [truncated {len(text) - max_chars} chars]"
    return ("text", f"--- FILE: {name} ---\n{text}")


# Chat input
prompt = st.chat_input("Ask Gezahegn AI anything...")
if prompt:
    parsed_files = [parse_uploaded_file(f) for f in uploaded_files] if uploaded_files else []
    text_blocks = [val for kind, val in parsed_files if kind == "text"]
    image_items = [val for kind, val in parsed_files if kind == "image"]
    attached_names = [f.name for f in uploaded_files] if uploaded_files else []

    display_text = prompt
    if attached_names:
        display_text += "\n\n*Attached:* " + ", ".join(f"`{n}`" for n in attached_names)

    st.session_state.messages.append({"role": "user", "content": display_text})
    with st.chat_message("user"):
        st.markdown(display_text)

    contents = []
    for msg in st.session_state.messages[:-1]:
        role = "user" if msg["role"] == "user" else "model"
        contents.append({"role": role, "parts": [{"text": msg["content"]}]})

    current_parts = []
    if text_blocks:
        current_parts.append("\n\n".join(text_blocks))
    current_parts.extend(image_items)
    current_parts.append(prompt)
    contents.append(current_parts)

    with st.chat_message("assistant"):
        with st.spinner("Thinking..."):
            try:
                response = client.models.generate_content(
                    model=model_name,
                    contents=contents,
                    config=types.GenerateContentConfig(
                        system_instruction=system_instruction,
                    ),
                )
                reply = response.text or "No text returned."
            except Exception as exc:
                reply = f"Error calling Gemini: {exc}"
        st.markdown(reply)
        st.session_state.messages.append({"role": "assistant", "content": reply})
