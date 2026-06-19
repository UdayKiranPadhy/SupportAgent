"""Retrieval-Augmented Generation pipeline.

Loads the knowledge base (`.txt` / `.md` / `.pdf`), chunks it, embeds each chunk
with Gemini, and indexes it in a persistent ChromaDB collection configured for
**cosine** similarity. At query time it embeds the question and returns the
top-k most similar chunks with a confidence score.
"""
import os

import chromadb

try:  # modern package
    from langchain_text_splitters import RecursiveCharacterTextSplitter
except ImportError:  # fallback to the classic import path
    from langchain.text_splitter import RecursiveCharacterTextSplitter

from . import config, gemini_client

# File extensions we know how to read.
SUPPORTED_EXTS = (".txt", ".md", ".pdf")


# --------------------------------------------------------------------------
# Document loading
# --------------------------------------------------------------------------
def load_document(path: str) -> str:
    """Read a knowledge-base file into plain text, dispatching on extension."""
    ext = os.path.splitext(path)[1].lower()
    if ext in (".txt", ".md"):
        with open(path, "r", encoding="utf-8") as f:
            return f.read()
    if ext == ".pdf":
        from pypdf import PdfReader

        reader = PdfReader(path)
        return "\n".join((page.extract_text() or "") for page in reader.pages)
    raise ValueError(f"Unsupported file type: {path}")


def iter_data_files(data_dir: str):
    """Yield absolute paths of supported files in `data_dir`, sorted for
    deterministic chunk ids."""
    for name in sorted(os.listdir(data_dir)):
        if name.lower().endswith(SUPPORTED_EXTS):
            yield os.path.join(data_dir, name)


# --------------------------------------------------------------------------
# Pipeline
# --------------------------------------------------------------------------
class LocalRAGPipeline:
    """Wraps the persistent vector store and the embed/ingest/retrieve logic."""

    def __init__(self, db_dir: str = config.CHROMA_DIR):
        self.chroma_client = chromadb.PersistentClient(path=db_dir)
        self.collection = self._get_collection()
        self.splitter = RecursiveCharacterTextSplitter(
            chunk_size=config.CHUNK_SIZE,
            chunk_overlap=config.CHUNK_OVERLAP,
            separators=["\n\n", "\n", " ", ""],  # paragraphs → lines → words → chars
        )

    def _get_collection(self):
        """Create (or open) the collection with cosine distance. ChromaDB
        defaults to L2; cosine makes `score = 1 - distance` a true cosine
        similarity. Handles both the modern and legacy config APIs."""
        try:  # modern ChromaDB (>=1.0) configuration API
            return self.chroma_client.get_or_create_collection(
                name=config.COLLECTION_NAME,
                configuration={"hnsw": {"space": "cosine"}},
            )
        except Exception:  # fall back to the legacy metadata-based config
            return self.chroma_client.get_or_create_collection(
                name=config.COLLECTION_NAME,
                metadata={"hnsw:space": "cosine"},
            )

    def get_embedding(self, text: str, task_type: str = "RETRIEVAL_DOCUMENT") -> list:
        return gemini_client.embed_text(text, task_type=task_type)

    def count(self) -> int:
        return self.collection.count()

    def ingest_document(self, doc_name: str, content: str) -> int:
        """Chunk a document and add its chunks to the store. Idempotent: if the
        source is already indexed, it is skipped (so we never re-embed)."""
        existing = self.collection.get(where={"source": doc_name}, limit=1)
        if existing and existing.get("ids"):
            return 0

        chunks = self.splitter.split_text(content)
        added = 0
        for idx, chunk in enumerate(chunks):
            if not chunk.strip():
                continue
            embedding = self.get_embedding(chunk, task_type="RETRIEVAL_DOCUMENT")
            self.collection.add(
                ids=[f"{doc_name}_chunk_{idx}"],
                embeddings=[embedding],
                metadatas=[{"source": doc_name, "chunk_index": idx}],
                documents=[chunk],
            )
            added += 1
        return added

    def retrieve_context(self, query: str, top_k: int = None) -> list:
        """Return the top-k chunks most similar to `query`, each as a dict with
        text, source, chunk_index, and a cosine-similarity `score` in [-1, 1]."""
        top_k = top_k or config.TOP_K
        if self.collection.count() == 0:
            return []

        query_vector = self.get_embedding(query, task_type="RETRIEVAL_QUERY")
        results = self.collection.query(
            query_embeddings=[query_vector],
            n_results=min(top_k, self.collection.count()),
        )

        items = []
        docs = results.get("documents") or [[]]
        metas = results.get("metadatas") or [[]]
        dists = results.get("distances") or [[]]
        for i in range(len(docs[0])):
            distance = dists[0][i] if dists and dists[0] else 0.0
            meta = metas[0][i] if metas and metas[0] else {}
            items.append({
                "text": docs[0][i],
                "source": meta.get("source", "unknown"),
                "chunk_index": meta.get("chunk_index"),
                # cosine space ⇒ distance = 1 - cosine_similarity
                "score": round(1.0 - distance, 4),
            })
        return items


# --------------------------------------------------------------------------
# Index building (run once; the store is persistent)
# --------------------------------------------------------------------------
def build_index(data_dir: str = config.DATA_DIR, db_dir: str = config.CHROMA_DIR,
                rebuild: bool = False, verbose: bool = True) -> LocalRAGPipeline:
    """Build (or load) the persistent index from every supported file in
    `data_dir`. Skips work if the index already exists, unless `rebuild=True`."""
    pipeline = LocalRAGPipeline(db_dir=db_dir)

    if rebuild:
        pipeline.chroma_client.delete_collection(config.COLLECTION_NAME)
        pipeline.collection = pipeline._get_collection()

    if pipeline.count() > 0 and not rebuild:
        if verbose:
            print(f"Index already built ({pipeline.count()} chunks) — skipping.")
        return pipeline

    if not os.path.isdir(data_dir):
        raise FileNotFoundError(f"Data directory not found: {data_dir}")

    total = 0
    for path in iter_data_files(data_dir):
        name = os.path.basename(path)
        content = load_document(path)
        added = pipeline.ingest_document(name, content)
        total += added
        if verbose:
            print(f"  ingested {name}: +{added} chunks")
    if verbose:
        mode = "MOCK" if config.USE_MOCK else "LIVE"
        print(f"Index built [{mode}]: {total} chunks from {data_dir}")
    return pipeline


if __name__ == "__main__":
    import sys

    build_index(rebuild="--rebuild" in sys.argv)
