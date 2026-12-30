from functools import lru_cache
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from typing import Any
from zipfile import BadZipFile, ZipFile

import chromadb
import ollama
import pandas as pd
from docx import Document
from pypdf import PdfReader


EMBEDDING_MODEL = "nomic-embed-text"
CHUNK_SIZE = 1000
CHUNK_OVERLAP = 150
SUPPORTED_EXTENSIONS = {"docx", "pdf", "xlsx", "xls"}
MAX_ARCHIVE_MEMBER_SIZE = 50 * 1024 * 1024
MAX_ARCHIVE_TOTAL_SIZE = 200 * 1024 * 1024


@lru_cache(maxsize=1)
def get_collection():
    # Keep one persistent Chroma collection available across Streamlit reruns.
    client = chromadb.PersistentClient(
        path=str(Path(__file__).parent / "chroma_db")
    )
    return client.get_or_create_collection(
        name="policy_documents",
        metadata={"hnsw:space": "cosine"},
    )


def extract_docx_text(content: bytes) -> str:
    # Read paragraphs and tables so policy details in either layout are indexed.
    document = Document(BytesIO(content))
    sections = [
        paragraph.text.strip()
        for paragraph in document.paragraphs
        if paragraph.text.strip()
    ]

    for table in document.tables:
        for row in table.rows:
            row_text = " | ".join(cell.text.strip() for cell in row.cells)
            if row_text.strip():
                sections.append(row_text)

    return "\n\n".join(sections)


def extract_pdf_text(content: bytes) -> str:
    reader = PdfReader(BytesIO(content))
    pages = []
    for page_number, page in enumerate(reader.pages, start=1):
        page_text = (page.extract_text() or "").strip()
        if page_text:
            pages.append(f"Page {page_number}:\n{page_text}")
    return "\n\n".join(pages)


def extract_excel_text(file_name: str, content: bytes) -> str:
    extension = file_name.lower().rsplit(".", 1)[-1]
    excel_file = pd.ExcelFile(BytesIO(content), engine="openpyxl" if extension == "xlsx" else "xlrd")
    sheets = []
    for sheet_name in excel_file.sheet_names:
        frame = pd.read_excel(excel_file, sheet_name=sheet_name)
        frame = frame.dropna(how="all").fillna("")
        if frame.empty:
            continue
        rows = [" | ".join(str(value) for value in row) for row in frame.astype(str).itertuples(index=False, name=None)]
        header = " | ".join(str(column) for column in frame.columns)
        sheets.append(f"Sheet: {sheet_name}\n{header}\n" + "\n".join(rows))
    return "\n\n".join(sheets)


def chunk_text(text: str) -> list[str]:
    # Split by character count and overlap chunks to preserve nearby context.
    chunks = []
    start = 0

    while start < len(text):
        end = min(start + CHUNK_SIZE, len(text))
        if end < len(text):
            boundary = text.rfind(" ", start, end)
            if boundary > start:
                end = boundary

        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)

        if end == len(text):
            break
        start = max(end - CHUNK_OVERLAP, start + 1)

    return chunks


def index_document(file_name: str, content: bytes) -> int:
    extension = file_name.lower().rsplit(".", 1)[-1]
    if extension == "docx":
        text = extract_docx_text(content)
    elif extension == "pdf":
        text = extract_pdf_text(content)
    elif extension in {"xlsx", "xls"}:
        text = extract_excel_text(file_name, content)
    else:
        raise ValueError("Unsupported document format.")
    if not text.strip():
        raise ValueError("The document contains no readable text.")

    chunks = chunk_text(text)
    document_id = sha256(file_name.encode("utf-8") + b"\0" + content).hexdigest()

    # Create one local Ollama embedding for each chunk before storing it.
    embedding_response = ollama.embed(model=EMBEDDING_MODEL, input=chunks)
    embeddings = embedding_response.embeddings
    if len(embeddings) != len(chunks):
        raise RuntimeError("Ollama returned a different number of embeddings than chunks.")

    collection = get_collection()
    ids = [f"{document_id}-{index}" for index in range(len(chunks))]
    metadatas = [
        {"source": file_name, "chunk": index + 1, "document_id": document_id}
        for index in range(len(chunks))
    ]
    collection.upsert(
        ids=ids,
        documents=chunks,
        embeddings=embeddings,
        metadatas=metadatas,
    )

    # Remove obsolete chunks when a document is re-indexed with new content.
    existing = collection.get(where={"source": file_name}, include=["metadatas"])
    stale_ids = [
        old_id
        for old_id, metadata in zip(existing["ids"], existing["metadatas"] or [])
        if metadata.get("document_id") != document_id
    ]
    if stale_ids:
        collection.delete(ids=stale_ids)

    retrieve_chunks.cache_clear()
    return len(chunks)


def index_archive(_archive_name: str, content: bytes) -> tuple[int, list[str], list[str]]:
    supported = []
    skipped = []
    total_size = 0
    chunk_count = 0

    try:
        with ZipFile(BytesIO(content)) as archive:
            for member in archive.infolist():
                if member.is_dir():
                    continue

                member_name = member.filename.replace("\\", "/")
                extension = member_name.lower().rsplit(".", 1)[-1]
                if extension not in SUPPORTED_EXTENSIONS:
                    skipped.append(member_name)
                    continue
                if member.file_size > MAX_ARCHIVE_MEMBER_SIZE:
                    skipped.append(f"{member_name} (exceeds 50 MB limit)")
                    continue

                total_size += member.file_size
                if total_size > MAX_ARCHIVE_TOTAL_SIZE:
                    raise ValueError("ZIP contents exceed the 200 MB limit.")

                member_content = archive.read(member)
                chunk_count += index_document(member_name, member_content)
                supported.append(member_name)
    except BadZipFile as exc:
        raise ValueError("The uploaded file is not a valid ZIP archive.") from exc

    if not supported:
        raise ValueError("No supported PDF, DOCX, or Excel files were found in the ZIP.")

    return chunk_count, supported, skipped


@lru_cache(maxsize=128)
def retrieve_chunks(question: str, limit: int = 4) -> tuple[tuple[str, dict[str, Any]], ...]:
    # Embed the question and search the nearest indexed policy passages.
    collection = get_collection()
    result = ollama.embed(model=EMBEDDING_MODEL, input=question)
    query_embedding = result.embeddings[0]
    matches = collection.query(
        query_embeddings=[query_embedding],
        n_results=min(limit, collection.count()),
        include=["documents", "metadatas"],
    )

    documents = matches["documents"][0] or []
    metadatas = matches["metadatas"][0] or []
    return tuple(zip(documents, metadatas))
