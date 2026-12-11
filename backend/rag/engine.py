
import os
import hashlib
import json
from pathlib import Path
from typing import List, Dict

import chromadb
from chromadb.utils.embedding_functions import DefaultEmbeddingFunction


# ==========================================
# PATH CONFIGURATION
# ==========================================

BASE_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = BASE_DIR / "data"

CHROMA_DIR = Path(
    os.getenv("CHROMA_PATH", str(BASE_DIR / "chroma_db"))
)

DATA_DIR.mkdir(parents=True, exist_ok=True)
CHROMA_DIR.mkdir(parents=True, exist_ok=True)


# ==========================================
# CHROMADB CONFIGURATION
# ==========================================

embedding_fn = DefaultEmbeddingFunction()

client = chromadb.PersistentClient(
    path=str(CHROMA_DIR)
)

collection = client.get_or_create_collection(
    name="foodora_knowledge",
    embedding_function=embedding_fn,
    metadata={"hnsw:space": "cosine"}
)


# ==========================================
# TEXT CHUNKING
# ==========================================

def chunk_text(
    text: str,
    chunk_size: int = 700,
    overlap: int = 100
) -> List[str]:

    text = " ".join(text.split())

    if not text:
        return []

    chunks = []
    start = 0

    while start < len(text):

        end = min(start + chunk_size, len(text))

        piece = text[start:end].strip()

        if piece:
            chunks.append(piece)

        if end == len(text):
            break

        start = end - overlap

    return chunks


# ==========================================
# READ FOODORA DATA FILES
# ==========================================

def _read_data_files() -> List[Dict[str, str]]:

    docs = []

    for path in DATA_DIR.rglob("*"):

        if not path.is_file():
            continue

        suffix = path.suffix.lower()

        try:

            if suffix in (".txt", ".md"):

                content = path.read_text(
                    encoding="utf-8"
                )

            elif suffix == ".json":

                content = json.dumps(
                    json.loads(
                        path.read_text(encoding="utf-8")
                    ),
                    ensure_ascii=False,
                    indent=2
                )

            elif suffix == ".pdf":

                from pypdf import PdfReader

                reader = PdfReader(str(path))

                content = "\n".join(
                    page.extract_text() or ""
                    for page in reader.pages
                )

            else:
                continue

            if content.strip():

                docs.append({
                    "source": path.name,
                    "content": content
                })

        except Exception as exc:

            print(
                f"Could not read {path.name}: {repr(exc)}"
            )

    return docs


# ==========================================
# SYNCHRONIZE KNOWLEDGE
# ==========================================

def sync_knowledge(db):

    documents = []

    # Read database knowledge
    try:

        from main import Knowledge

        for item in db.query(Knowledge).all():

            documents.append({
                "source": item.title,
                "content": item.content
            })

    except Exception as exc:

        print(
            "Database knowledge sync warning:",
            repr(exc)
        )

    # Read PDF, TXT, JSON and MD files
    documents.extend(_read_data_files())

    ids = []
    texts = []
    metadatas = []

    # Create document chunks
    for doc in documents:

        for index, chunk in enumerate(
            chunk_text(doc["content"])
        ):

            key = (
                f"{doc['source']}|{index}|{chunk}"
            )

            doc_id = hashlib.sha256(
                key.encode("utf-8")
            ).hexdigest()

            ids.append(doc_id)
            texts.append(chunk)

            metadatas.append({
                "source": doc["source"],
                "chunk": index
            })

    # Find existing document IDs.
    # Avoid embedding the same content again.
    existing_data = collection.get(
        include=["metadatas"]
    )

    existing_ids = set(
        existing_data.get("ids", [])
    )

    desired_ids = set(ids)

    # Remove outdated or deleted knowledge chunks
    stale_ids = list(
        existing_ids - desired_ids
    )

    if stale_ids:

        collection.delete(ids=stale_ids)

        print(
            f"Removed {len(stale_ids)} outdated knowledge chunks."
        )

    # Add only new chunks
    new_items = [
        (doc_id, text, metadata)
        for doc_id, text, metadata in zip(
            ids,
            texts,
            metadatas
        )
        if doc_id not in existing_ids
    ]

    if new_items:

        collection.add(
            ids=[item[0] for item in new_items],
            documents=[item[1] for item in new_items],
            metadatas=[item[2] for item in new_items]
        )

    print(
        f"FOODORA knowledge sync completed. "
        f"Total chunks: {len(ids)}, "
        f"New chunks: {len(new_items)}"
    )


# ==========================================
# RETRIEVE RELEVANT KNOWLEDGE
# ==========================================

def retrieve_context(
    question: str,
    top_k: int = 5
) -> List[Dict]:

    total = collection.count()

    if total == 0:
        return []

    result = collection.query(
        query_texts=[question],
        n_results=min(top_k, total)
    )

    found = []

    docs = (result.get("documents") or [[]])[0]
    metas = (result.get("metadatas") or [[]])[0]
    distances = (result.get("distances") or [[]])[0]

    for doc, meta, distance in zip(
        docs,
        metas,
        distances
    ):

        found.append({
            "content": doc,
            "source": (meta or {}).get(
                "source",
                "FOODORA knowledge"
            ),
            "score": round(
                1 - float(distance),
                4
            )
        })

    return found
