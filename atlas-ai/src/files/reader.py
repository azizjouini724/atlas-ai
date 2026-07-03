import base64
import os
import urllib.parse
import requests

OLLAMA_GENERATE_URL = "http://localhost:11434/api/generate"
VISION_MODEL = "moondream"

MAX_CHARS = 8000  # limite pour éviter de saturer le contexte du LLM texte


def _normalize_path(path: str) -> str:
    """Nettoie le chemin : enlève guillemets, gère les URL file:// et le %20."""
    path = path.strip().strip('"').strip("'")

    if path.lower().startswith("file:///"):
        path = path[8:]  # enlève "file:///"
        path = urllib.parse.unquote(path)  # décode %20 -> espace, etc.
        path = path.replace("/", "\\")

    return path


def _truncate(text: str) -> str:
    if len(text) > MAX_CHARS:
        return text[:MAX_CHARS] + "\n\n[... contenu tronqué, fichier trop long ...]"
    return text


def read_pdf(path: str) -> str:
    import pdfplumber

    text_parts = []
    with pdfplumber.open(path) as pdf:
        for i, page in enumerate(pdf.pages, start=1):
            page_text = page.extract_text() or ""
            text_parts.append(f"--- Page {i} ---\n{page_text}")

    return _truncate("\n\n".join(text_parts))


def read_docx(path: str) -> str:
    import docx

    doc = docx.Document(path)
    paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
    return _truncate("\n".join(paragraphs))


def read_xlsx(path: str) -> str:
    import openpyxl

    wb = openpyxl.load_workbook(path, data_only=True)
    text_parts = []

    for sheet_name in wb.sheetnames:
        sheet = wb[sheet_name]
        text_parts.append(f"--- Feuille : {sheet_name} ---")
        for row in sheet.iter_rows(values_only=True):
            row_text = " | ".join(str(cell) if cell is not None else "" for cell in row)
            if row_text.strip(" |"):
                text_parts.append(row_text)

    return _truncate("\n".join(text_parts))


def read_image(path: str) -> str:
    """Utilise un modèle de vision local (moondream via Ollama) pour décrire
    une image et retranscrire le texte qu'elle contient éventuellement."""
    with open(path, "rb") as f:
        image_b64 = base64.b64encode(f.read()).decode("utf-8")

    prompt = (
        "Décris cette image en détail en français : le contexte, les objets, "
        "les personnes s'il y en a. Si l'image contient du texte, retranscris-le "
        "intégralement aussi."
    )

    payload = {
        "model": VISION_MODEL,
        "prompt": prompt,
        "images": [image_b64],
        "stream": False,
    }

    response = requests.post(OLLAMA_GENERATE_URL, json=payload, timeout=120)
    response.raise_for_status()
    data = response.json()
    return _truncate(data.get("response", "").strip())


def extract_file_content(path: str) -> str:
    """Point d'entrée unique : détecte le type de fichier et extrait le contenu en texte."""
    path = _normalize_path(path)

    if not os.path.isfile(path):
        return f"[Erreur : fichier introuvable -> {path}]"

    ext = os.path.splitext(path)[1].lower()

    try:
        if ext == ".pdf":
            return read_pdf(path)
        elif ext == ".docx":
            return read_docx(path)
        elif ext in (".xlsx", ".xlsm"):
            return read_xlsx(path)
        elif ext in (".png", ".jpg", ".jpeg", ".webp", ".bmp"):
            return read_image(path)
        else:
            return f"[Erreur : type de fichier non supporté -> {ext}]"
    except Exception as e:
        return f"[Erreur lors de la lecture du fichier : {e}]"