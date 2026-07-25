import os
import json
import csv
from pypdf import PdfReader
from docx import Document
from pptx import Presentation
from openpyxl import load_workbook
from bs4 import BeautifulSoup


def extract_text_from_pdf(file_path: str) -> str:
    """Extrae el texto de un PDF página por página, marcando cada una."""
    text_content = []
    reader = PdfReader(file_path)
    for page_num, page in enumerate(reader.pages):
        page_text = page.extract_text() or ""
        if page_text.strip():
            text_content.append(f"[Página {page_num + 1}]\n{page_text}")
    return "\n\n".join(text_content)


def extract_text_from_docx(file_path: str) -> str:
    """Extrae el texto de un archivo DOCX, incluyendo párrafos y celdas de tablas."""
    doc = Document(file_path)
    text_content = []

    for para in doc.paragraphs:
        if para.text.strip():
            text_content.append(para.text)

    # Extrae el contenido de las tablas del documento
    for table in doc.tables:
        for row in table.rows:
            row_text = " | ".join(cell.text.strip() for cell in row.cells if cell.text.strip())
            if row_text:
                text_content.append(row_text)

    return "\n".join(text_content)


def extract_text_from_xlsx(file_path: str) -> str:
    """
    Extrae los datos de un archivo Excel y los representa como texto estructurado.
    
    Trata la primera fila de cada hoja como encabezado y formatea cada fila
    como pares clave-valor separados por comas.
    """
    wb = load_workbook(file_path, data_only=True)
    text_content = []

    for sheet_name in wb.sheetnames:
        sheet = wb[sheet_name]
        text_content.append(f"--- Hoja: {sheet_name} ---")

        rows = list(sheet.iter_rows(values_only=True))
        if not rows:
            continue

        headers = [str(cell) if cell is not None else "" for cell in rows[0]]

        for r_idx, row in enumerate(rows[1:], start=2):
            row_vals = []
            for c_idx, val in enumerate(row):
                header = headers[c_idx] if c_idx < len(headers) and headers[c_idx] else f"Columna {c_idx + 1}"
                if val is not None:
                    row_vals.append(f"{header}: {val}")
            if row_vals:
                text_content.append(f"Fila {r_idx}: {', '.join(row_vals)}")

    return "\n".join(text_content)


def extract_text_from_pptx(file_path: str) -> str:
    """Extrae el texto de cada diapositiva de una presentación PowerPoint."""
    prs = Presentation(file_path)
    text_content = []
    for idx, slide in enumerate(prs.slides):
        slide_text = [f"--- Diapositiva {idx + 1} ---"]
        for shape in slide.shapes:
            if hasattr(shape, "text") and shape.text.strip():
                slide_text.append(shape.text.strip())
        text_content.append("\n".join(slide_text))
    return "\n\n".join(text_content)


def extract_text_from_markdown(file_path: str) -> str:
    """Lee el contenido de un archivo Markdown directamente como texto plano."""
    with open(file_path, "r", encoding="utf-8") as f:
        return f.read()


def extract_text_from_csv(file_path: str) -> str:
    """
    Extrae los datos de un CSV y los representa como texto estructurado.
    
    Trata la primera fila como encabezado y formatea cada fila siguiente
    como pares clave-valor separados por comas.
    """
    text_content = []
    with open(file_path, "r", encoding="utf-8") as f:
        reader = csv.reader(f)
        rows = list(reader)
        if not rows:
            return ""

        headers = [h.strip() for h in rows[0]]
        for idx, row in enumerate(rows[1:], start=2):
            row_vals = []
            for col_idx, val in enumerate(row):
                header = headers[col_idx] if col_idx < len(headers) and headers[col_idx] else f"Columna {col_idx + 1}"
                row_vals.append(f"{header}: {val.strip()}")
            text_content.append(f"Registro {idx}: {', '.join(row_vals)}")

    return "\n".join(text_content)


def extract_text_from_json(file_path: str) -> str:
    """Lee un archivo JSON y lo serializa como texto con sangría legible."""
    with open(file_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    return json.dumps(data, indent=2, ensure_ascii=False)


def extract_text_from_html(file_path: str) -> str:
    """Extrae el texto visible de un HTML eliminando etiquetas, scripts y estilos."""
    with open(file_path, "r", encoding="utf-8") as f:
        soup = BeautifulSoup(f.read(), "html.parser")

    # Elimina elementos que no contienen texto visible para el usuario
    for tag in soup(["script", "style"]):
        tag.decompose()

    return soup.get_text(separator="\n").strip()


def extract_document_content(file_path: str) -> str:
    """
    Detecta el tipo de archivo por su extensión y delega la extracción
    al parser correspondiente.
    
    Lanza ValueError si la extensión no está entre los formatos soportados.
    """
    ext = os.path.splitext(file_path)[1].lower()

    if ext == ".pdf":
        return extract_text_from_pdf(file_path)
    elif ext == ".docx":
        return extract_text_from_docx(file_path)
    elif ext == ".xlsx":
        return extract_text_from_xlsx(file_path)
    elif ext == ".pptx":
        return extract_text_from_pptx(file_path)
    elif ext == ".md":
        return extract_text_from_markdown(file_path)
    elif ext == ".csv":
        return extract_text_from_csv(file_path)
    elif ext == ".json":
        return extract_text_from_json(file_path)
    elif ext in [".html", ".htm"]:
        return extract_text_from_html(file_path)
    else:
        raise ValueError(f"Formato de archivo no soportado: {ext}")


# Bloque de prueba desde la línea de comandos: python parser.py <ruta_del_archivo>
if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1:
        test_file = sys.argv[1]
        try:
            content = extract_document_content(test_file)
            print(f"=== CONTENIDO EXTRAÍDO DE {os.path.basename(test_file)} ===")
            print(content[:500])
            print("=" * 50)
        except Exception as e:
            print(f"Error al procesar {test_file}: {e}")
    else:
        print("Uso: python parser.py <ruta_del_archivo>")
