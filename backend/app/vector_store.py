import os
import json
import math
from typing import List, Dict, Any
import google.generativeai as genai
from dotenv import load_dotenv

# Carga las variables de entorno definidas en el archivo .env
load_dotenv()

# Configura el cliente de Google GenAI con la clave de API
api_key = os.getenv("GEMINI_API_KEY")
if api_key:
    genai.configure(api_key=api_key)


def clean_text(text: str) -> str:
    """Elimina espacios y saltos de línea redundantes del texto extraído."""
    lines = [line.strip() for line in text.splitlines()]
    cleaned_lines = [line for line in lines if line]
    return "\n".join(cleaned_lines)


def split_text_into_chunks(text: str, chunk_size: int = 600, overlap: int = 120) -> List[str]:
    """
    Divide el texto de un documento en fragmentos (chunks) con solapamiento.
    
    El solapamiento entre fragmentos preserva contexto en los límites de cada corte.
    Los párrafos que superen chunk_size se dividen a nivel de palabras.
    """
    cleaned = clean_text(text)
    paragraphs = cleaned.split("\n")

    chunks = []
    current_chunk = []
    current_length = 0

    for para in paragraphs:
        para_len = len(para)

        # Párrafo más largo que el límite: se divide a nivel de palabras
        if para_len > chunk_size:
            if current_chunk:
                chunks.append("\n".join(current_chunk))
                current_chunk = []
                current_length = 0

            words = para.split(" ")
            temp_part = []
            temp_len = 0
            for word in words:
                if temp_len + len(word) + 1 > chunk_size:
                    chunks.append(" ".join(temp_part))
                    # Conserva las últimas palabras como solapamiento
                    overlap_words = temp_part[-max(1, int(overlap / 10)):]
                    temp_part = list(overlap_words) + [word]
                    temp_len = sum(len(w) + 1 for w in temp_part)
                else:
                    temp_part.append(word)
                    temp_len += len(word) + 1
            if temp_part:
                chunks.append(" ".join(temp_part))
            continue

        # El párrafo supera la capacidad del chunk actual: cierra el chunk y abre uno nuevo
        if current_length + para_len + 1 > chunk_size:
            chunks.append("\n".join(current_chunk))
            # Inicia el siguiente chunk reutilizando el último párrafo como solapamiento
            if current_chunk:
                current_chunk = [current_chunk[-1], para]
            else:
                current_chunk = [para]
            current_length = sum(len(p) + 1 for p in current_chunk)
        else:
            current_chunk.append(para)
            current_length += para_len + 1

    if current_chunk:
        chunks.append("\n".join(current_chunk))

    return chunks


def cosine_similarity(v1: List[float], v2: List[float]) -> float:
    """Calcula la similitud de coseno entre dos vectores de embeddings."""
    dot_product = sum(x * y for x, y in zip(v1, v2))
    norm_v1 = math.sqrt(sum(x * x for x in v1))
    norm_v2 = math.sqrt(sum(y * y for y in v2))
    if norm_v1 == 0 or norm_v2 == 0:
        return 0.0
    return dot_product / (norm_v1 * norm_v2)


class SimpleVectorStore:
    """
    Base de datos vectorial en memoria, persistida en disco como archivo JSON.
    
    Cada entrada almacena el texto del fragmento, sus metadatos (nombre de archivo,
    categoría) y el vector de embedding generado por la API de Gemini.
    """

    def __init__(self, storage_path: str = "vector_store.json"):
        self.storage_path = storage_path
        self.documents: List[Dict[str, Any]] = []
        self.load()

    def load(self):
        """Carga los fragmentos indexados desde el archivo JSON en disco."""
        if os.path.exists(self.storage_path):
            try:
                with open(self.storage_path, "r", encoding="utf-8") as f:
                    self.documents = json.load(f)
                print(f"Cargados {len(self.documents)} fragmentos desde {self.storage_path}")
            except Exception as e:
                print(f"Error al cargar el vector store: {e}. Se inicia desde cero.")
                self.documents = []
        else:
            self.documents = []

    def save(self):
        """Persiste el estado actual del vector store en el archivo JSON."""
        try:
            with open(self.storage_path, "w", encoding="utf-8") as f:
                json.dump(self.documents, f, indent=4, ensure_ascii=False)
            print(f"Guardados {len(self.documents)} fragmentos en {self.storage_path}")
        except Exception as e:
            print(f"Error al guardar el vector store: {e}")

    def get_embedding(self, text: str) -> List[float]:
        """Genera el vector de embedding para un texto usando el modelo de Gemini."""
        if not api_key:
            raise ValueError("GEMINI_API_KEY no configurado en las variables de entorno.")

        response = genai.embed_content(
            model="models/gemini-embedding-001",
            content=text,
            task_type="retrieval_document"
        )
        return response["embedding"]

    def add_document(self, filename: str, category: str, content: str):
        """
        Indexa un documento: divide el texto en fragmentos, genera el embedding
        de cada uno y los almacena junto con sus metadatos.
        """
        chunks = split_text_into_chunks(content)
        print(f"Documento '{filename}' dividido en {len(chunks)} fragmentos.")

        for idx, chunk in enumerate(chunks):
            embedding = self.get_embedding(chunk)
            self.documents.append({
                "id": f"{filename}_chunk_{idx}",
                "filename": filename,
                "category": category,
                "content": chunk,
                "embedding": embedding
            })

        self.save()

    def query(self, question: str, top_k: int = 3, category_filter: str = None) -> List[Dict[str, Any]]:
        """
        Busca los top_k fragmentos más similares semánticamente a la pregunta.
        
        Si se indica category_filter, la búsqueda se limita a los documentos
        de esa categoría. Retorna los resultados ordenados por similitud descendente.
        """
        if not self.documents:
            return []

        # Genera el embedding de la consulta con task_type para búsqueda
        response = genai.embed_content(
            model="models/gemini-embedding-001",
            content=question,
            task_type="retrieval_query"
        )
        query_vector = response["embedding"]

        # Aplica el filtro de categoría si fue especificado
        filtered_docs = self.documents
        if category_filter:
            filtered_docs = [
                doc for doc in self.documents
                if doc["category"].lower() == category_filter.lower()
            ]

        # Calcula la similitud de coseno entre la consulta y cada fragmento
        results = []
        for doc in filtered_docs:
            sim = cosine_similarity(query_vector, doc["embedding"])
            results.append((sim, doc))

        results.sort(key=lambda x: x[0], reverse=True)

        # Formatea la salida con el score incluido
        top_results = []
        for sim, doc in results[:top_k]:
            top_results.append({
                "filename": doc["filename"],
                "category": doc["category"],
                "content": doc["content"],
                "score": sim
            })

        return top_results
