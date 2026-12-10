import os, hashlib, json
from pathlib import Path
from typing import List, Dict
import chromadb
from chromadb.utils.embedding_functions import FastEmbedEmbeddingFunction

BASE_DIR=Path(__file__).resolve().parents[1]
DATA_DIR=BASE_DIR/"data"
CHROMA_DIR=Path(os.getenv("CHROMA_PATH",str(BASE_DIR/"chroma_db")))
CHROMA_DIR.mkdir(parents=True,exist_ok=True)
DATA_DIR.mkdir(parents=True,exist_ok=True)

embedding_fn=FastEmbedEmbeddingFunction(model_name="BAAI/bge-small-en-v1.5")
client=chromadb.PersistentClient(path=str(CHROMA_DIR))
collection=client.get_or_create_collection(
    name="foodora_knowledge",
    embedding_function=embedding_fn,
    metadata={"hnsw:space":"cosine"}
)

def chunk_text(text:str, chunk_size:int=700, overlap:int=100)->List[str]:
    text=" ".join(text.split())
    if not text: return []
    chunks=[]
    start=0
    while start<len(text):
        end=min(start+chunk_size,len(text))
        piece=text[start:end].strip()
        if piece: chunks.append(piece)
        if end==len(text): break
        start=max(0,end-overlap)
    return chunks

def _read_data_files()->List[Dict[str,str]]:
    docs=[]
    for path in DATA_DIR.rglob("*"):
        if not path.is_file(): continue
        suffix=path.suffix.lower()
        try:
            if suffix in (".txt",".md"):
                content=path.read_text(encoding="utf-8")
            elif suffix==".json":
                content=json.dumps(json.loads(path.read_text(encoding="utf-8")),ensure_ascii=False,indent=2)
            elif suffix==".pdf":
                from pypdf import PdfReader
                reader=PdfReader(str(path))
                content="\n".join(page.extract_text() or "" for page in reader.pages)
            else:
                continue
            if content.strip():
                docs.append({"source":path.name,"content":content})
        except Exception as exc:
            print(f"Could not read {path.name}: {exc}")
    return docs

def sync_knowledge(db):
    documents=[]
    # Database knowledge entries are included in the semantic index.
    try:
        for item in db.query(__import__("main").Knowledge).all():
            documents.append({"source":item.title,"content":item.content})
    except Exception as exc:
        print("Database knowledge sync warning:",repr(exc))
    documents.extend(_read_data_files())

    ids=[]; texts=[]; metas=[]
    for doc in documents:
        for index,chunk in enumerate(chunk_text(doc["content"])):
            key=f"{doc['source']}|{index}|{chunk}"
            doc_id=hashlib.sha256(key.encode("utf-8")).hexdigest()
            ids.append(doc_id); texts.append(chunk)
            metas.append({"source":doc["source"],"chunk":index})
    if ids:
        collection.upsert(ids=ids,documents=texts,metadatas=metas)

def retrieve_context(question:str,top_k:int=5)->List[Dict]:
    if collection.count()==0: return []
    result=collection.query(query_texts=[question],n_results=min(top_k,collection.count()))
    found=[]
    docs=(result.get("documents") or [[]])[0]
    metas=(result.get("metadatas") or [[]])[0]
    distances=(result.get("distances") or [[]])[0]
    for doc,meta,distance in zip(docs,metas,distances):
        found.append({
            "content":doc,
            "source":(meta or {}).get("source","FOODORA knowledge"),
            "score":round(1-float(distance),4)
        })
    return found
