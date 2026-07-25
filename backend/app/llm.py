import os
from typing import List, Dict, Any
import requests
import google.generativeai as genai
from dotenv import load_dotenv

# Carga las variables de entorno definidas en el archivo .env
load_dotenv()

# Configura el cliente de Google GenAI con la clave de API
api_key = os.getenv("GEMINI_API_KEY")
if api_key:
    genai.configure(api_key=api_key)


def cohere_rerank(query: str, documents: List[Dict[str, Any]], top_n: int = 3) -> List[Dict[str, Any]]:
    """
    Reclasifica los fragmentos recuperados usando la API de Cohere Rerank.
    
    Si la clave COHERE_API_KEY no está disponible o la llamada falla,
    devuelve los primeros top_n documentos del ranking original por similitud coseno.
    """
    cohere_key = os.getenv("COHERE_API_KEY")
    if not cohere_key or not documents:
        return documents[:top_n]

    url = "https://api.cohere.ai/v1/rerank"
    headers = {
        "Authorization": f"Bearer {cohere_key}",
        "Content-Type": "application/json"
    }

    # Extrae solo el texto de los fragmentos para enviar a la API
    docs_to_rank = [doc["content"] for doc in documents]
    payload = {
        "model": "rerank-multilingual-v3.0",
        "query": query,
        "documents": docs_to_rank,
        "top_n": top_n
    }

    try:
        response = requests.post(url, headers=headers, json=payload, timeout=5)
        if response.status_code == 200:
            results = response.json().get("results", [])
            reranked_docs = []
            for item in results:
                idx = item["index"]
                doc = documents[idx].copy()
                # Reemplaza el score de similitud coseno por el score de relevancia de Cohere
                doc["score"] = item["relevance_score"]
                reranked_docs.append(doc)
            print(f"Reranking aplicado: {len(documents)} fragmentos evaluados, {len(reranked_docs)} seleccionados.")
            return reranked_docs
    except Exception as e:
        print(f"Error al llamar a la API de Cohere Rerank: {e}. Se usa el ranking original.")

    return documents[:top_n]


def generate_answer(question: str, context_chunks: List[Dict[str, Any]], history: List[Any] = None) -> str:
    """
    Genera una respuesta usando el modelo Gemini a partir de los fragmentos de contexto
    y el historial de conversación reciente.
    
    El modelo opera bajo instrucciones estrictas de responder solo con base en los
    documentos provistos, indicando siempre las fuentes utilizadas.
    """
    if not api_key:
        return "Error: GEMINI_API_KEY no configurado en el servidor."

    # Construye el bloque de contexto con el contenido de cada fragmento recuperado
    context_str = ""
    for chunk in context_chunks:
        filename = chunk["filename"]
        category = chunk["category"]
        content = chunk["content"]
        context_str += f"--- Documento: {filename} ({category}) ---\n{content}\n\n"

    # Instrucciones del sistema que delimitan el comportamiento del modelo
    system_prompt = (
        "Eres un asistente de soporte técnico y documental para la plataforma SaaS de AluraCorp.\n"
        "Responde de forma clara, concisa y profesional, basándote ÚNICAMENTE en la información "
        "provista en el contexto.\n\n"
        "Reglas:\n"
        "1. Si la información no está en el contexto, indica que no se encuentra en la documentación "
        "disponible. No inventes datos.\n"
        "2. Al final de cada respuesta incluye una sección 'Fuentes:' con los nombres de los documentos "
        "utilizados.\n"
        "3. Mantén un tono profesional y directo."
    )

    # Construye el historial de conversación si fue proporcionado
    history_str = ""
    if history:
        history_str = "Historial de la conversación:\n"
        for msg in history:
            role_name = "Usuario" if msg.role == "user" else "Asistente"
            history_str += f"{role_name}: {msg.content}\n"
        history_str += "\n"

    prompt = (
        f"Contexto disponible:\n{context_str}\n"
        f"{history_str}"
        f"Pregunta: {question}\n\n"
        "Respuesta:"
    )

    try:
        model = genai.GenerativeModel(
            model_name="gemini-2.5-flash",
            system_instruction=system_prompt
        )
        response = model.generate_content(prompt)
        return response.text

    except Exception as e:
        return f"Error al generar la respuesta con el modelo de lenguaje: {str(e)}"
