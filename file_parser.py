import pdfplumber
import docx
from pathlib import Path
from io import BytesIO

def extract_text_from_pdf(file_stream) -> str:
    """Extracts text from a PDF file stream."""
    text = ""
    try:
        with pdfplumber.open(file_stream) as pdf:
            for page in pdf.pages:
                text += page.extract_text() or ""
    except Exception as e:
        return f"Error reading PDF: {str(e)}"
    return text

def extract_text_from_docx(file_stream) -> str:
    """Extracts text from a DOCX file stream."""
    try:
        doc = docx.Document(file_stream)
        return "\n".join([para.text for para in doc.paragraphs])
    except Exception as e:
        return f"Error reading DOCX: {str(e)}"

def extract_text_from_txt(file_stream) -> str:
    """Extracts text from a TXT file stream."""
    try:
        return file_stream.read().decode("utf-8")
    except Exception as e:
        return f"Error reading TXT: {str(e)}"

def parse_file(uploaded_file) -> str:
    """Dispatches to the correct extractor based on file type."""
    if uploaded_file is None:
        return ""
    
    # Streamlit UploadedFile has 'type' and 'name' attributes
    file_type = uploaded_file.name.split('.')[-1].lower()
    
    if file_type == 'pdf':
        return extract_text_from_pdf(uploaded_file)
    elif file_type == 'docx':
        return extract_text_from_docx(uploaded_file)
    elif file_type == 'txt':
        return extract_text_from_txt(uploaded_file)
    else:
        return "Unsupported file format."
