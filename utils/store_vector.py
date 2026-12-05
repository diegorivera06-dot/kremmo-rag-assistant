import os
import shutil
from dotenv import load_dotenv
from langchain_chroma import Chroma

load_dotenv()

PERSIST_DIR = os.getenv("PERSIST_DIR", "./db")
COLLECTION_NAME = "kremmo_docs"


def crear_vector_store(
    chunks,
    embeddings_model,
    persist_dir=PERSIST_DIR,
    collection_name=COLLECTION_NAME,
    reset=True,
    batch_size=200,
    verbose=True,
):
    """Genera embeddings por lotes y los guarda de forma persistente en ChromaDB."""
    if reset and os.path.exists(persist_dir):
        shutil.rmtree(persist_dir)
        if verbose:
            print(f"Base de datos anterior eliminada: {persist_dir}")

    if verbose:
        print(f"\nIndexando {len(chunks)} fragmentos en ChromaDB (lotes de {batch_size})...")

    vector_store = Chroma(
        collection_name=collection_name,
        embedding_function=embeddings_model,
        persist_directory=persist_dir,
        collection_metadata={"hnsw:space": "cosine"},
    )

    for i in range(0, len(chunks), batch_size):
        lote = chunks[i : i + batch_size]
        vector_store.add_documents(lote)
        if verbose:
            procesados = min(i + batch_size, len(chunks))
            print(f"  Progreso: {procesados}/{len(chunks)} fragmentos indexados")

    if verbose:
        total = vector_store._collection.count()
        dimension = len(embeddings_model.embed_query("prueba"))
        modelo = getattr(embeddings_model, "model_name", type(embeddings_model).__name__)
        print("\n[OK] Base vectorial creada exitosamente!")
        print(f"  Ubicación:             {persist_dir}/")
        print(f"  Colección:             {collection_name}")
        print(f"  Fragmentos indexados:  {total}")
        print(f"  Modelo embeddings:     {modelo}")
        print(f"  Dimensión de vectores: {dimension}")

    return vector_store