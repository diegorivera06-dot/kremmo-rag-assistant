import os
from dotenv import load_dotenv
from langchain_core.tools import tool
from langchain_tavily import TavilySearch

load_dotenv()


@tool
def buscar_en_web(consulta: str) -> str:
    """Busca información externa y actualizada en internet mediante Tavily.
    Úsala únicamente cuando la respuesta no se encuentre en los documentos PDF
    internos ni en los datos de Loyverse POS. Devuelve título, URL y contenido.
    """
    if not os.getenv("TAVILY_API_KEY"):
        return "Error de configuración: falta TAVILY_API_KEY en el archivo .env."

    tavily = TavilySearch(max_results=4, topic="general")
    respuesta = tavily.invoke({"query": consulta})

    resultados = respuesta.get("results", []) if isinstance(respuesta, dict) else respuesta
    if not resultados:
        return "No se encontraron resultados relevantes en la búsqueda web."

    salida = []
    for i, item in enumerate(resultados, 1):
        titulo = item.get("title", "Sin título")
        url = item.get("url", "Sin URL")
        contenido = item.get("content", "").strip()
        salida.append(
            f"[Resultado Web {i}]\n"
            f"Título: {titulo}\n"
            f"URL: {url}\n"
            f"Contenido: {contenido}"
        )

    return "\n\n---\n\n".join(salida)