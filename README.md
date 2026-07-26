# Challenge Alura - Agente de IA para Documentación

Este es mi proyecto final del Challenge de Alura. Consiste en un agente de inteligencia artificial que puede responder preguntas sobre documentos de una empresa, sin que el usuario tenga que abrir los archivos manualmente.

La idea es simple: subes los documentos (PDFs, CSVs, etc.), y el agente los lee. Después puedes preguntarle cualquier cosa sobre esos documentos y te responde en lenguaje natural, indicando de qué archivo sacó la información.

---

## ¿Cómo funciona?

1. Subes un documento a través de la interfaz web.
2. El sistema lo lee y lo divide en fragmentos más pequeños.
3. Usa la API de Gemini para convertir esos fragmentos en vectores numéricos (embeddings) que representan el significado del texto.
4. Cuando haces una pregunta, el sistema busca los fragmentos más parecidos a tu pregunta.
5. Usa Cohere para ordenar esos fragmentos según cuál es más relevante.
6. Finalmente, Gemini genera una respuesta en lenguaje natural basándose en esos fragmentos.

---

## Tecnologías usadas

- **Python** con **FastAPI** para el backend
- **Google Gemini** para generar embeddings y las respuestas finales
- **Cohere** para mejorar la búsqueda de información relevante
- **HTML, CSS y JavaScript** para la interfaz web (sin frameworks)
- **Docker** para empaquetar y desplegar la aplicación
- **Render** para el deploy en la nube

Librerías de Python para leer los documentos: `pypdf`, `python-docx`, `openpyxl`, `beautifulsoup4`

---

## Estructura del proyecto

```
Challenge-Alura/
├── backend/
│   ├── app/
│   │   ├── main.py          # Servidor principal y endpoints de la API
│   │   ├── parser.py        # Lee los documentos según su formato
│   │   ├── vector_store.py  # Guarda y busca la información con embeddings
│   │   └── llm.py           # Genera la respuesta final con Gemini
│   └── requirements.txt
├── frontend/
│   ├── index.html
│   ├── style.css
│   └── app.js
├── data_samples/            # Documentos de prueba incluidos
├── Dockerfile
├── .env.example
└── README.md
```

---

## Cómo ejecutarlo localmente

### Requisitos
- Python 3.10 o superior
- Clave de API de Gemini → [aistudio.google.com](https://aistudio.google.com/)
- Clave de API de Cohere → [cohere.com](https://cohere.com/) (gratis)

### Pasos

**1. Clonar el repositorio**
```bash
git clone https://github.com/brayan-sketch/Challenge-Alura.git
cd Challenge-Alura
```

**2. Crear el archivo `.env`** (basándote en `.env.example`):
```env
GEMINI_API_KEY=tu_clave_aqui
COHERE_API_KEY=tu_clave_aqui
```

**3. Instalar dependencias**
```bash
cd backend
python -m venv venv
.\venv\Scripts\activate   # En Windows
pip install -r requirements.txt
```

**4. Iniciar el servidor**
```bash
uvicorn app.main:app --reload
```

Abre el navegador en **`http://localhost:8000`**

Al iniciar, si la base de datos está vacía, el servidor carga automáticamente los documentos que están en la carpeta `data_samples/`.

---

## Documentos de muestra

Los documentos de prueba simulan una empresa SaaS llamada AluraCorp e incluyen:

- `planes_y_precios.csv` — planes de suscripción y precios
- `politica_privacidad.pdf` — política de privacidad
- `faq_soporte.html` — preguntas frecuentes de soporte técnico
- `terminos_de_uso.md` — términos y condiciones
- `base_conocimiento_producto.docx` — documentación técnica del producto

---

## Preguntas de ejemplo que puedes hacerle al agente

1. ¿Cuáles son los planes disponibles y sus precios?
2. ¿Cuántos usuarios permite el plan Corporativo?
3. ¿Qué significa el error 429 en la API?
4. ¿Cómo resuelvo un error de token expirado?
5. ¿Qué datos recopila la plataforma de los usuarios?
6. ¿Puedo compartir mis credenciales con otro usuario?
7. ¿Cuál es el límite de peticiones por minuto de la API?
8. ¿Cuál es el endpoint para autenticación?
9. ¿Qué infraestructura de nube usa la plataforma?
10. ¿Cuál es el correo del equipo de soporte técnico?

---

## Ejemplos de respuestas del agente

**Pregunta:** ¿Cuáles son los planes disponibles y sus precios?

> La plataforma ofrece tres planes:
> - **Básico**: $29/mes — hasta 5 usuarios, soporte por email.
> - **Profesional**: $79/mes — hasta 25 usuarios, soporte en chat 24/7.
> - **Corporativo**: $199/mes — usuarios ilimitados, gestor de cuenta dedicado.
>
> *Fuente: planes_y_precios.csv*

---

**Pregunta:** ¿Qué significa el error 429?

> El error 429 significa que superaste el límite de peticiones por minuto de tu plan. Para solucionarlo, puedes implementar un reintento con espera entre intentos (exponential backoff) en tu código de integración.
>
> *Fuente: faq_soporte.html*

---

**Pregunta:** ¿Qué datos recopila la plataforma?

> Según la Política de Privacidad, la plataforma recopila información de los usuarios solo para autenticación, seguridad y mejora del servicio. Los datos se almacenan con cifrado y no se comparten con terceros sin consentimiento. Para dudas de privacidad: compliance@aluracorp.com
>
> *Fuente: politica_privacidad.pdf*

---

## Deploy

La app está desplegada en **Render** y se puede probar en:

🔗 **[https://challenge-alura.onrender.com](https://challenge-alura.onrender.com)**

> **Nota:** Como está en el plan gratuito de Render, si no ha recibido visitas en un rato puede tardar hasta 1 minuto en cargar la primera vez (se "despierta" al recibir una petición).

### Evidencia del deploy

![Evidencia del deploy](evidencia_deploy.png)

---

## Cómo correrlo con Docker

```bash
docker build -t alura-ai-agent .
docker run -d -p 8000:8000 --env-file .env --name alura-agent alura-ai-agent
```

Luego abre `http://localhost:8000` en el navegador.