import chromadb
from sentence_transformers import SentenceTransformer
import datetime

# --- CONFIGURATION ---
# Use a file-based persistent client
DB_PATH = "rag_db"
COLLECTION_NAME = "boe_content"

# Load a pre-trained model for creating embeddings.
# 'all-MiniLM-L6-v2' is a good starting point: fast and high quality.
# This model will be downloaded automatically by the library the first time it's used.
print("Cargando modelo de embeddings. Esto puede tardar un momento la primera vez...")
embedding_model = SentenceTransformer('all-MiniLM-L6-v2')
print("Modelo de embeddings cargado.")

# --- DATABASE CLIENT ---
# Initialize the ChromaDB client, pointing to the persistent storage directory
client = chromadb.PersistentClient(path=DB_PATH)

# --- COLLECTION ---
# Get or create the collection where the data will be stored.
# A collection is similar to a table in a traditional database.
collection = client.get_or_create_collection(name=COLLECTION_NAME)


def add_or_update_document(text: str, doc_id: str, doc_type: str):
    """
    Adds or updates a document in the vector database.

    Args:
        text (str): The text content to be stored (summary or translation).
        doc_id (str): The unique identifier for the document (e.g., the BOE ID).
        doc_type (str): The type of document ('summary' or 'translation').
    """
    if not text or not doc_id:
        print(f"RAG DB: Se omitió el guardado por falta de texto o ID.")
        return

    # ChromaDB requires a unique ID for each document. We'll create one by combining
    # the BOE ID and the type of content.
    unique_id = f"{doc_id}_{doc_type}"

    # 1. Generate the embedding for the text
    print(f"RAG DB: Generando embedding para el documento {unique_id}...")
    embedding = embedding_model.encode(text, convert_to_tensor=False).tolist()
    print(f"RAG DB: Embedding generado.")

    # 2. Prepare the metadata
    # Metadata allows for filtering queries in the future.
    metadata = {
        "boe_id": doc_id,
        "type": doc_type,
        "stored_date": datetime.datetime.now().isoformat()
    }

    # 3. Add (or update) the document to the collection.
    # `upsert` will add the document if the ID is new, or update it if it already exists.
    print(f"RAG DB: Guardando documento {unique_id} en la base de datos vectorial...")
    collection.upsert(
        ids=[unique_id],
        embeddings=[embedding],
        documents=[text],
        metadatas=[metadata]
    )
    print(f"RAG DB: Documento {unique_id} guardado con éxito.")

def search_similar_documents(query_text: str, n_results: int = 3):
    """
    Searches for documents in the vector database that are semantically
    similar to the query text.

    Args:
        query_text (str): The text to search for.
        n_results (int): The number of similar documents to return.

    Returns:
        A list of similar documents.
    """
    # Generate the embedding for the query
    query_embedding = embedding_model.encode(query_text, convert_to_tensor=False).tolist()

    # Perform the search
    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=n_results
    )
    return results
