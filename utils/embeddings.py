import os
from dotenv import load_dotenv
from langchain_huggingface import HuggingFaceEmbeddings
from transformers.utils import logging as hf_logging

hf_logging.disable_progress_bar()
hf_logging.set_verbosity_error()

load_dotenv()

MODELO_EMBEDDINGS = os.getenv("EMBEDDINGS_MODEL", "intfloat/multilingual-e5-small")


def cargar_modelo_embeddings(model_name=None, device="cpu"):
    """Carga el modelo de embeddings multilingüe de Hugging Face."""
    return HuggingFaceEmbeddings(
        model_name=model_name or MODELO_EMBEDDINGS,
        model_kwargs={"device": device},
        encode_kwargs={"normalize_embeddings": True},
    )