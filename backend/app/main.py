import os
import shutil
from typing import Optional, List
from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from .parser import extract_document_content
from .vector_store import SimpleVectorStore
from .llm import generate_answer, cohere_rerank

# Inicialización de la aplicación FastAPI
app = FastAPI(title="AluraCorp SaaS - API del Agente de Documentación")

# Configuración de CORS para permitir peticiones desde el frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Rutas base del proyecto
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCUMENTS_DIR = os.path.join(BASE_DIR, "documents")
VECTOR_STORE_PATH = os.path.join(BASE_DIR, "vector_store.json")

os.makedirs(DOCUMENTS_DIR, exist_ok=True)

# Instancia del vector store que gestiona los fragmentos indexados
vector_store = SimpleVectorStore(storage_path=VECTOR_STORE_PATH)

# Ruta del frontend servido como archivos estáticos
frontend_dir = os.path.join(os.path.dirname(BASE_DIR), "frontend")


@app.on_event("startup")
def startup_event():
    """
    Al arrancar el servidor, si el vector store está vacío, ingesta automáticamente
    los documentos de muestra desde la carpeta data_samples.
    
    Cada archivo tiene asignada una categoría predefinida que se usa para
    filtrar las búsquedas desde la interfaz.
    """
    if not vector_store.documents:
        print("Vector store vacío. Iniciando ingesta de documentos de muestra.")
        samples_dir = os.path.join(os.path.dirname(BASE_DIR), "data_samples")
        if os.path.exists(samples_dir):
            # Mapeo de archivos de muestra a sus categorías correspondientes
            categories_map = {
                "politica_privacidad.pdf": "Legal",
                "base_conocimiento_producto.docx": "Operacional",
                "metricas_suscripciones.xlsx": "Financiero",
                "presentacion_producto.pptx": "Estratégico",
                "terminos_de_uso.md": "Legal",
                "planes_y_precios.csv": "Marketing",
                "configuracion_integracion.json": "Datos y Sistemas",
                "faq_soporte.html": "Comunicación Interna"
            }
            for filename, category in categories_map.items():
                file_path = os.path.join(samples_dir, filename)
                if os.path.exists(file_path):
                    try:
                        print(f"Ingestando: {filename} [{category}]")
                        content = extract_document_content(file_path)
                        vector_store.add_document(filename, category, content)
                        # Copia el archivo al directorio de documentos del backend
                        shutil.copy(file_path, os.path.join(DOCUMENTS_DIR, filename))
                    except Exception as e:
                        print(f"Error al ingestar {filename}: {e}")
        else:
            print("Carpeta data_samples no encontrada. Ingesta inicial omitida.")


# Modelo de un mensaje de conversación (usado para el historial)
class Message(BaseModel):
    role: str  # Valores posibles: 'user' o 'model'
    content: str


# Modelo de la solicitud de consulta al agente
class QueryRequest(BaseModel):
    question: str
    category: Optional[str] = None
    history: Optional[List[Message]] = []


@app.get("/api/health")
def health_check():
    """Endpoint de verificación de disponibilidad del servicio."""
    return {"message": "AluraCorp AI Agent API está corriendo correctamente"}


@app.post("/upload")
async def upload_file(file: UploadFile = File(...), category: str = Form(...)):
    """
    Recibe un archivo, lo guarda en disco, extrae su contenido y lo indexa
    en el vector store con la categoría indicada.
    """
    ext = os.path.splitext(file.filename)[1].lower()
    supported = [".pdf", ".docx", ".xlsx", ".pptx", ".md", ".csv", ".json", ".html", ".htm"]
    if ext not in supported:
        raise HTTPException(status_code=400, detail=f"Extensión de archivo {ext} no soportada.")

    file_path = os.path.join(DOCUMENTS_DIR, file.filename)
    try:
        # Guarda el archivo en el directorio de documentos
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        content = extract_document_content(file_path)
        vector_store.add_document(file.filename, category, content)

        return {
            "message": "Archivo procesado e indexado correctamente.",
            "filename": file.filename,
            "category": category
        }
    except Exception as e:
        # Si la indexación falla, elimina el archivo guardado para evitar inconsistencias
        if os.path.exists(file_path):
            os.remove(file_path)
        raise HTTPException(status_code=500, detail=f"Error al procesar el documento: {str(e)}")


@app.post("/query")
def query_agent(request: QueryRequest):
    """
    Procesa una pregunta mediante el pipeline RAG completo:
    1. Recupera los fragmentos más similares del vector store (top 10).
    2. Reclasifica los fragmentos con Cohere Rerank (selecciona los 4 mejores).
    3. Genera la respuesta final con Gemini usando el contexto y el historial.
    """
    if not request.question.strip():
        raise HTTPException(status_code=400, detail="La pregunta no puede estar vacía.")

    try:
        # Paso 1: recuperación semántica de candidatos
        context_chunks = vector_store.query(
            question=request.question,
            top_k=10,
            category_filter=request.category
        )

        # Paso 2: reclasificación para seleccionar los fragmentos más relevantes
        context_chunks = cohere_rerank(request.question, context_chunks, top_n=4)

        # Paso 3: generación de la respuesta con el contexto depurado
        answer = generate_answer(request.question, context_chunks, request.history)

        return {
            "answer": answer,
            "sources": [
                {
                    "filename": chunk["filename"],
                    "category": chunk["category"],
                    "score": round(chunk["score"], 4)
                }
                for chunk in context_chunks
            ]
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error en la consulta: {str(e)}")


@app.get("/documents")
def list_documents():
    """Retorna la lista de documentos únicos indexados en el vector store."""
    seen = set()
    docs = []
    for chunk in vector_store.documents:
        doc_key = (chunk["filename"], chunk["category"])
        if doc_key not in seen:
            seen.add(doc_key)
            docs.append({
                "filename": chunk["filename"],
                "category": chunk["category"]
            })
    return docs


@app.delete("/documents")
def clear_documents():
    """Elimina todos los documentos del vector store y los archivos del directorio."""
    vector_store.documents = []
    vector_store.save()

    for filename in os.listdir(DOCUMENTS_DIR):
        file_path = os.path.join(DOCUMENTS_DIR, filename)
        try:
            if os.path.isfile(file_path):
                os.remove(file_path)
        except Exception as e:
            print(f"Error al eliminar el archivo {filename}: {e}")

    return {"message": "Base de conocimiento limpiada completamente."}


# El montaje de archivos estáticos debe realizarse al final del archivo,
# después de declarar todos los endpoints, para evitar conflictos de rutas.
if os.path.exists(frontend_dir):
    app.mount("/", StaticFiles(directory=frontend_dir, html=True), name="frontend")
