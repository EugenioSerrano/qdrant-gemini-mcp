"""
Extractores de texto para diferentes formatos de documentos.
"""

import os
from pathlib import Path
from typing import Optional
from pypdf import PdfReader
from docx import Document
import markdown
from bs4 import BeautifulSoup


def extract_from_pdf(file_path: str) -> Optional[str]:
    """Extrae texto de un archivo PDF."""
    try:
        reader = PdfReader(file_path)
        text = ""
        for page in reader.pages:
            text += page.extract_text() + "\n"
        return text.strip() if text.strip() else None
    except Exception as e:
        print(f"Error extrayendo texto de PDF {file_path}: {e}")
        return None


def extract_from_docx(file_path: str) -> Optional[str]:
    """Extrae texto de un archivo Word (.docx)."""
    try:
        doc = Document(file_path)
        text = []
        
        # Extraer párrafos
        for paragraph in doc.paragraphs:
            if paragraph.text.strip():
                text.append(paragraph.text)
        
        # Extraer texto de tablas
        for table in doc.tables:
            for row in table.rows:
                for cell in row.cells:
                    if cell.text.strip():
                        text.append(cell.text)
        
        return "\n".join(text).strip() if text else None
    except Exception as e:
        print(f"Error extrayendo texto de Word {file_path}: {e}")
        return None


def extract_from_markdown(file_path: str) -> Optional[str]:
    """Extrae texto de un archivo Markdown (.md)."""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            md_content = f.read()
        
        # Convertir Markdown a HTML
        html = markdown.markdown(md_content)
        
        # Extraer texto plano del HTML
        soup = BeautifulSoup(html, 'html.parser')
        text = soup.get_text(separator='\n', strip=True)
        
        return text.strip() if text.strip() else None
    except Exception as e:
        print(f"Error extrayendo texto de Markdown {file_path}: {e}")
        return None


def extract_from_html(file_path: str) -> Optional[str]:
    """Extrae texto de un archivo HTML."""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            html_content = f.read()
        
        soup = BeautifulSoup(html_content, 'lxml')
        
        # Remover scripts y styles
        for script in soup(["script", "style"]):
            script.decompose()
        
        # Extraer texto
        text = soup.get_text(separator='\n', strip=True)
        
        return text.strip() if text.strip() else None
    except Exception as e:
        print(f"Error extrayendo texto de HTML {file_path}: {e}")
        return None


def extract_from_txt(file_path: str) -> Optional[str]:
    """Extrae texto de un archivo de texto plano (.txt)."""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            text = f.read()
        return text.strip() if text.strip() else None
    except UnicodeDecodeError:
        # Intentar con otra codificación
        try:
            with open(file_path, 'r', encoding='latin-1') as f:
                text = f.read()
            return text.strip() if text.strip() else None
        except Exception as e:
            print(f"Error extrayendo texto de TXT {file_path}: {e}")
            return None
    except Exception as e:
        print(f"Error extrayendo texto de TXT {file_path}: {e}")
        return None


def extract_text(file_path: str) -> Optional[str]:
    """
    Extrae texto de un archivo detectando automáticamente el formato.
    
    Formatos soportados:
    - PDF (.pdf)
    - Word (.docx)
    - Markdown (.md)
    - HTML (.html, .htm)
    - Texto plano (.txt)
    
    Args:
        file_path: Ruta al archivo
        
    Returns:
        Texto extraído o None si falla
    """
    file_ext = Path(file_path).suffix.lower()
    
    extractors = {
        '.pdf': extract_from_pdf,
        '.docx': extract_from_docx,
        '.md': extract_from_markdown,
        '.markdown': extract_from_markdown,
        '.html': extract_from_html,
        '.htm': extract_from_html,
        '.txt': extract_from_txt,
    }
    
    extractor = extractors.get(file_ext)
    
    if extractor:
        return extractor(file_path)
    else:
        print(f"Formato no soportado: {file_ext}")
        return None


def get_supported_extensions():
    """Retorna la lista de extensiones soportadas."""
    return ['.pdf', '.docx', '.md', '.markdown', '.html', '.htm', '.txt']
