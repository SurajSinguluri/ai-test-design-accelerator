import re
import io
from pypdf import PdfReader
from docx import Document


def extract_text_from_pdf(file_obj) -> str:
    """Extract text from a PDF file object"""
    try:
        reader = PdfReader(file_obj)
        text = ""
        for page in reader.pages:
            text += page.extract_text() + "\n"
        return text
    except Exception as e:
        return f"Error parsing PDF: {str(e)}"


def extract_text_from_docx(file_obj) -> str:
    """Extract text from a DOCX file object"""
    try:
        doc = Document(file_obj)
        text = "\n".join([para.text for para in doc.paragraphs])
        return text
    except Exception as e:
        return f"Error parsing DOCX: {str(e)}"


def extract_text_from_file(file_obj, file_name: str) -> str:
    """
    Dispatcher to extract text based on file extension.
    file_obj: file-like object (e.g., from streamlit file_uploader)
    file_name: name of the file to determine extension
    """
    ext = file_name.split(".")[-1].lower()

    if ext == "pdf":
        return extract_text_from_pdf(file_obj)
    elif ext == "docx":
        return extract_text_from_docx(file_obj)
    elif ext == "txt":
        # Streamlit file_uploader read() returns bytes for txt too
        try:
            return file_obj.read().decode("utf-8", errors="ignore")
        except:
            return str(file_obj.read())
    else:
        return ""


def parse_requirements(requirements_text: str) -> list:
    """
    Convert requirement document text into atomic requirement statements
    """

    if not requirements_text:
        return []

    # Normalize
    text = requirements_text.replace("\r", "\n")

    # Split by numbered points or bullet points
    candidates = re.split(
        r"\n\s*(?:\d+\.|\-|\•|\*)\s+",
        text
    )

    requirements = []
    for c in candidates:
        c = c.strip()
        if len(c) > 20:  # ignore very small fragments
            requirements.append(c)

    return requirements
