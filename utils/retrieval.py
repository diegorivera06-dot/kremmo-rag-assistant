import os
from langchain_chroma import Chroma
from utils.store_vector import COLLECTION_NAME, PERSIST_DIR


def cargar_vector_store(
    embeddings_model,
    persist_dir=PERSIST_DIR,
    collection_name=COLLECTION_NAME,
):
    """Abre la base vectorial ChromaDB ya persistida sin re-indexar."""
    if not os.path.isdir(persist_dir):
        raise FileNotFoundError(
            f'No existe la base vectorial en "{persist_dir}". Ejecuta primero: python ingest.py'
        )

    return Chroma(
        persist_directory=persist_dir,
        embedding_function=embeddings_model,
        collection_name=collection_name,
    )


def recuperar_chunks(vector_store, pregunta, k=5, verbose=True):
    """Recupera los k fragmentos más similares con su distancia coseno."""
    resultados = vector_store.similarity_search_with_score(pregunta, k=k)

    if verbose:
        print(f"\nPregunta de prueba: {pregunta}")
        print(f"Chunks recuperados: {len(resultados)}")
        for i, (doc, distancia) in enumerate(resultados, 1):
            print(f"  [{i}] Distancia: {distancia:.4f} | {doc.metadata.get('source')} (pág. {doc.metadata.get('page')})")
            print(f"      {doc.page_content[:180].replace(chr(10), ' ')}...")

    return resultados