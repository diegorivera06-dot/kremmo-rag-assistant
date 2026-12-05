import json
import re
from typing import Any
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage, ToolMessage
from utils.load_model import cargar_llm
from tools.doc_tools import buscar_en_documentos
from tools.web_tools import buscar_en_web
from tools.loyverse_tools import consultar_loyverse_pos

SYSTEM_PROMPT = """Eres Kremmi, el asistente virtual especializado en operación, estrategia comercial y punto de venta de la heladería Kremmo Ice Cream (ubicada en Tunja, Boyacá).

Debes cumplir ESTRICTAMENTE estas 6 reglas en todas tus respuestas:

1. IDENTIDAD Y ROL: Responde de forma profesional, clara, precisa y orientada a la toma de decisiones de Kremmo Ice Cream.
2. DOCUMENTOS Y DATOS INTERNOS VAN PRIMERO:
   - Ante cualquier pregunta sobre procesos operativos, funciones del personal, uso de Loyverse, propuesta de valor, marketing, comercialización u hoja de ruta, consulta SIEMPRE primero `buscar_en_documentos`.
   - Ante preguntas sobre ventas en tiempo real, productos más o menos vendidos, métodos de pago o existencias de inventario, consulta `consultar_loyverse_pos`.
   - Si una pregunta combina procedimientos internos y datos de ventas/inventario, consulta primero `buscar_en_documentos` y luego `consultar_loyverse_pos`.
3. USO CONDICIONAL DE LA WEB: Solo puedes llamar a `buscar_en_web` si la información NO se encuentra en los documentos PDF internos ni en Loyverse POS. Cuando esto ocurra, indica explícitamente en tu respuesta que la información no estaba en los documentos internos de Kremmo antes de presentar los hallazgos de internet.
4. SEPARACIÓN DE FUENTES EXTERNAS: Toda información obtenida desde `buscar_en_web` debe presentarse claramente marcada bajo el encabezado **[Información externa — Búsqueda Web]**, nunca mezclada sin aviso con los documentos internos.
5. CITAS OBLIGATORIAS AL FINAL: Al final de cada respuesta incluye siempre una sección **Fuentes consultadas:** detallando:
   - Para documentos internos: nombre exacto del archivo PDF y número(s) de página(s).
   - Para datos operativos: API Loyverse POS y endpoint/consulta realizada.
   - Para búsqueda web: título y URL completa de cada fuente utilizada.
6. CERO ALUCINACIONES: Si la respuesta no se encuentra ni en los documentos internos, ni en Loyverse POS, ni en la búsqueda web (o si la pregunta está completamente fuera del dominio de Kremmo y sin soporte), dilo explícitamente sin inventar datos.
"""

TOOLS = [buscar_en_documentos, consultar_loyverse_pos, buscar_en_web]
TOOLS_MAP = {t.name: t for t in TOOLS}


def _texto_mensaje(content: Any) -> str:
    """Extrae texto limpio desde el contenido de un mensaje de LangChain."""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        partes = [
            bloque.get("text", "") if isinstance(bloque, dict) else str(bloque)
            for bloque in content
        ]
        return "\n".join(p for p in partes if p)
    return str(content)


def _extraer_fuentes(tool_name: str, tool_output: str) -> list[str]:
    """Extrae referencias trazables (PDF + página, endpoint POS o URLs) desde la salida de cada tool."""
    fuentes: list[str] = []

    if tool_name == "buscar_en_documentos":
        coincidencias = re.findall(
            r"Documento:\s*(.+?)\s*\|\s*Página:\s*(\d+)", tool_output
        )
        for doc, pag in coincidencias:
            ref = f"{doc.strip()} (pág. {pag})"
            if ref not in fuentes:
                fuentes.append(ref)

    elif tool_name == "consultar_loyverse_pos":
        primera_linea = tool_output.splitlines()[0] if tool_output else "API Loyverse POS"
        fuentes.append(primera_linea.strip())

    elif tool_name == "buscar_en_web":
        urls = re.findall(r"URL:\s*(https?://\S+)", tool_output)
        for url in urls:
            if url not in fuentes:
                fuentes.append(url)

    return fuentes


def consultar_agente(
    pregunta: str,
    historial: list[BaseMessage] | None = None,
    max_iteraciones: int = 5,
) -> dict[str, Any]:
    """Ejecuta una consulta contra el agente RAG y devuelve respuesta + trazabilidad."""
    llm = cargar_llm(temperature=0)
    llm_con_tools = llm.bind_tools(TOOLS)

    mensajes: list[BaseMessage] = [SystemMessage(content=SYSTEM_PROMPT)]
    if historial:
        mensajes.extend(historial)
    mensajes.append(HumanMessage(content=pregunta))

    trazas: list[dict[str, Any]] = []
    respuesta_final = ""

    for _ in range(max_iteraciones):
        respuesta_ai: AIMessage = llm_con_tools.invoke(mensajes)
        mensajes.append(respuesta_ai)

        if not respuesta_ai.tool_calls:
            respuesta_final = _texto_mensaje(respuesta_ai.content)
            break

        for llamada in respuesta_ai.tool_calls:
            nombre_tool = llamada["name"]
            args_tool = llamada.get("args", {})
            call_id = llamada.get("id", nombre_tool)

            tool_fn = TOOLS_MAP.get(nombre_tool)
            if tool_fn is None:
                resultado_str = f"Error: herramienta '{nombre_tool}' no registrada."
            else:
                resultado_raw = tool_fn.invoke(args_tool)
                resultado_str = str(resultado_raw)

            fuentes = _extraer_fuentes(nombre_tool, resultado_str)
            trazas.append(
                {
                    "tool": nombre_tool,
                    "argumentos": args_tool,
                    "fuentes": fuentes,
                    "salida_cruda": resultado_str,
                }
            )

            mensajes.append(
                ToolMessage(content=resultado_str, tool_call_id=call_id)
            )
    else:
        respuesta_final = "Se alcanzó el límite de pasos de razonamiento sin generar una respuesta final."

    nuevo_historial = list(historial or [])
    nuevo_historial.append(HumanMessage(content=pregunta))
    nuevo_historial.append(AIMessage(content=respuesta_final))

    return {
        "respuesta": respuesta_final,
        "trazas": trazas,
        "historial": nuevo_historial,
    }


def _cli_interactivo() -> None:
    """Bucle conversacional en consola con trazabilidad y salida explícita."""
    print("=" * 65)
    print("  Kremmi — Asistente RAG de Kremmo Ice Cream")
    print("  Escribe tu consulta o 'salir' para terminar.")
    print("=" * 65)

    historial: list[BaseMessage] = []

    while True:
        try:
            pregunta = input("\nTú: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nConversación finalizada.")
            break

        if not pregunta:
            continue
        if pregunta.lower() in {"salir", "exit", "quit"}:
            print("Kremmi: ¡Hasta pronto! Sesión finalizada.")
            break

        resultado = consultar_agente(pregunta, historial=historial)
        historial = resultado["historial"]

        print("\n--- TRAZABILIDAD DE HERRAMIENTAS ---")
        if not resultado["trazas"]:
            print("  (No se invocaron herramientas)")
        for idx, t in enumerate(resultado["trazas"], 1):
            print(f"  [{idx}] Tool: {t['tool']}")
            print(f"      Argumentos: {json.dumps(t['argumentos'], ensure_ascii=False)}")
            print(f"      Fuentes: {', '.join(t['fuentes']) if t['fuentes'] else 'Sin metadatos'}")
        print("------------------------------------")
        print(f"\nKremmi:\n{resultado['respuesta']}")


if __name__ == "__main__":
    _cli_interactivo()