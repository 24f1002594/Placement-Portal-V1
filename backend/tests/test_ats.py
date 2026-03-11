from io import BytesIO
import shutil

import pytest
from docx import Document

from backend.application.funcs.ats import (
    build_recommendations,
    extract_resume,
    parse_resume,
    validate_profile_resume,
)
from backend.application.funcs.analytics import ats_score


def make_docx(text: str) -> bytes:
    document = Document()
    for line in text.splitlines():
        if line.lower() in {"education", "experience", "skills"}:
            document.add_heading(line, level=2)
        else:
            document.add_paragraph(line)
    output = BytesIO()
    document.save(output)
    return output.getvalue()


def test_docx_extraction_and_resume_sections_are_parsed_in_memory():
    content = make_docx(
        "Ravi Kumar\nravi@example.com\nSkills\nPython, React, SQL\n"
        "Education\nB.Tech Computer Science, 2026\nExperience\nSoftware intern"
    )
    extracted, file_type = extract_resume(content, "resume.docx")
    parsed = parse_resume(extracted)

    assert file_type == "docx"
    assert "Ravi Kumar" in extracted
    assert parsed["email"] == "ravi@example.com"
    assert {"python", "react", "sql"}.issubset(set(parsed["skills"]))
    assert parsed["education"] == ["B.Tech Computer Science, 2026"]
    assert parsed["experience"] == ["Software intern"]
    assert parsed["completeness_score"] == 100


def test_ats_score_is_exact_keyword_overlap_and_includes_preference_phrases():
    result = ats_score("Built REST API services with Python", "Python and React developer", "REST API")
    assert result["matched"] == ["api", "python", "rest", "rest api"]
    assert result["missing"] == ["developer", "react"]
    assert result["total_keywords"] == 6
    assert result["score"] == 67


def test_resume_file_type_and_content_must_agree():
    with pytest.raises(ValueError, match="PDF signature"):
        extract_resume(b"not a pdf", "resume.pdf")
    with pytest.raises(ValueError, match="DOCX document"):
        validate_profile_resume(b"PK invalid archive", ".docx")
    with pytest.raises(ValueError, match="PDF or DOCX"):
        extract_resume(b"legacy", "resume.doc")


def test_resume_recommendations_are_based_on_detected_sections_and_missing_terms():
    parsed = parse_resume("Ravi Kumar\nravi@example.com\nSkills\nPython")
    advice = build_recommendations(parsed, ["react", "postgresql"])
    assert any("education section" in item for item in advice)
    assert any("experience section" in item for item in advice)
    assert any("react, postgresql" in item for item in advice)


def test_profile_resume_upload_rejects_files_over_the_size_limit():
    with pytest.raises(ValueError, match="6 MB"):
        validate_profile_resume(b"%PDF-" + b"x" * (6 * 1024 * 1024), ".pdf")


def test_scanned_pdf_uses_local_ocr_when_tesseract_is_available():
    if not shutil.which("tesseract"):
        pytest.skip("Tesseract is an optional system dependency for local OCR")
    fitz = pytest.importorskip("fitz")
    from PIL import Image, ImageDraw, ImageFont

    image = Image.new("RGB", (1200, 350), "white")
    draw = ImageDraw.Draw(image)
    draw.text((50, 60), "Ravi Kumar", font=ImageFont.load_default(size=52), fill="black")
    draw.text((50, 150), "ravi.kumar@example.com", font=ImageFont.load_default(size=42), fill="black")
    image_bytes = BytesIO()
    image.save(image_bytes, format="PNG")

    document = fitz.open()
    page = document.new_page(width=600, height=175)
    page.insert_image(page.rect, stream=image_bytes.getvalue())
    pdf_bytes = document.tobytes()
    document.close()

    extracted, file_type = extract_resume(pdf_bytes, "scanned-resume.pdf")
    assert file_type == "pdf"
    assert "Ravi Kumar" in extracted
    assert "ravi.kumar@example.com" in extracted
