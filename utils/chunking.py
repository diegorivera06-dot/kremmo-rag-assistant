from langchain_text_splitters import RecursiveCharacterTextSplitter


def crear_chunks(documents, chunk_size=1000, chunk_overlap=150, verbose=True, ejemplo=None):
    """Divide una lista de Document en fragmentos (chunks) preservando metadatos.

    Justificación de parámetros:
    - chunk_size=1000: conserva completos procedimientos paso a paso del manual
      de Loyverse y secciones estratégicas de Kremmo sin fragmentar ideas clave.
    - chunk_overlap=150 (15%): mantiene continuidad semántica entre cortes de
      párrafo o listas enumeradas.
    """
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        separators=["\n\n", "\n", ". ", " ", ""],
    )

    chunks = text_splitter.split_documents(documents)

    if verbose:
        print(f"Páginas originales:   {len(documents)}")
        print(f"Fragmentos generados: {len(chunks)}")
        if documents:
            print(f"Factor de expansión:  {len(chunks) / len(documents):.1f}x")

        if ejemplo is not None and 0 <= ejemplo < len(chunks):
            chunk = chunks[ejemplo]
            print(f"\nEjemplo — Fragmento #{ejemplo}:")
            print(f"  Fuente:   {chunk.metadata.get('source', '?')}")
            print(f"  Página:   {chunk.metadata.get('page', '?')}")
            print(f"  Longitud: {len(chunk.page_content)} caracteres")
            print(f"  Texto:    {chunk.page_content[:250]}...")

    return chunks