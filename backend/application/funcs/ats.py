"""Ephemeral resume extraction and explainable matching helpers."""

from __future__ import annotations

from io import BytesIO
import re
import shutil
import subprocess
import zipfile

from docx import Document
try:
    from pypdf import PdfReader
except ImportError:  # Local compatibility for environments that have not reinstalled requirements yet.
    from PyPDF2 import PdfReader

MAX_RESUME_BYTES = 6 * 1024 * 1024
MAX_RESUME_CHARS = 200_000
MAX_DOCX_UNCOMPRESSED = 32 * 1024 * 1024
MAX_PDF_PAGES = 50
MAX_OCR_PAGES = 10
OCR_DPI = 150
OCR_PAGE_TIMEOUT_SECONDS = 15


def _ocr_pdf_page(pdf_document, index: int) -> str:
    executable = shutil.which("tesseract")
    if not executable:
        raise ValueError("Scanned PDF support requires Tesseract with English language data installed.")
    page = bitmap = image = None
    try:
        page = pdf_document[index]
        width, height = page.get_size()
        scale = OCR_DPI / 72
        if width <= 0 or height <= 0 or width * scale * height * scale > 20_000_000:
            raise ValueError("A scanned PDF page is too large to process safely.")
        bitmap = page.render(scale=scale, grayscale=True)
        image = bitmap.to_pil()
        image_buffer = BytesIO()
        image.save(image_buffer, format="PNG")
        result = subprocess.run(
            [executable, "stdin", "stdout", "-l", "eng", "--dpi", str(OCR_DPI)],
            input=image_buffer.getvalue(), capture_output=True, timeout=OCR_PAGE_TIMEOUT_SECONDS, check=False,
        )
        if result.returncode != 0:
            raise ValueError("Tesseract could not read the scanned PDF page. Check its English language data.")
        return result.stdout.decode("utf-8", errors="replace")
    except subprocess.TimeoutExpired as error:
        raise ValueError("OCR took too long on a scanned PDF page. Try a clearer or shorter resume.") from error
    except ValueError:
        raise
    except Exception as error:
        raise ValueError("Local PDF OCR could not process this page.") from error
    finally:
        if image is not None:
            image.close()
        if bitmap is not None:
            bitmap.close()
        if page is not None:
            page.close()

_SKILL_TERMS = (
    "python", "java", "javascript", "typescript", "c++", "c#", ".net", "react", "angular", "vue", "node.js",
    "flask", "django", "fastapi", "spring", "sql", "postgresql", "mysql", "sqlite", "mongodb", "redis",
    "aws", "azure", "gcp", "docker", "kubernetes", "terraform", "linux", "git", "github actions", "ci/cd",
    "html", "css", "rest api", "graphql", "microservices", "machine learning", "deep learning", "pandas", "numpy",
    "tensorflow", "pytorch", "scikit-learn", "data analysis", "data visualization", "excel", "power bi", "tableau",
    "communication", "leadership", "problem solving", "agile", "scrum", "project management",
)
_SECTION_HEADINGS = {
    "education": ("education", "academic background", "qualifications"),
    "experience": ("experience", "work experience", "employment", "professional experience", "internship"),
    "skills": ("skills", "technical skills", "core competencies", "technologies"),
}
_ALL_HEADINGS = {heading for headings in _SECTION_HEADINGS.values() for heading in headings}


def _extract_pdf(data: bytes) -> str:
    if b"%PDF-" not in data[:1024]:
        raise ValueError("The uploaded file does not have a valid PDF signature.")
    try:
        reader = PdfReader(BytesIO(data), strict=True)
        if reader.is_encrypted:
            raise ValueError("Password-protected PDFs are not supported.")
        if len(reader.pages) > MAX_PDF_PAGES:
            raise ValueError(f"PDFs can contain at most {MAX_PDF_PAGES} pages for analysis.")
        extracted_pages = [page.extract_text() or "" for page in reader.pages]
    except ValueError:
        raise
    except Exception as error:
        raise ValueError("The PDF could not be read. Try exporting it as a text-based PDF.") from error
    # Keep normal text extraction fast, and invoke local Tesseract only for
    # pages with no usable text. OCR output remains in memory for this request.
    if any(sum(character.isalnum() for character in text) < 20 for text in extracted_pages):
        try:
            import pypdfium2
            document = pypdfium2.PdfDocument(data)
        except Exception as error:
            raise ValueError("This scanned PDF could not be opened for local OCR.") from error
        try:
            if len(document) != len(extracted_pages):
                raise ValueError("The PDF page structure could not be verified.")
            ocr_pages = 0
            for index in range(len(document)):
                if sum(character.isalnum() for character in extracted_pages[index]) >= 20:
                    continue
                ocr_pages += 1
                if ocr_pages > MAX_OCR_PAGES:
                    raise ValueError(f"OCR supports up to {MAX_OCR_PAGES} scanned pages per resume.")
                extracted_pages[index] = _ocr_pdf_page(document, index)
        finally:
            document.close()
    return _limit_text("\n".join(extracted_pages))


def _extract_docx(data: bytes) -> str:
    try:
        with zipfile.ZipFile(BytesIO(data)) as archive:
            entries = archive.infolist()
            total_size = sum(entry.file_size for entry in entries)
            if len(entries) > 1000 or total_size > MAX_DOCX_UNCOMPRESSED:
                raise ValueError("This Word document is too large to analyze safely.")
            if any(entry.file_size > 0 and entry.compress_size == 0 for entry in entries):
                raise ValueError("The uploaded Word document is invalid.")
            if any(entry.file_size > max(10 * 1024 * 1024, entry.compress_size * 200) for entry in entries):
                raise ValueError("This Word document has an unsafe compression ratio.")
            required = {"[Content_Types].xml", "word/document.xml"}
            if not required.issubset(archive.namelist()):
                raise ValueError("The uploaded file is not a valid DOCX document.")
        document = Document(BytesIO(data))
        text_parts = [paragraph.text for paragraph in document.paragraphs if paragraph.text.strip()]
        for table in document.tables:
            for row in table.rows:
                text_parts.append(" | ".join(cell.text for cell in row.cells))
        return _limit_text("\n".join(text_parts))
    except ValueError:
        raise
    except Exception as error:
        raise ValueError("The Word document could not be read. Please try another DOCX file.") from error


def _limit_text(text: str) -> str:
    if len(text) > MAX_RESUME_CHARS:
        raise ValueError("Extracted resume text is too long to analyze.")
    text = text.replace("\x00", "")
    if not text.strip():
        raise ValueError("No readable text was found. Check the scan quality and try again.")
    return text


def extract_resume(data: bytes, filename: str) -> tuple[str, str]:
    """Extract a supported resume in memory; no file or text is written to disk."""
    if not data:
        raise ValueError("Choose a resume file.")
    if len(data) > MAX_RESUME_BYTES:
        raise ValueError("Resume files must be 6 MB or smaller.")
    extension = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if extension == "pdf":
        return _extract_pdf(data), "pdf"
    if extension == "docx":
        if not data.startswith(b"PK"):
            raise ValueError("The uploaded file does not appear to be a DOCX document.")
        return _extract_docx(data), "docx"
    raise ValueError("Upload a PDF or DOCX resume. Legacy DOC files are not supported for analysis.")


def validate_profile_resume(data: bytes, extension: str) -> None:
    """Check the contents of a profile resume upload before storing it."""
    if not data or len(data) > MAX_RESUME_BYTES:
        raise ValueError("Resume files must be non-empty and 6 MB or smaller.")
    if extension == ".pdf":
        if b"%PDF-" not in data[:1024]:
            raise ValueError("The uploaded file does not have a valid PDF signature.")
        return
    if extension == ".doc":
        if not data.startswith(bytes.fromhex("D0CF11E0A1B11AE1")):
            raise ValueError("The uploaded file does not appear to be a Word DOC document.")
        return
    if extension == ".docx":
        if not data.startswith(b"PK"):
            raise ValueError("The uploaded file does not appear to be a DOCX document.")
        try:
            with zipfile.ZipFile(BytesIO(data)) as archive:
                members = archive.infolist()
                if len(members) > 1000 or sum(member.file_size for member in members) > MAX_DOCX_UNCOMPRESSED:
                    raise ValueError("This Word document is too large to store safely.")
                if not {"[Content_Types].xml", "word/document.xml"}.issubset(archive.namelist()):
                    raise ValueError("The uploaded file is not a valid DOCX document.")
        except zipfile.BadZipFile as error:
            raise ValueError("The uploaded file is not a valid DOCX document.") from error
        return
    raise ValueError("Resume must be a PDF or Word document.")


def _section_lines(text: str, key: str) -> list[str]:
    lines = [line.strip(" \t•*-\u2022") for line in text.splitlines() if line.strip()]
    active = False
    found = []
    headings = _SECTION_HEADINGS[key]
    for line in lines:
        normalized = re.sub(r"[^a-z ]", "", line.lower()).strip()
        if normalized in _ALL_HEADINGS:
            active = normalized in headings
            continue
        if active:
            found.append(line)
    return found[:15]


def parse_resume(text: str) -> dict:
    email = re.search(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", text, re.I)
    phone = re.search(r"(?<!\w)(?:\+?\d[\d ()-]{7,}\d)(?!\w)", text)
    first_line = next((line.strip() for line in text.splitlines() if line.strip()), "")
    name = first_line if len(first_line.split()) <= 5 and not re.search(r"[@\d]", first_line) else None
    skills = [term for term in _SKILL_TERMS if re.search(r"(?<![a-z0-9])" + re.escape(term) + r"(?![a-z0-9])", text.lower())]
    education = _section_lines(text, "education")
    experience = _section_lines(text, "experience")
    completeness = {
        "contact": bool(email or phone),
        "skills": bool(skills or _section_lines(text, "skills")),
        "education": bool(education),
        "experience": bool(experience),
    }
    return {
        "name": name,
        "email": email.group(0) if email else None,
        "phone": phone.group(0).strip() if phone else None,
        "skills": skills,
        "education": education,
        "experience": experience,
        "completeness": completeness,
        "completeness_score": round(sum(completeness.values()) / len(completeness) * 100),
    }


def build_recommendations(parsed: dict, missing: list[str]) -> list[str]:
    recommendations = []
    for field, label in (("contact", "contact details"), ("skills", "a skills section"),
                         ("education", "an education section"), ("experience", "an experience section")):
        if not parsed["completeness"][field]:
            recommendations.append(f"Add {label} if it is relevant to your background.")
    if missing:
        recommendations.append("If accurate, include relevant job terms you can support with experience: " + ", ".join(missing[:5]) + ".")
    return recommendations
