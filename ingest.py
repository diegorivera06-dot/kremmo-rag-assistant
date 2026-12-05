from utils.load_documents import cargar_pdfs
from utils.chunking import crear_chunks
from utils.embeddings import cargar_modelo_embeddings
from utils.store_vector import crear_vector_store
from utils.retrieval import recuperar_chunks


def main():
    print("=== 1. CARGA DE DOCUMENTOS ===")
    documents = cargar_pdfs(pdf_dir="docs", verbose=True)

    print("\n=== 2. CHUNKING ===")
    chunks = crear_chunks(documents, chunk_size=1000, chunk_overlap=150, verbose=True, ejemplo=0)

    print("\n=== 3. EMBEDDINGS Y BASE VECTORIAL ===")
    embeddings_model = cargar_modelo_embeddings()
    vector_store = crear_vector_store(chunks, embeddings_model, reset=True, verbose=True)

    print("\n=== 4. VERIFICACIÓN RÁPIDA DE RECUPERACIÓN ===")
    recuperar_chunks(vector_store, "¿Cuáles son las funciones principales del auxiliar en Kremmo?", k=3)
    recuperar_chunks(vector_store, "¿Cómo realizar un reembolso o cerrar turno en Loyverse POS?", k=3)


if __name__ == "__main__":
    main()