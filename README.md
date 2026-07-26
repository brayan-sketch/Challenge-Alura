# Challenge Alura — Agente de Documentación SaaS con IA

Agente conversacional de inteligencia artificial orientado al soporte documental de una plataforma SaaS. El sistema permite a los usuarios consultar en lenguaje natural documentos corporativos (políticas, términos, planes, FAQs, guías técnicas) y recibir respuestas precisas con indicación de la fuente consultada.

---

## Descripción General

El proyecto implementa un pipeline RAG (Retrieval-Augmented Generation) completo:

1. Los documentos se cargan, se dividen en fragmentos y se vectorizan mediante embeddings de Google Gemini.
2. Cuando el usuario hace una pregunta, el sistema busca semánticamente los fragmentos más relevantes.
3. Los fragmentos recuperados se reclasifican con Cohere Rerank para mejorar la precisión.
4. El modelo Gemini genera una respuesta fundamentada exclusivamente en el contexto recuperado e indica las fuentes utilizadas.

El backend sirve también el frontend estático, por lo que todo el sistema opera en un único proceso y puerto.

---

## Arquitectura de la Solución

```
Usuario
  │
  ▼
Frontend (HTML + CSS + JS)
  │  peticiones HTTP/JSON
  ▼
FastAPI (backend/app/main.py)
  │
  ├── /upload ──► parser.py ──► vector_store.py (add_document)
  │                                    │
  │                              Gemini Embeddings API
  │                              (models/gemini-embedding-001)
  │
  └── /query ──► vector_store.py (query, similitud coseno)
                      │
                      ▼
               Cohere Rerank API
               (rerank-multilingual-v3.0)
                      │
                      ▼
                 llm.py ──► Gemini Generative API
                            (gemini-2.5-flash)
                                 │
                                 ▼
                           Respuesta + Fuentes
```

### Componentes Principales

| Archivo | Responsabilidad |
|---|---|
| `backend/app/main.py` | Endpoints de la API, ingesta automática al arrancar, servicio de archivos estáticos |
| `backend/app/parser.py` | Extracción de texto por formato: PDF, DOCX, XLSX, PPTX, MD, CSV, JSON, HTML |
| `backend/app/vector_store.py` | Chunking con solapamiento, generación de embeddings, búsqueda por similitud coseno |
| `backend/app/llm.py` | Reranking con Cohere y generación de respuesta con Gemini |
| `frontend/index.html` | Interfaz de chat con carga de documentos y filtro por categoría |
| `frontend/app.js` | Comunicación con la API, renderizado de mensajes y fuentes |
| `Dockerfile` | Empaquetado para despliegue en contenedores (OCI, Docker) |

---

## Tecnologías y Herramientas

### Backend
- **Python 3.12** / compatible con 3.10+
- **FastAPI** — framework web y servidor de archivos estáticos
- **Google Generative AI** (`google-generativeai`) — embeddings y generación de texto
- **Cohere API** — reranking semántico de fragmentos recuperados
- **python-docx** — extracción de texto de archivos Word
- **pypdf** — extracción de texto de archivos PDF
- **openpyxl** — lectura de hojas de cálculo Excel
- **python-pptx** — extracción de texto de presentaciones PowerPoint
- **beautifulsoup4** — parsing de archivos HTML
- **Base vectorial propia** — implementada en Python puro con similitud coseno (`math`), sin dependencias externas como FAISS

### Frontend
- **HTML5 / CSS3 / JavaScript** — sin frameworks adicionales
- **FontAwesome 6** — iconografía
- **Google Fonts (Outfit)** — tipografía

### Infraestructura
- **Docker** — contenerización
- **Oracle Cloud Infrastructure (OCI)** — despliegue en la nube

### Modelos de IA utilizados
| Modelo | Uso |
|---|---|
| `models/gemini-embedding-001` | Generación de vectores de embedding para documentos y consultas |
| `gemini-2.5-flash` | Generación de respuestas en lenguaje natural |
| `rerank-multilingual-v3.0` (Cohere) | Reclasificación de fragmentos por relevancia semántica |

---

## Estructura del Proyecto

```
Challenge-Alura/
├── backend/
│   ├── app/
│   │   ├── main.py            # API principal y arranque de la aplicación
│   │   ├── parser.py          # Parsers de documentos por formato
│   │   ├── vector_store.py    # Base vectorial, chunking y embeddings
│   │   └── llm.py             # Reranking y generación de respuesta
│   ├── requirements.txt       # Dependencias de Python
│   └── documents/             # Directorio de documentos indexados (generado en ejecución)
├── frontend/
│   ├── index.html             # Interfaz de usuario
│   ├── style.css              # Estilos visuales
│   └── app.js                 # Lógica del cliente
├── data_samples/              # Documentos de muestra para pruebas locales
│   ├── generate_samples.py    # Script para regenerar los archivos de muestra
│   ├── politica_privacidad.pdf
│   ├── base_conocimiento_producto.docx
│   ├── metricas_suscripciones.xlsx
│   ├── presentacion_producto.pptx
│   ├── terminos_de_uso.md
│   ├── planes_y_precios.csv
│   ├── configuracion_integracion.json
│   └── faq_soporte.html
├── Dockerfile                 # Configuración de imagen Docker
├── .env.example               # Plantilla de variables de entorno
├── .gitignore
└── README.md
```

---

## Instrucciones para Ejecutar el Proyecto

### Requisitos previos
- Python 3.10 o superior
- API Key de Gemini → [Google AI Studio](https://aistudio.google.com/)
- API Key de Cohere → [cohere.com](https://cohere.com/) (opcional, mejora la precisión)

### Paso 1 — Configurar variables de entorno

Crea un archivo `.env` en la raíz del proyecto basándote en `.env.example`:

```env
GEMINI_API_KEY=tu_clave_de_gemini
COHERE_API_KEY=tu_clave_de_cohere
```

### Paso 2 — Crear entorno virtual e instalar dependencias

```bash
cd backend
python -m venv venv

# Activar en Windows
.\venv\Scripts\activate

# Activar en Linux / macOS
source venv/bin/activate

pip install -r requirements.txt
```

### Paso 3 — (Opcional) Regenerar documentos de muestra

```bash
cd ..
python data_samples/generate_samples.py
```

### Paso 4 — Iniciar el servidor

```bash
cd backend
uvicorn app.main:app --reload
```

Al arrancar, si la base vectorial está vacía, el servidor ingesta automáticamente los documentos de `data_samples/`. El proceso toma unos segundos.

Accede a la interfaz en: **`http://localhost:8000`**

### Ejecución con Docker

```bash
# Construir la imagen
docker build -t alura-ai-agent .

# Ejecutar el contenedor
docker run -d -p 8000:8000 --env-file .env --name alura-agent alura-ai-agent
```

---

## Ejemplos de Preguntas que el Agente Puede Responder

Los documentos de muestra corresponden a una plataforma SaaS. Estas son preguntas representativas que el agente puede resolver:

| Categoría | Pregunta |
|---|---|
| Planes y Precios | ¿Cuáles son los planes disponibles y sus precios mensuales? |
| Planes y Precios | ¿Cuántos usuarios permite el plan Corporativo? |
| Soporte Técnico | ¿Qué significa el error 429 en la API? |
| Soporte Técnico | ¿Cómo resuelvo un error de token expirado? |
| Legal | ¿Qué datos recopila la plataforma de los usuarios? |
| Legal | ¿Puedo compartir mis credenciales de acceso con otro usuario? |
| API / Integración | ¿Cuál es el límite de peticiones por minuto de la API? |
| API / Integración | ¿Cuál es el endpoint para autenticación? |
| Producto | ¿Qué infraestructura de nube utiliza la plataforma? |
| Contacto | ¿Cuál es el correo del equipo de soporte técnico? |

---

## Ejemplos de Respuestas Generadas por el Agente

**Pregunta:** ¿Cuáles son los planes disponibles y sus precios?

**Respuesta del agente:**
> La plataforma ofrece tres planes de suscripción:
>
> - **Básico**: $29.00/mes — hasta 5 usuarios, soporte básico por correo electrónico.
> - **Profesional**: $79.00/mes — hasta 25 usuarios, soporte en chat en vivo 24/7.
> - **Corporativo**: $199.00/mes — usuarios ilimitados, SLA dedicado de 1 hora y gestor de cuenta asignado.
>
> **Fuentes:** planes_y_precios.csv

---

**Pregunta:** ¿Qué significa el error 429 y cómo lo soluciono?

**Respuesta del agente:**
> El error 429 indica que superaste el límite de 5000 peticiones por minuto establecido para tu plan. Para resolverlo, debes implementar en tu código de integración una lógica de reintento con retroceso exponencial (exponential backoff), que espera un tiempo creciente entre cada intento hasta que el límite se libere.
>
> **Fuentes:** faq_soporte.html, configuracion_integracion.json

---

**Pregunta:** ¿Qué datos recopila la plataforma de los usuarios?

**Respuesta del agente:**
> Según la Política de Privacidad de AluraCorp, la plataforma recopila información de los usuarios únicamente para propósitos de autenticación, seguridad y mejora del servicio. Los datos se almacenan en centros de datos con cifrado de extremo a extremo y no se comparten con terceros sin consentimiento explícito. Para consultas de privacidad puede contactar a compliance@aluracorp.com.
>
> **Fuentes:** politica_privacidad.pdf

---

## Despliegue en la Nube

El proyecto está contenerizado y configurado para desplegarse automáticamente en cualquier plataforma que soporte Docker.

### 🌐 Aplicación en Producción (Render)

La aplicación ha sido desplegada con éxito en la nube de **Render** y está disponible en la siguiente dirección:

👉 **[https://challenge-alura.onrender.com](https://challenge-alura.onrender.com)**

> [!NOTE]  
> **Nota sobre la Infraestructura:** Originalmente se contempló el uso de Oracle Cloud Infrastructure (OCI Compute). Sin embargo, debido a limitaciones severas de cuota y disponibilidad de capacidad en la capa gratuita (*Always Free Eligible* de la arquitectura ARM/Ampere) en la región de Latinoamérica (Bogotá), y siguiendo las orientaciones de los instructores de flexibilizar la nube utilizada, se optó por desplegar la imagen Docker de manera robusta y automática en **Render.com**.

### Arquitectura de Despliegue
1. **Contenedorización:** El entorno completo de FastAPI y la interfaz web están empaquetados en una imagen basada en `python:3.12-slim` (definida en el [Dockerfile](file:///c:/Users/braya/OneDrive/Documentos/Alura/Challenge%20Alura/Challenge-Alura/Dockerfile)).
2. **Pipelines de CI/CD:** Render está enlazado directamente a la rama `main` del repositorio de GitHub. Cualquier cambio confirmado reconstruye y despliega la aplicación de forma continua en segundos.
3. **Seguridad y Secretos:** Las claves de las APIs (`GEMINI_API_KEY`, `COHERE_API_KEY` y `GROQ_API_KEY`) se inyectan en tiempo de ejecución de forma segura desde las variables de entorno de la consola de Render, manteniendo el archivo `.env` fuera del control de versiones.

---

## Ejecución Local Alternativa con Docker

Si deseas empaquetar y arrancar el servidor en un contenedor local para simular el entorno de producción, sigue estos comandos:

```bash
# 1. Construir la imagen de Docker
docker build -t alura-ai-agent .

# 2. Ejecutar el contenedor inyectando el archivo .env
docker run -d -p 8000:8000 --env-file .env --name alura-agent alura-ai-agent
```

Una vez iniciado, abre tu navegador en `http://localhost:8000`.