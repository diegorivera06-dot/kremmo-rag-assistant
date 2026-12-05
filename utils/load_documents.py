import os
from langchain_community.document_loaders import PyPDFLoader


def cargar_pdfs(pdf_dir="docs", verbose=True):
    """Carga todas las páginas no vacías de los PDFs de un directorio.

    Conserva en cada Document los metadatos limpios:
    - source: nombre exacto del archivo PDF.
    - page: número de página iniciando en 1 (coincide con el lector PDF).
    """
    if not os.path.isdir(pdf_dir):
        raise FileNotFoundError(f'No existe el directorio "{pdf_dir}"')

    pdf_files = sorted(f for f in os.listdir(pdf_dir) if f.lower().endswith(".pdf"))
    if not pdf_files:
        raise FileNotFoundError(f'No se encontraron archivos PDF en "{pdf_dir}"')

    if verbose:
        print(f'PDFs encontrados en "{pdf_dir}/" ({len(pdf_files)} archivos):')
        for i, f in enumerate(pdf_files, 1):
            size_kb = os.path.getsize(os.path.join(pdf_dir, f)) // 1024
            print(f"  [{i}] {f} ({size_kb} KB)")

    documents = []

    for pdf_file in pdf_files:
        path = os.path.join(pdf_dir, pdf_file)
        loader = PyPDFLoader(path)
        pages = loader.load()

        paginas_validas = 0
        for doc in pages:
            if doc.page_content and doc.page_content.strip():
                doc.metadata["source"] = pdf_file
                doc.metadata["page"] = int(doc.metadata.get("page", 0)) + 1
                documents.append(doc)
                paginas_validas += 1

        if verbose:
            print(f"  -> {pdf_file}: {paginas_validas}/{len(pages)} páginas con texto")

    if verbose:
        print(f"\nTotal de páginas cargadas con contenido: {len(documents)}")

    return documents