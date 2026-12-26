# scripts/ingest.py
# Convierte archivos o carpetas de Markdown en una base de datos vectorial
# (ChromaDB), adaptado de rag-chat-static/ingest.py.
# Flujo: MD -> Texto -> Fragmentos (chunks) -> Vectores (embeddings) -> ChromaDB
#
# Uso (desde chatbot/):
#   python scripts/ingest.py docs/               # todos los .md de una carpeta (recursivo)
#   python scripts/ingest.py a.md sub/b.md       # archivos concretos
#   python scripts/ingest.py docs/guia.md        # sigue aceptando un solo archivo

import argparse
import sys
from pathlib import Path

# Permite importar el paquete app/ ejecutando el script desde cualquier carpeta
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

# TextLoader: lee archivos de texto plano
from langchain_community.document_loaders import TextLoader

# RecursiveCharacterTextSplitter: divide el texto en fragmentos del mismo tamano
from langchain_text_splitters import RecursiveCharacterTextSplitter

# Chroma: base de datos vectorial que guarda y busca por similitud
from langchain_chroma import Chroma

from app.config import settings
from app.core.embeddings import get_embeddings


def collect_markdown_files(inputs: list[str]) -> list[Path]:
    """Resuelve archivos .md y carpetas (recursivo) en una lista ordenada y
    sin duplicados. Rutas inexistentes o no-.md se avisan y se ignoran.

    Lanza ValueError si no queda ningun documento markdown.
    """
    found: dict[str, Path] = {}

    for raw in inputs:
        path = Path(raw)
        if path.is_dir():
            candidates = sorted(path.rglob("*.md"))
        elif path.is_file() and path.suffix.lower() == ".md":
            candidates = [path]
        elif not path.exists():
            print(f"Aviso: no existe la ruta {raw}; se omite")
            candidates = []
        else:
            print(f"Aviso: {raw} no es un archivo .md; se omite")
            candidates = []
        for candidate in candidates:
            found[str(candidate.resolve())] = candidate

    if not found:
        raise ValueError(
            "No se encontraron documentos markdown en: " + ", ".join(inputs)
        )
    return sorted(found.values(), key=lambda p: str(p).casefold())


def main():
    # --- 1. RECIBIR ARCHIVOS/CARPETAS POR LINEA DE COMANDOS ---
    parser = argparse.ArgumentParser(
        description="Ingesta de Markdown a base vectorial ChromaDB"
    )
    parser.add_argument(
        "files",
        nargs="+",
        help="Uno o mas archivos .md o carpetas que los contengan",
    )
    args = parser.parse_args()

    markdown_files = collect_markdown_files(args.files)

    # --- 2. CARGAR LOS DOCUMENTOS ---
    docs = []
    for file in markdown_files:
        loader = TextLoader(str(file), encoding="utf-8")
        docs.extend(loader.load())
    print(f"Documentos cargados: {len(markdown_files)}")

    # --- 3. DIVIDIR EN FRAGMENTOS (CHUNKING) ---
    # chunk_size: 500 caracteres por fragmento
    # chunk_overlap: 50 caracteres de solapamiento para no cortar ideas por la mitad
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=500,
        chunk_overlap=50,
        separators=["\n## ", "\n### ", "\n", ". ", " "],
    )
    chunks = splitter.split_documents(docs)
    print(f"{len(chunks)} chunks generados desde {len(markdown_files)} archivos")

    # --- 4. GUARDAR EN CHROMADB (con los embeddings compartidos) ---
    # Los IDs de chunk son deterministicos por contenido, re-ingestar los
    # mismos archivos sobrescribe en lugar de duplicar.
    settings.chroma_dir.mkdir(parents=True, exist_ok=True)
    Chroma.from_documents(
        documents=chunks,
        embedding=get_embeddings(),
        persist_directory=str(settings.chroma_dir),
    )
    print(f"Base vectorial guardada en {settings.chroma_dir}/")


if __name__ == "__main__":
    main()
