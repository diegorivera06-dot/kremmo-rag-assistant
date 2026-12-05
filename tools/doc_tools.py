from langchain_core.tools import tool
from utils.embeddings import cargar_modelo_embeddings
from utils.retrieval import cargar_vector_store

_VECTOR_STORE = None


def _obtener_vector_store():
    """Inicializa y reutiliza la conexión a ChromaDB en memoria."""
    global _VECTOR_STORE
    if _VECTOR_STORE is None:
        embeddings = cargar_modelo_embeddings()
        _VECTOR_STORE = cargar_vector_store(embeddings)
    return _VECTOR_STORE


@tool
def buscar_en_documentos(consulta: str) -> str:
    """Busca información en los documentos PDF internos de Kremmo Ice Cream
    (Hoja de Ruta Empresarial, Laboratorios 1 y 2, Manual de Funciones y
    Manual de Loyverse POS). Devuelve los fragmentos más relevantes con
    el nombre exacto del archivo y el número de página.
    """
    vector_store = _obtener_vector_store()
    resultados = vector_store.similarity_search_with_score(consulta, k=5)

    if not resultados:
        return "No se encontraron fragmentos relevantes en los documentos internos."

    bloques = []
    for i, (doc, distancia) in enumerate(resultados, 1):
        fuente = doc.metadata.get("source", "Desconocido")
        pagina = doc.metadata.get("page", "?")
        contenido = doc.page_content.strip()
        bloques.append(
            f"[Fragmento {i} | Documento: {fuente} | Página: {pagina} | Distancia: {distancia:.4f}]\n"
            f"{contenido}"
        )

    return "\n\n---\n\n".join(bloques)