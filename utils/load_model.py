import os
from dotenv import load_dotenv
from langchain_groq import ChatGroq

load_dotenv()

MODELO_LLM = os.getenv("LLM_MODEL", "openai/gpt-oss-120b")


def cargar_llm(model_name=None, temperature=0, **kwargs):
    """Carga el modelo LLM de Groq configurado en .env."""
    if not os.getenv("GROQ_API_KEY"):
        raise ValueError("Falta la variable GROQ_API_KEY en el archivo .env")

    return ChatGroq(
        model=model_name or MODELO_LLM,
        temperature=temperature,
        **kwargs,
    )