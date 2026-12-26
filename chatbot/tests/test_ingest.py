# tests/test_ingest.py
# Unit tests de la resolución de archivos para ingesta RAG multi-documento.

from pathlib import Path

import pytest

from scripts.ingest import collect_markdown_files


def _touch(path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("contenido", encoding="utf-8")
    return path


def test_una_carpeta_expande_todos_los_md_en_orden_estable(tmp_path):
    _touch(tmp_path / "guia.md")
    _touch(tmp_path / "regras.md")
    _touch(tmp_path / "sub" / "extra.md")
    (tmp_path / "notas.txt").write_text("no es md", encoding="utf-8")

    result = collect_markdown_files([str(tmp_path)])

    assert [p.name for p in result] == ["guia.md", "regras.md", "extra.md"]


def test_archivos_individuales_se_conservan(tmp_path):
    doc = _touch(tmp_path / "a.md")
    otro = _touch(tmp_path / "b.md")

    result = collect_markdown_files([str(otro), str(doc)])

    assert result == [doc, otro]


def test_deduplica_cuando_un_archivo_cae_dentro_de_una_carpeta(tmp_path):
    doc = _touch(tmp_path / "a.md")

    result = collect_markdown_files([str(doc), str(tmp_path)])

    assert result == [doc]


def test_ignora_rutas_que_no_existen(tmp_path):
    doc = _touch(tmp_path / "a.md")

    result = collect_markdown_files([str(doc), str(tmp_path / "fantasma.md")])

    assert result == [doc]


def test_error_claro_si_no_hay_ningun_md(tmp_path):
    (tmp_path / "leeme.txt").write_text("nada", encoding="utf-8")

    with pytest.raises(ValueError, match="markdown"):
        collect_markdown_files([str(tmp_path)])
