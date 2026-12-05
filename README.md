# 🍦 Kremmi — Asistente RAG Multi-Documento, Loyverse POS y Búsqueda Web

Asistente conversacional especializado en la operación, estrategia comercial y punto de venta de **Kremmo Ice Cream** (Tunja, Boyacá), desarrollado como proyecto final de la asignatura **Aprendizaje Automático I** (Especialización en Programación para Ciencia de Datos — UPTC).

## 👥 Integrantes
* **Diego Andres Rivera Silva**


---

## 📚 Colección Documental (719 páginas indexadas)
El sistema integra 5 documentos PDF complementarios ubicados en `docs/` (total: **719 páginas** y **904 fragmentos** en ChromaDB):

| Archivo PDF | Páginas | Descripción y rol en el dominio |
| :--- | :---: | :--- |
| `Hoja de Ruta Empresarial Kremmo Ice Cream.pdf` | 7 | Perfil empresarial, diagnóstico y metas estratégicas de expansión en Tunja. |
| `laboratorio 1.pdf` | 8 | Definición de oferta de valor, portafolio de productos y encaje producto-mercado. |
| `Laboratorio 2.pdf` | 10 | Estrategia de comercialización, posicionamiento y plan de marketing. |
| `MANUAL DE FUNCIONES Y PROCEDIMIENTOS.pdf` | 3 | Roles, responsabilidades y protocolos operativos del Auxiliar de Heladería. |
| `loyverse-pos-manual-es-2026-11.pdf` | 691 | Manual técnico oficial de operación, caja, inventario y reportes de Loyverse POS. |

---

##  Arquitectura del Sistema

    A[Usuario en Streamlit / Consola] --> B[Agente LLM: Groq openai/gpt-oss-120b]

    B -->|1. Consulta interna prioritaria| C[Tool: buscar_en_documentos]

    B -->|2. Datos operativos en vivo| D[Tool propia: consultar_loyverse_pos]

    B -->|3. Solo si no existe en fuentes internas| E[Tool: buscar_en_web]


    C --> F[(ChromaDB Persistente\n904 chunks / e5-small)]

    D --> G[(API REST Loyverse POS v1.0\n/receipts, /items, /inventory)]

    E --> H[(API Tavily Search)]

    B --> I[Respuesta con Citas + Panel de Trazabilidad]


## Resumen de  comandos para su ejecucion .

# 1. Descargar el repositorio
git clone https://github.com/diegorivera06-dot/kremmo-rag-assistant.git

# 2. Ingresar al proyecto
cd kremmo-rag-assistant

# 3. Crear entorno virtual
python -m venv venv

# 4. Activar entorno virtual
.\venv\Scripts\Activate.ps1

# 5. Instalar dependencias
pip install -r requirements.txt

# 6. Procesar documentos e indexar
python ingest.py

# 7. Ejecutar aplicación
streamlit run app.py
