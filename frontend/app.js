// URL base de la API. Usa el mismo origen que la página si se sirve desde FastAPI,
// o localhost en entorno de desarrollo separado.
const API_BASE_URL = window.location.origin.startsWith('http')
    ? window.location.origin
    : 'http://localhost:8000';

// Referencias a los elementos del DOM
const docList = document.getElementById('doc-list');
const uploadForm = document.getElementById('upload-form');
const fileInput = document.getElementById('file-input');
const docCategory = document.getElementById('doc-category');
const dropzone = document.getElementById('dropzone');
const dropzoneText = document.getElementById('dropzone-text');
const dropzoneIcon = document.getElementById('dropzone-icon');
const selectedFileInfo = document.getElementById('selected-file-info');
const selectedFileName = document.getElementById('selected-file-name');
const btnRemoveFile = document.getElementById('btn-remove-file');
const btnUpload = document.getElementById('btn-upload');
const uploadSpinner = document.getElementById('upload-spinner');
const uploadBtnText = document.getElementById('upload-btn-text');
const btnClearDb = document.getElementById('btn-clear-db');
const chatMessages = document.getElementById('chat-messages');
const chatForm = document.getElementById('chat-form');
const chatInput = document.getElementById('chat-input');
const queryCategoryFilter = document.getElementById('query-category-filter');
const statusIndicator = document.getElementById('status-indicator');
const statusText = document.getElementById('status-text');
const welcomeMessageContent = document.getElementById('welcome-message-content');
const btnSend = document.getElementById('btn-send');

// Archivo seleccionado pendiente de subir
let selectedFile = null;

// Inicialización al cargar el DOM
document.addEventListener('DOMContentLoaded', () => {
    checkApiConnection();
    fetchDocuments();
    setupDropzone();
    setupQuickQueries();
});

// Verifica que el backend está disponible y actualiza el indicador de estado
async function checkApiConnection() {
    try {
        const response = await fetch(`${API_BASE_URL}/api/health`);
        if (response.ok) {
            statusIndicator.className = 'status-indicator online';
            statusText.textContent = 'Conectado a la API';
        } else {
            throw new Error();
        }
    } catch (error) {
        statusIndicator.className = 'status-indicator offline';
        statusText.textContent = 'Servidor desconectado';
    }
}

// Solicita al backend la lista de documentos indexados y los renderiza en la barra lateral
async function fetchDocuments() {
    try {
        const response = await fetch(`${API_BASE_URL}/documents`);
        if (!response.ok) throw new Error('Error al obtener documentos');

        const documents = await response.json();
        renderDocuments(documents);
    } catch (error) {
        console.error(error);
        docList.innerHTML = '<div class="no-docs-message">Error al cargar la base de conocimiento</div>';
    }
}

// Devuelve la clase CSS del badge según la categoría del documento
function getCategoryBadgeClass(category) {
    const cat = category.toLowerCase();
    if (cat.includes('legal') || cat.includes('compliance')) return 'badge-legal';
    if (cat.includes('recursos') || cat.includes('rh') || cat.includes('onboarding')) return 'badge-rh';
    if (cat.includes('financiero') || cat.includes('contable')) return 'badge-financiero';
    if (cat.includes('estrategico') || cat.includes('estratégico')) return 'badge-estrategico';
    if (cat.includes('datos') || cat.includes('sistemas') || cat.includes('api')) return 'badge-sistemas';
    if (cat.includes('marketing') || cat.includes('comercial')) return 'badge-marketing';
    if (cat.includes('comunicacion') || cat.includes('comunicación')) return 'badge-comunicacion';
    return 'badge-default';
}

// Genera los elementos de lista para cada documento indexado
function renderDocuments(documents) {
    if (!documents || documents.length === 0) {
        docList.innerHTML = '<div class="no-docs-message">No hay documentos indexados.</div>';
        
        // Actualiza el mensaje de bienvenida invitando a subir archivos
        welcomeMessageContent.innerHTML = `
            <p><strong>¡Hola!</strong> Soy tu asistente de soporte de IA.</p>
            <p style="color: #ffb703; margin: 10px 0;"><i class="fa-solid fa-triangle-exclamation"></i> Actualmente la base de conocimiento está vacía.</p>
            <p>Por favor, usa el panel lateral para <strong>cargar e indexar documentos</strong> (PDF, CSV, HTML, etc.) para que pueda comenzar a responder tus preguntas corporativas.</p>
        `;
        chatInput.disabled = true;
        chatInput.placeholder = "Carga documentos para habilitar el chat...";
        if (btnSend) btnSend.disabled = true;
        return;
    }

    // Habilitar chat si hay documentos
    chatInput.disabled = false;
    chatInput.placeholder = "Pregunta sobre planes, API, privacidad, soporte técnico...";
    if (btnSend) btnSend.disabled = false;

    // Restaurar saludo normal con sugerencias
    welcomeMessageContent.innerHTML = `
        <p>¡Hola! Soy el asistente de soporte de <strong>AluraCorp SaaS</strong>. Estoy aquí para responder tus dudas sobre el producto, precios, integraciones y políticas.</p>
        <p>Tengo cargada la documentación oficial. Prueba alguna de estas preguntas frecuentes:</p>
        
        <div class="quick-queries" id="quick-queries-container">
            <button class="quick-query-btn">¿Cuáles son los planes disponibles y sus precios?</button>
            <button class="quick-query-btn">¿Qué límite de peticiones por minuto tiene la API?</button>
            <button class="quick-query-btn">¿Cómo se almacenan y protegen los datos de los clientes?</button>
            <button class="quick-query-btn">¿Qué infraestructura de nube usa la plataforma?</button>
        </div>
    `;

    // Volver a enlazar los eventos de los botones rápidos creados dinámicamente
    setupQuickQueries();

    docList.innerHTML = '';
    documents.forEach(doc => {
        const li = document.createElement('li');
        li.className = 'doc-item';

        const badgeClass = getCategoryBadgeClass(doc.category);

        // Selecciona el icono de FontAwesome según la extensión del archivo
        let fileIcon = 'fa-file-lines';
        const ext = doc.filename.split('.').pop().toLowerCase();
        if (ext === 'pdf') fileIcon = 'fa-file-pdf';
        else if (ext === 'docx') fileIcon = 'fa-file-word';
        else if (ext === 'xlsx' || ext === 'csv') fileIcon = 'fa-file-excel';
        else if (ext === 'pptx') fileIcon = 'fa-file-powerpoint';
        else if (ext === 'json') fileIcon = 'fa-file-code';
        else if (ext === 'html') fileIcon = 'fa-html5';

        li.innerHTML = `
            <div class="doc-item-title" title="${doc.filename}">
                <i class="fa-regular ${fileIcon} text-secondary" style="margin-right: 6px;"></i>
                ${doc.filename}
            </div>
            <div class="doc-item-meta">
                <span class="badge ${badgeClass}">${doc.category}</span>
            </div>
        `;
        docList.appendChild(li);
    });
}

// Configura los eventos de la zona de arrastre para selección de archivos
function setupDropzone() {
    // El clic sobre la zona abre el selector nativo de archivos
    dropzone.addEventListener('click', () => fileInput.click());

    fileInput.addEventListener('change', (e) => {
        if (e.target.files.length > 0) {
            handleFileSelection(e.target.files[0]);
        }
    });

    // Resalta la zona cuando un archivo se arrastra encima
    ['dragenter', 'dragover'].forEach(eventName => {
        dropzone.addEventListener(eventName, (e) => {
            e.preventDefault();
            dropzone.classList.add('dragover');
        }, false);
    });

    // Elimina el resaltado al salir o soltar el archivo
    ['dragleave', 'drop'].forEach(eventName => {
        dropzone.addEventListener(eventName, (e) => {
            e.preventDefault();
            dropzone.classList.remove('dragover');
        }, false);
    });

    dropzone.addEventListener('drop', (e) => {
        const dt = e.dataTransfer;
        const files = dt.files;
        if (files.length > 0) {
            handleFileSelection(files[0]);
        }
    });
}

// Valida la extensión del archivo y actualiza la UI para mostrar el archivo seleccionado
function handleFileSelection(file) {
    const ext = file.name.substring(file.name.lastIndexOf('.')).toLowerCase();
    const supported = ['.pdf', '.docx', '.xlsx', '.pptx', '.md', '.csv', '.json', '.html', '.htm'];

    if (!supported.includes(ext)) {
        alert(`Formato de archivo ${ext} no soportado. Por favor, selecciona uno de la lista.`);
        return;
    }

    selectedFile = file;
    selectedFileName.textContent = file.name;

    // Actualiza el icono de la zona de arrastre según el tipo de archivo
    let iconClass = 'fa-file-pdf';
    if (ext === '.docx') iconClass = 'fa-file-word';
    else if (ext === '.xlsx' || ext === '.csv') iconClass = 'fa-file-excel';
    else if (ext === '.pptx') iconClass = 'fa-file-powerpoint';
    else if (ext === '.md') iconClass = 'fa-file-lines';
    else if (ext === '.json') iconClass = 'fa-file-code';
    else if (ext === '.html' || ext === '.htm') iconClass = 'fa-file-code';

    dropzoneIcon.className = `fa-regular ${iconClass} file-icon`;

    dropzone.style.display = 'none';
    selectedFileInfo.style.display = 'flex';
    btnUpload.disabled = false;
}

// Elimina el archivo seleccionado y restaura el estado inicial de la zona de carga
btnRemoveFile.addEventListener('click', (e) => {
    e.stopPropagation();
    resetUploadState();
});

function resetUploadState() {
    selectedFile = null;
    fileInput.value = '';
    dropzoneIcon.className = 'fa-regular fa-file-pdf file-icon';
    dropzone.style.display = 'flex';
    selectedFileInfo.style.display = 'none';
    btnUpload.disabled = true;
}

// Envía el archivo seleccionado al endpoint /upload del backend
uploadForm.addEventListener('submit', async (e) => {
    e.preventDefault();
    if (!selectedFile) return;

    const formData = new FormData();
    formData.append('file', selectedFile);
    formData.append('category', docCategory.value);

    // Muestra el estado de carga en el botón
    btnUpload.disabled = true;
    uploadSpinner.style.display = 'inline-block';
    uploadBtnText.textContent = 'Procesando...';

    try {
        const response = await fetch(`${API_BASE_URL}/upload`, {
            method: 'POST',
            body: formData
        });

        if (!response.ok) {
            const errData = await response.json();
            throw new Error(errData.detail || 'Error al cargar el archivo');
        }

        const result = await response.json();

        // Notifica en el chat que el documento fue indexado correctamente
        appendMessage('bot', `El documento **${result.filename}** fue indexado en la categoría **${result.category}**. Ya puedes hacer consultas sobre su contenido.`);

        // Refresca la lista de documentos y limpia el formulario de carga
        fetchDocuments();
        resetUploadState();
        checkApiConnection();

    } catch (error) {
        alert(error.message);
        btnUpload.disabled = false;
    } finally {
        uploadSpinner.style.display = 'none';
        uploadBtnText.textContent = 'Indexar Documento';
    }
});

// Vacía la base de conocimiento tras confirmación del usuario
btnClearDb.addEventListener('click', async () => {
    if (confirm('¿Confirmas que deseas limpiar toda la base de conocimiento? Se eliminarán todos los vectores y archivos indexados.')) {
        try {
            const response = await fetch(`${API_BASE_URL}/documents`, {
                method: 'DELETE'
            });
            if (response.ok) {
                appendMessage('bot', 'La base de conocimiento fue limpiada. Carga nuevos documentos para continuar usando el agente.');
                fetchDocuments();
            }
        } catch (error) {
            console.error('Error al limpiar la base:', error);
        }
    }
});

// Asigna el texto de cada botón de acceso rápido al campo de entrada y envía el formulario
function setupQuickQueries() {
    document.querySelectorAll('.quick-query-btn').forEach(btn => {
        btn.addEventListener('click', () => {
            chatInput.value = btn.textContent;
            chatForm.dispatchEvent(new Event('submit'));
        });
    });
}

// Crea y agrega un mensaje al área de conversación
function appendMessage(sender, text, sources = []) {
    const messageDiv = document.createElement('div');
    messageDiv.className = `message ${sender === 'user' ? 'user-msg' : 'bot-msg'}`;

    const avatar = document.createElement('div');
    avatar.className = sender === 'user' ? 'user-avatar' : 'bot-avatar';
    avatar.innerHTML = sender === 'user' ? '<i class="fa-solid fa-user"></i>' : '<i class="fa-solid fa-robot"></i>';

    const contentDiv = document.createElement('div');
    contentDiv.className = 'message-content';

    // Convierte negritas en Markdown (**texto**) y saltos de línea a HTML
    let formattedText = text
        .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
        .replace(/\n/g, '<br>');

    contentDiv.innerHTML = `<p>${formattedText}</p>`;

    // Agrega el bloque de fuentes si el backend las retornó
    if (sources && sources.length > 0) {
        const sourcesContainer = document.createElement('div');
        sourcesContainer.className = 'sources-container';
        sourcesContainer.innerHTML = '<div class="sources-title">Fuentes consultadas:</div>';

        const listDiv = document.createElement('div');
        listDiv.className = 'sources-list';

        // Elimina fuentes duplicadas antes de mostrarlas
        const uniqueSources = [];
        const seen = new Set();
        sources.forEach(src => {
            if (!seen.has(src.filename)) {
                seen.add(src.filename);
                uniqueSources.push(src);
            }
        });

        uniqueSources.forEach(src => {
            const tag = document.createElement('span');
            tag.className = 'source-tag';
            tag.innerHTML = `<i class="fa-solid fa-file-invoice"></i> ${src.filename} (${src.category})`;
            listDiv.appendChild(tag);
        });

        sourcesContainer.appendChild(listDiv);
        contentDiv.appendChild(sourcesContainer);
    }

    messageDiv.appendChild(avatar);
    messageDiv.appendChild(contentDiv);
    chatMessages.appendChild(messageDiv);

    // Desplaza el área de mensajes hasta el último mensaje
    chatMessages.scrollTop = chatMessages.scrollHeight;
}

// Muestra el indicador de escritura animado mientras se espera la respuesta del backend
function showTypingIndicator() {
    const indicatorDiv = document.createElement('div');
    indicatorDiv.className = 'message bot-msg typing-indicator-msg';
    indicatorDiv.id = 'typing-indicator';

    const avatar = document.createElement('div');
    avatar.className = 'bot-avatar';
    avatar.innerHTML = '<i class="fa-solid fa-robot"></i>';

    const contentDiv = document.createElement('div');
    contentDiv.className = 'message-content';
    contentDiv.innerHTML = `
        <div class="typing-indicator">
            <div class="typing-dot"></div>
            <div class="typing-dot"></div>
            <div class="typing-dot"></div>
        </div>
    `;

    indicatorDiv.appendChild(avatar);
    indicatorDiv.appendChild(contentDiv);
    chatMessages.appendChild(indicatorDiv);
    chatMessages.scrollTop = chatMessages.scrollHeight;
}

function removeTypingIndicator() {
    const indicator = document.getElementById('typing-indicator');
    if (indicator) {
        indicator.remove();
    }
}

// Maneja el envío del formulario de consulta al agente
chatForm.addEventListener('submit', async (e) => {
    e.preventDefault();
    const queryText = chatInput.value.trim();
    if (!queryText) return;

    appendMessage('user', queryText);
    chatInput.value = '';
    showTypingIndicator();

    try {
        const bodyData = { question: queryText };
        // Incluye el filtro de categoría solo si el usuario seleccionó uno
        if (queryCategoryFilter.value) {
            bodyData.category = queryCategoryFilter.value;
        }

        const response = await fetch(`${API_BASE_URL}/query`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(bodyData)
        });

        removeTypingIndicator();

        if (!response.ok) {
            throw new Error('Error al conectar con el servicio de consultas.');
        }

        const result = await response.json();

        // Si el modelo incluyó la sección "Fuentes:" en el texto, se elimina para evitar duplicados
        // con el bloque de fuentes que se renderiza por separado desde result.sources.
        let cleanAnswer = result.answer;
        const sourcesIndex = cleanAnswer.toLowerCase().lastIndexOf('\nfuentes:');
        if (sourcesIndex !== -1) {
            cleanAnswer = cleanAnswer.substring(0, sourcesIndex).trim();
        }

        appendMessage('bot', cleanAnswer, result.sources);

    } catch (error) {
        removeTypingIndicator();
        appendMessage('bot', `Se produjo un error al procesar la consulta: ${error.message}`);
    }
});
