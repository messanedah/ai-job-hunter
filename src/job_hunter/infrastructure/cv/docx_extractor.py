"""Implémentation du port `CvTextPort` : extraction de texte depuis un fichier `.docx`, avec cache.

Le CV source (coordonnées réelles) vit hors de ce dépôt public — seul un cache local dérivé de son
contenu (`.cache/`, gitignored) est conservé, jamais le fichier lui-même ni son contenu en clair
dans l'historique git.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from docx import Document

from job_hunter.application.ports.cv_text import CvTextPort

DEFAULT_CACHE_PATH = Path(".cache/cv_text_cache.json")


class DocxCvTextExtractor(CvTextPort):
    """Extrait le texte d'un CV `.docx` (paragraphes + tableaux), avec cache par hash de contenu."""

    def __init__(self, docx_path: str, cache_path: Path = DEFAULT_CACHE_PATH) -> None:
        self._docx_path = Path(docx_path)
        self._cache_path = cache_path

    def get_text(self) -> str:
        current_hash = self._file_hash()
        cached = self._read_cache()
        if cached is not None and cached.get("source_hash") == current_hash:
            return str(cached["text"])
        return self.refresh()

    def refresh(self) -> str:
        text = self._extract_text()
        self._write_cache(text)
        return text

    def _file_hash(self) -> str:
        return hashlib.sha256(self._docx_path.read_bytes()).hexdigest()

    def _extract_text(self) -> str:
        document = Document(str(self._docx_path))
        parts = [paragraph.text for paragraph in document.paragraphs if paragraph.text.strip()]
        for table in document.tables:
            for row in table.rows:
                for cell in row.cells:
                    if cell.text.strip():
                        parts.append(cell.text)
        return "\n".join(parts)

    def _read_cache(self) -> dict[str, str] | None:
        if not self._cache_path.exists():
            return None
        try:
            data = json.loads(self._cache_path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            return None
        return data if isinstance(data, dict) else None

    def _write_cache(self, text: str) -> None:
        self._cache_path.parent.mkdir(parents=True, exist_ok=True)
        payload = {"source_hash": self._file_hash(), "text": text}
        self._cache_path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
