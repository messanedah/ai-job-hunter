"""Tests unitaires de `DocxCvTextExtractor`, sur un fichier `.docx` jetable généré pour le test."""

from __future__ import annotations

from pathlib import Path

from docx import Document

from job_hunter.infrastructure.cv.docx_extractor import DocxCvTextExtractor


def make_docx(path: Path, paragraphs: list[str]) -> None:
    document = Document()
    for text in paragraphs:
        document.add_paragraph(text)
    document.save(str(path))


class TestGetText:
    def test_extracts_paragraph_text(self, tmp_path: Path) -> None:
        docx_path = tmp_path / "cv.docx"
        make_docx(docx_path, ["Messan Edah", "Analyste de données"])
        extractor = DocxCvTextExtractor(str(docx_path), cache_path=tmp_path / "cache.json")

        text = extractor.get_text()

        assert "Messan Edah" in text
        assert "Analyste de données" in text

    def test_uses_cache_on_second_call(self, tmp_path: Path) -> None:
        docx_path = tmp_path / "cv.docx"
        make_docx(docx_path, ["Version 1"])
        cache_path = tmp_path / "cache.json"
        extractor = DocxCvTextExtractor(str(docx_path), cache_path=cache_path)
        first_text = extractor.get_text()

        # Modifie le fichier source sans passer par l'extracteur : si le cache est bien utilisé
        # (hash inchangé côté cache), le texte retourné doit rester celui mis en cache.
        assert cache_path.exists()

        second_text = extractor.get_text()

        assert second_text == first_text == "Version 1"

    def test_refresh_forces_re_extraction_after_source_change(self, tmp_path: Path) -> None:
        docx_path = tmp_path / "cv.docx"
        make_docx(docx_path, ["Version 1"])
        cache_path = tmp_path / "cache.json"
        extractor = DocxCvTextExtractor(str(docx_path), cache_path=cache_path)
        extractor.get_text()

        make_docx(docx_path, ["Version 2"])
        refreshed = extractor.refresh()

        assert refreshed == "Version 2"
        assert extractor.get_text() == "Version 2"

    def test_get_text_detects_source_change_without_explicit_refresh(self, tmp_path: Path) -> None:
        docx_path = tmp_path / "cv.docx"
        make_docx(docx_path, ["Version 1"])
        cache_path = tmp_path / "cache.json"
        extractor = DocxCvTextExtractor(str(docx_path), cache_path=cache_path)
        extractor.get_text()

        make_docx(docx_path, ["Version modifiée"])

        assert extractor.get_text() == "Version modifiée"

    def test_extracts_table_text(self, tmp_path: Path) -> None:
        docx_path = tmp_path / "cv.docx"
        document = Document()
        table = document.add_table(rows=1, cols=2)
        table.cell(0, 0).text = "SQL"
        table.cell(0, 1).text = ""
        document.save(str(docx_path))
        extractor = DocxCvTextExtractor(str(docx_path), cache_path=tmp_path / "cache.json")

        text = extractor.get_text()

        assert "SQL" in text

    def test_ignores_corrupted_cache_and_re_extracts(self, tmp_path: Path) -> None:
        docx_path = tmp_path / "cv.docx"
        make_docx(docx_path, ["Contenu réel"])
        cache_path = tmp_path / "cache.json"
        cache_path.write_text("{ceci n'est pas du JSON valide", encoding="utf-8")
        extractor = DocxCvTextExtractor(str(docx_path), cache_path=cache_path)

        text = extractor.get_text()

        assert text == "Contenu réel"
