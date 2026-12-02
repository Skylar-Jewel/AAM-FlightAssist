#RAG Pipeline for AAM Flight Assist - done locally

import json
from pathlib import Path

import numpy as np
from pypdf import PdfReader
from sentence_transformers import SentenceTransformer


#Project configuration
PROJECT_ROOT = Path(__file__).resolve().parent.parent

DOCUMENTS_DIR = PROJECT_ROOT / "documents"
VECTORSTORE_DIR = PROJECT_ROOT / "vectorstore"

CHUNKS_PATH = VECTORSTORE_DIR / "document_chunks.json"
EMBEDDINGS_PATH = VECTORSTORE_DIR / "embeddings.npz"
#Local embedding model
EMBEDDING_MODEL = "BAAI/bge-small-en-v1.5"

#Query instructionfor short search queries
QUERY_INSTRUCTION = (
    "Represent this sentence for searching relevant passages: "
)

_LOCAL_EMBEDDER = None

CHUNK_SIZE = 1200
CHUNK_OVERLAP = 200

EMBEDDING_BATCH_SIZE = 32
DEFAULT_TOP_K = 5

#Document loading ------------------------------------------------------------
def load_documents(directory=DOCUMENTS_DIR):
    """
    Load PDF documents and extract their text page by page.

    Returns:
        List of dictionaries containing:
        - source
        - page
        - text
    """

    documents = []

    directory = Path(directory)

    if not directory.exists():
        raise FileNotFoundError(
            f"Document directory not found: {directory}"
        )

    pdf_files = sorted(directory.rglob("*.pdf"))

    if not pdf_files:
        raise FileNotFoundError(
            f"No PDF documents found in: {directory}"
        )

    for pdf_file in pdf_files:

        print(f"Loading: {pdf_file.name}")

        try:
            reader = PdfReader(str(pdf_file))

            for page_number, page in enumerate(
                reader.pages,
                start=1
            ):

                text = page.extract_text()

                if not text or not text.strip():
                    continue

                documents.append({
                    "source": str(
                        pdf_file.relative_to(directory)
                    ),
                    "page": page_number,
                    "text": text.strip()
                })

        except Exception as error:

            print(
                f"Could not read {pdf_file.name}: {error}"
            )

    print(
        f"Successfully extracted {len(documents)} pages."
    )

    return documents


#Text chunking------------------------------------------------------------------------------------------------
def chunk_documents(
    documents,
    chunk_size=CHUNK_SIZE,
    overlap=CHUNK_OVERLAP
):
    """
    Split extracted page text into smaller chunks.

    Each chunk retains its original document and page number.
    """

    if chunk_size <= 0:
        raise ValueError("chunk_size must be positive")

    if overlap < 0 or overlap >= chunk_size:
        raise ValueError(
            "overlap must be non-negative and smaller than chunk_size"
        )

    chunks = []

    for document in documents:

        text = document["text"]

        start = 0
        chunk_number = 0

        while start < len(text):

            end = min(
                start + chunk_size,
                len(text)
            )

            #Prefer ending at a word boundary
            if end < len(text):
                boundary = text.rfind(" ", start, end)

                if boundary > start + int(chunk_size * 0.7):
                    end = boundary

            chunk_text = text[start:end].strip()

            if chunk_text:

                chunks.append({
                    "source": document["source"],
                    "page": document["page"],
                    "chunk": chunk_number,
                    "text": chunk_text
                })

                chunk_number += 1

            if end >= len(text):
                break

            start = max(end - overlap, start + 1)

    print(f"Created {len(chunks)} text chunks.")

    return chunks


#Embedded generation logic

def get_embedding_model():
    """
    Load the local Sentence Transformer model.

    The model is loaded once and reused for subsequent
    document and query embedding operations.
    """

    global _LOCAL_EMBEDDER

    if _LOCAL_EMBEDDER is None:
        print(f"[RAG] Loading local embedding model: {EMBEDDING_MODEL}")

        _LOCAL_EMBEDDER = SentenceTransformer(
            EMBEDDING_MODEL,
            device="cpu"
        )

        print("[RAG] Local embedding model loaded.")

    return _LOCAL_EMBEDDER


def generate_embeddings(
    texts,
    task_type="RETRIEVAL_DOCUMENT"
):
    """
    Generate normalized embeddings locally.

    Documents use RETRIEVAL_DOCUMENT.
    Search queries use RETRIEVAL_QUERY.

    No external embedding API is required.
    """

    if not texts:
        return np.empty((0, 0), dtype=np.float32)

    model = get_embedding_model()

    if task_type == "RETRIEVAL_QUERY":
        texts = [
            QUERY_INSTRUCTION + text
            for text in texts
        ]

    embeddings = model.encode(
        texts,
        batch_size=EMBEDDING_BATCH_SIZE,
        show_progress_bar=True,
        convert_to_numpy=True,
        normalize_embeddings=True
    )

    embeddings = np.asarray(
        embeddings,
        dtype=np.float32
    )

    if not np.isfinite(embeddings).all():
        raise RuntimeError(
            "Local embedding model produced invalid values."
        )

    print(
        f"[RAG] Generated {len(embeddings)} local embeddings. "
        f"Dimensions: {embeddings.shape[1]}"
    )

    return embeddings



#Detect document change
def get_document_manifest():
    """
    Generate a manifest of PDF files.

    The manifest allows the application to detect when
    documents have changed and the index needs rebuilding.
    """

    manifest = []

    for pdf_file in sorted(
        DOCUMENTS_DIR.rglob("*.pdf")
    ):

        stat = pdf_file.stat()

        manifest.append({
            "source": str(
                pdf_file.relative_to(DOCUMENTS_DIR)
            ),
            "size": stat.st_size,
            "modified": stat.st_mtime_ns
        })

    return manifest


#Building vector index
def build_vector_index(force_rebuild=False):
    """
    Load documents, chunk their contents, generate embeddings,
    and save the resulting index locally.
    """

    VECTORSTORE_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    manifest = {
        "files": get_document_manifest(),
        "model": EMBEDDING_MODEL,
        "chunk_size": CHUNK_SIZE,
        "overlap": CHUNK_OVERLAP,
    }

    if not manifest["files"]:
        raise FileNotFoundError(
            "No PDF files found in the documents directory."
        )

    #Reuse existing index if source PDFs have not changed.
    if (
        not force_rebuild
        and CHUNKS_PATH.exists()
        and EMBEDDINGS_PATH.exists()
    ):

        try:

            with open(
                CHUNKS_PATH,
                "r",
                encoding="utf-8"
            ) as file:

                saved_data = json.load(file)

            if saved_data.get("manifest") == manifest:

                with np.load(
                    EMBEDDINGS_PATH
                ) as saved_embeddings:

                    embeddings = saved_embeddings["embeddings"]

                chunks = saved_data["chunks"]

                if (
                    embeddings.ndim == 2
                    and len(chunks) == len(embeddings)
                    and len(chunks) > 0
                ):

                    print("Existing vector index loaded.")

                    return chunks, embeddings

        except (
            OSError,
            ValueError,
            KeyError,
            json.JSONDecodeError
        ):

            print(
                "Existing index could not be loaded. "
                "Rebuilding..."
            )

    #Step 1- Extract PDF text.
    documents = load_documents()

    #Step 2- Split text into chunks.
    chunks = chunk_documents(documents)

    if not chunks:
        raise RuntimeError(
            "No extractable text chunks were generated."
        )

    #Step 3- Generate embeddings.
    texts = [
        chunk["text"]
        for chunk in chunks
    ]

    embeddings = generate_embeddings(
        texts,
        task_type="RETRIEVAL_DOCUMENT"
    )

    #Step 4- Save chunks and embeddings.
    with open(
        CHUNKS_PATH,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            {
                "manifest": manifest,
                "chunks": chunks
            },
            file,
            indent=2,
            ensure_ascii=False
        )

    np.savez_compressed(
        EMBEDDINGS_PATH,
        embeddings=embeddings
    )

    print("Vector index successfully built.")

    return chunks, embeddings

    
_INDEX_CACHE = None

def get_index():
    global _INDEX_CACHE
    if _INDEX_CACHE is None:
        _INDEX_CACHE = build_vector_index()
    return _INDEX_CACHE

#Retrieve relevant docs
def retrieve_relevant_context(
    query,
    top_k=DEFAULT_TOP_K
):
    """
    Retrieve the most relevant document chunks for a query.

    Uses cosine similarity between the query embedding
    and stored document embeddings.

    Returns:
        Formatted text containing document references.
    """
    if not query or not query.strip():
        print("[RAG] Empty retrieval query.")
        return ""

    if top_k <= 0:
        raise ValueError("top_k must be positive.")

    print("[RAG] Starting document retrieval...")
    print(f"[RAG] Query: {query}")

    chunks, document_embeddings = get_index()

    print(f"[RAG] Loaded {len(chunks)} chunks.")
    print(f"[RAG] Embedding dimensions: {document_embeddings.shape}")

    query_embedding = generate_embeddings(
        [query],
        task_type="RETRIEVAL_QUERY"
    )[0]

    print("[RAG] Query embedding generated successfully.")

    similarities = np.dot(
        document_embeddings,
        query_embedding
    )

    top_indices = np.argsort(similarities)[::-1][:top_k]

    retrieved_chunks = []

    for index in top_indices:

        chunk = chunks[int(index)]
        similarity = float(similarities[index])

        print(
            f"[RAG] Retrieved: {chunk['source']} "
            f"| Page {chunk['page']} "
            f"| Similarity: {similarity:.4f}"
        )

        retrieved_chunks.append(
            f"""
SOURCE: {chunk['source']}
PAGE: {chunk['page']}
CHUNK: {chunk['chunk']}
SIMILARITY: {similarity:.4f}

CONTENT:
{chunk['text']}
"""
        )

    result = "\n\n".join(retrieved_chunks)

    print(f"[RAG] Successfully retrieved {len(retrieved_chunks)} chunks.")

    return result
