import json
import streamlit as st
from agent import consultar_agente

st.set_page_config(
    page_title="Kremmi | Asistente RAG & POS — Kremmo Ice Cream",
    page_icon="🍦",
    layout="wide",
)

PREGUNTAS_EJEMPLO = [
    "¿Cuáles fueron los 5 productos más vendidos en el mes?",
    "¿Cuánto vendimos ayer y cuál fue el método de pago más usado?",
    "¿Qué productos tienen menor existencia en inventario?",
    "¿Cuáles son las funciones del auxiliar de heladería y cómo debe tramitar un reembolso en Loyverse?",
    "¿Cómo se alinea nuestra propuesta de valor con las metas de la hoja de ruta empresarial?",
    "¿Cuál es el precio promedio del helado artesanal en Colombia actualmente?",
]


def inicializar_estado() -> None:
    if "historial_langchain" not in st.session_state:
        st.session_state.historial_langchain = []
    if "mensajes_ui" not in st.session_state:
        st.session_state.mensajes_ui = [
            {
                "rol": "assistant",
                "contenido": (
                    "¡Hola! Soy **Kremmi**, el asistente inteligente de **Kremmo Ice Cream**. "
                    "Puedo ayudarte consultando nuestros documentos internos (Hoja de Ruta, Laboratorios, "
                    "Manual de Funciones y Manual de Loyverse), revisando ventas e inventario en tiempo real "
                    "en **Loyverse POS** o buscando referencias externas en la web.\n\n"
                    "Escribe tu pregunta abajo o escribe **`salir`** cuando desees finalizar la sesión."
                ),
                "trazas": [],
            }
        ]
    if "sesion_activa" not in st.session_state:
        st.session_state.sesion_activa = True
    if "pregunta_pendiente" not in st.session_state:
        st.session_state.pregunta_pendiente = None


def reiniciar_sesion() -> None:
    st.session_state.historial_langchain = []
    st.session_state.mensajes_ui = []
    st.session_state.sesion_activa = True
    st.session_state.pregunta_pendiente = None
    inicializar_estado()


def renderizar_trazas(trazas: list[dict], expandido: bool = True) -> None:
    """Muestra la trazabilidad exigida: tool invocada, argumentos y fuentes."""
    with st.expander("🔍 Trazabilidad de herramientas y fuentes", expanded=expandido):
        if not trazas:
            st.caption("No se requirió invocar herramientas externas para esta respuesta.")
            return

        for idx, traza in enumerate(trazas, 1):
            st.markdown(f"**{idx}. Herramienta:** `{traza['tool']}`")
            st.markdown(
                f"**Argumentos:** `{json.dumps(traza['argumentos'], ensure_ascii=False)}`"
            )
            fuentes = traza.get("fuentes", [])
            if fuentes:
                st.markdown("**Fuentes devueltas:**")
                for f in fuentes:
                    st.markdown(f"- `{f}`")
            else:
                st.markdown("**Fuentes devueltas:** Sin metadatos estructurados")

            if idx < len(trazas):
                st.divider()


def procesar_pregunta(texto_usuario: str) -> None:
    texto_limpio = texto_usuario.strip()
    if not texto_limpio:
        return

    st.session_state.mensajes_ui.append(
        {"rol": "user", "contenido": texto_limpio, "trazas": []}
    )

    if texto_limpio.lower() in {"salir", "exit", "quit"}:
        st.session_state.sesion_activa = False
        st.session_state.mensajes_ui.append(
            {
                "rol": "assistant",
                "contenido": "Sesión finalizada. Gracias por usar **Kremmi**. Pulsa **Iniciar nueva conversación** en el panel izquierdo si deseas volver a consultar.",
                "trazas": [],
            }
        )
        return

    with st.spinner("Consultando fuentes de Kremmo Ice Cream..."):
        try:
            resultado = consultar_agente(
                texto_limpio, historial=st.session_state.historial_langchain
            )
            st.session_state.historial_langchain = resultado["historial"]
            st.session_state.mensajes_ui.append(
                {
                    "rol": "assistant",
                    "contenido": resultado["respuesta"],
                    "trazas": resultado["trazas"],
                }
            )
        except Exception as e:
            st.session_state.mensajes_ui.append(
                {
                    "rol": "assistant",
                    "contenido": f"Ocurrió un error al procesar la consulta: `{str(e)}`",
                    "trazas": [],
                }
            )


inicializar_estado()

# --- BARRA LATERAL ---
with st.sidebar:
    st.title("🍦 Kremmo Ice Cream")
    st.caption("Asistente RAG Multi-Documento + POS + Web")
    st.divider()

    st.subheader("Herramientas activas")
    st.markdown(
        "- 📄 `buscar_en_documentos` *(ChromaDB: 5 PDFs / 904 chunks)*\n"
        "- 🧾 `consultar_loyverse_pos` *(API Loyverse POS v1.0)*\n"
        "- 🌐 `buscar_en_web` *(Tavily Search)*"
    )
    st.divider()

    st.subheader("Consultas rápidas de prueba")
    for i, ejemplo in enumerate(PREGUNTAS_EJEMPLO):
        if st.button(ejemplo, key=f"ej_{i}", use_container_width=True, disabled=not st.session_state.sesion_activa):
            st.session_state.pregunta_pendiente = ejemplo

    st.divider()
    col1, col2 = st.columns(2)
    with col1:
        if st.button("🛑 Salir", use_container_width=True, disabled=not st.session_state.sesion_activa):
            st.session_state.pregunta_pendiente = "salir"
    with col2:
        if st.button("🔄 Reiniciar", use_container_width=True):
            reiniciar_sesion()
            st.rerun()

# --- ÁREA PRINCIPAL DE CHAT ---
st.header("💬 Kremmi — Asistente Operativo y Comercial")

if st.session_state.pregunta_pendiente:
    pendiente = st.session_state.pregunta_pendiente
    st.session_state.pregunta_pendiente = None
    procesar_pregunta(pendiente)
    st.rerun()

total_mensajes = len(st.session_state.mensajes_ui)
for idx, msg in enumerate(st.session_state.mensajes_ui):
    with st.chat_message(msg["rol"]):
        st.markdown(msg["contenido"])
        if msg["rol"] == "assistant" and idx > 0:
            es_ultimo = idx == total_mensajes - 1
            renderizar_trazas(msg.get("trazas", []), expandido=es_ultimo)

if st.session_state.sesion_activa:
    entrada = st.chat_input("Escribe tu pregunta sobre Kremmo, Loyverse POS o escribe 'salir'...")
    if entrada:
        procesar_pregunta(entrada)
        st.rerun()
else:
    st.info("La conversación ha terminado. Usa el botón **🔄 Reiniciar** en la barra lateral para iniciar una nueva sesión.")