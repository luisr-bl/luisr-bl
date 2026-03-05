/**
 * app.js — SandboxLM v2.1 Frontend
 *
 * New in v2.1:
 *  ✅ Workspace selector (filter search by collection)
 *  ✅ Stats modal with knowledge base dashboard
 *  ✅ Export chat to Markdown (.md download)
 *  ✅ Re-index individual documents
 *  ✅ Summarize documents in a modal
 *  ✅ Workspace badge in input area
 */

'use strict';

const API = '';   // same origin

/* ── State ─────────────────────────────────────────────────────────────────── */
const state = {
    sessionId: null,
    sessions: [],
    documents: [],
    availableModels: [],
    currentModel: '',
    currentWorkspace: 'all',
    queryMode: 'rag',   // 'rag' | 'brain'
    isThinking: false,
    pollInterval: null,
    // Voice
    ttsEnabled: false,           // auto-read AI responses
    isRecording: false,          // mic is actively listening
    currentUtterance: null,      // current TTS utterance being spoken
};

/* ── DOM shortcuts ──────────────────────────────────────────────────────────── */
const $ = id => document.getElementById(id);

const el = {
    statusDot: $('statusDot'),
    statusText: $('statusText'),
    modelSelect: $('modelSelect'),
    btnNewSession: $('btnNewSession'),
    btnStats: $('btnStats'),
    dropZone: $('dropZone'),
    fileInput: $('fileInput'),
    btnBrowse: $('btnBrowse'),
    urlInput: $('urlInput'),
    btnAddUrl: $('btnAddUrl'),
    uploadStatus: $('uploadStatus'),
    uploadFill: $('uploadFill'),
    uploadMsg: $('uploadMsg'),
    indexingSection: $('indexingSection'),
    indexingCurrent: $('indexingCurrent'),
    indexingFill: $('indexingFill'),
    indexingCounter: $('indexingCounter'),
    workspaceSelect: $('workspaceSelect'),
    docCount: $('docCount'),
    docSearch: $('docSearch'),
    docList: $('docList'),
    sessionList: $('sessionList'),
    welcome: $('welcome'),
    messages: $('messages'),
    sourcesBar: $('sourcesBar'),
    sourcesChips: $('sourcesChips'),
    btnExport: $('btnExport'),
    workspaceIndicator: $('workspaceIndicator'),
    wsBadgeText: $('wsBadgeText'),
    btnClearWorkspace: $('btnClearWorkspace'),
    queryInput: $('queryInput'),
    btnSend: $('btnSend'),
    btnMic: $('btnMic'),
    btnTTS: $('btnTTS'),
    btnClearChat: $('btnClearChat'),
    sessionBadge: $('sessionBadge'),
    toastContainer: $('toastContainer'),
    // Modals
    statsModal: $('statsModal'),
    statsBody: $('statsBody'),
    btnCloseStats: $('btnCloseStats'),
    quizModal: $('quizModal'),
    quizContent: $('quizContent'),
    btnCloseQuiz: $('btnCloseQuiz'),
    summaryModal: $('summaryModal'),
    summaryTitle: $('summaryTitle'),
    summaryContent: $('summaryContent'),
    btnCloseSummary: $('btnCloseSummary'),
};

/* ══════════════════════════════════════════════════════════════════════════════
   API HELPERS
══════════════════════════════════════════════════════════════════════════════ */

async function apiFetch(path, options = {}) {
    const r = await fetch(`${API}${path}`, {
        headers: { 'Content-Type': 'application/json', ...(options.headers || {}) },
        ...options,
    });
    if (!r.ok) {
        const body = await r.json().catch(() => ({}));
        throw new Error(body.detail || `HTTP ${r.status}`);
    }
    return r.json();
}

/* ══════════════════════════════════════════════════════════════════════════════
   STATUS POLLING
══════════════════════════════════════════════════════════════════════════════ */

async function pollStatus() {
    try {
        const data = await apiFetch('/api/status');

        el.statusDot.className = 'status-dot online';
        el.statusText.textContent = `${data.documents_total} docs · ${data.model.split(':')[0]}`;

        if (JSON.stringify(data.available_models) !== JSON.stringify(state.availableModels)) {
            state.availableModels = data.available_models;
            state.currentModel = data.model;
            renderModelSelector();
        }

        const idx = data.indexing;
        if (idx.running) {
            el.indexingSection.hidden = false;
            el.indexingCurrent.textContent = idx.current || '—';
            const done = idx.done || 0;
            const total = idx.total || 1;
            const pct = Math.round((done / total) * 100);
            el.indexingFill.style.width = `${pct}%`;
            el.indexingCounter.textContent = `${done} / ${total}`;
        } else {
            el.indexingSection.hidden = true;
        }

        if (data.documents_total !== state.documents.length) {
            await loadDocuments();
        }

    } catch {
        el.statusDot.className = 'status-dot offline';
        el.statusText.textContent = 'Sin conexión con el servidor';
    }
}

function renderModelSelector() {
    el.modelSelect.innerHTML = state.availableModels.map(m =>
        `<option value="${m}" ${m === state.currentModel ? 'selected' : ''}>${m}</option>`
    ).join('');
}

/* ══════════════════════════════════════════════════════════════════════════════
   WORKSPACES
══════════════════════════════════════════════════════════════════════════════ */

async function loadWorkspaces() {
    try {
        const data = await apiFetch('/api/workspaces');
        const select = el.workspaceSelect;
        select.innerHTML = `<option value="all">🌐 Todos los workspaces</option>`;
        for (const ws of data.workspaces) {
            const opt = document.createElement('option');
            opt.value = ws;
            opt.textContent = `📁 ${ws}`;
            select.appendChild(opt);
        }
    } catch (e) {
        console.warn('loadWorkspaces:', e);
    }
}

/* ══════════════════════════════════════════════════════════════════════════════
   STATS MODAL
══════════════════════════════════════════════════════════════════════════════ */

async function showStats() {
    el.statsModal.hidden = false;
    el.statsBody.innerHTML = '<div class="doc-empty">Cargando estadísticas...</div>';
    try {
        const s = await apiFetch('/api/stats');
        const pct = s.total_documents > 0
            ? Math.round((s.indexed_documents / s.total_documents) * 100)
            : 0;

        el.statsBody.innerHTML = `
      <div class="stats-grid">
        <div class="stat-card">
          <span class="stat-value">${s.total_documents}</span>
          <span class="stat-label">Documentos</span>
        </div>
        <div class="stat-card">
          <span class="stat-value">${s.indexed_documents}</span>
          <span class="stat-label">Indexados</span>
        </div>
        <div class="stat-card">
          <span class="stat-value">${s.pending_documents}</span>
          <span class="stat-label">Pendientes</span>
        </div>
        <div class="stat-card">
          <span class="stat-value">${s.total_chunks.toLocaleString()}</span>
          <span class="stat-label">Fragmentos</span>
        </div>
        <div class="stat-card">
          <span class="stat-value">${s.storage_mb}</span>
          <span class="stat-label">MB vectores</span>
        </div>
        <div class="stat-card">
          <span class="stat-value">${pct}%</span>
          <span class="stat-label">Indexado</span>
        </div>
      </div>

      <p class="stats-section-title">📁 Workspaces</p>
      <div>
        <div class="ws-row" style="font-size:10px;color:var(--text-muted);font-weight:600">
          <span>Workspace</span><span style="text-align:right">Total</span>
          <span style="text-align:right;color:var(--success)">Index.</span><span>Cobertura</span>
        </div>
        ${s.workspaces.map(ws => {
            const coverage = ws.total > 0 ? Math.round((ws.indexed / ws.total) * 100) : 0;
            return `<div class="ws-row">
            <span class="ws-name" title="${escHtml(ws.workspace)}">${escHtml(ws.workspace)}</span>
            <span class="ws-total">${ws.total}</span>
            <span class="ws-indexed">${ws.indexed}</span>
            <div class="ws-bar-wrap">
              <div class="ws-bar-fill" style="width:${coverage}%"></div>
            </div>
          </div>`;
        }).join('')}
      </div>
    `;
    } catch (e) {
        el.statsBody.innerHTML = `<div class="doc-empty" style="color:var(--danger)">Error: ${escHtml(e.message)}</div>`;
    }
}

/* ══════════════════════════════════════════════════════════════════════════════
   DOCUMENTS
══════════════════════════════════════════════════════════════════════════════ */

async function loadDocuments() {
    try {
        const ws = state.currentWorkspace !== 'all' ? state.currentWorkspace : null;
        const url = ws ? `/api/documents?workspace=${encodeURIComponent(ws)}` : '/api/documents';
        const data = await apiFetch(url);
        state.documents = data.documents;
        renderDocuments(state.documents);
        el.docCount.textContent = state.documents.length;
    } catch (e) {
        console.warn('loadDocuments:', e);
    }
}

function renderDocuments(docs) {
    const filter = el.docSearch.value.toLowerCase();
    const filtered = filter
        ? docs.filter(d => d.filename.toLowerCase().includes(filter))
        : docs;

    if (!filtered.length) {
        el.docList.innerHTML = `<div class="doc-empty">${filter ? 'Sin resultados.' : 'No hay documentos aún.'}</div>`;
        return;
    }

    el.docList.innerHTML = filtered.map(doc => {
        const dotClass = doc.indexed ? 'indexed' : 'unindexed';
        const chunks = doc.indexed ? `${doc.chunks}c` : '—';
        const shortName = doc.filename.replace(/_/g, ' ').replace(/\.md$/, '');
        const wsIcon = doc.workspace === 'general' ? '📄' : '📁';

        return `<div class="doc-item" title="${escHtml(doc.filename)} (${doc.workspace})">
      <span class="doc-dot ${dotClass}"></span>
      <span class="doc-name">${wsIcon} ${escHtml(shortName)}</span>
      <span class="doc-meta">${chunks}</span>
      <div class="doc-actions">
        <button class="doc-action-btn" onclick="askAboutDoc('${escHtml(doc.filename)}')" title="Preguntar">💬</button>
        <button class="doc-action-btn" onclick="launchSummary('${escHtml(doc.filename)}')" title="Resumir">📝</button>
        <button class="doc-action-btn" onclick="launchQuiz('${escHtml(doc.filename)}')" title="Quiz">🎓</button>
        <button class="doc-action-btn" onclick="reindexDoc('${escHtml(doc.filename)}')" title="Re-indexar">🔄</button>
      </div>
    </div>`;
    }).join('');
}

window.askAboutDoc = function (filename) {
    const shortName = filename.replace(/_/g, ' ').replace(/\.md$/, '');
    el.queryInput.value = `Resume el documento "${shortName}"`;
    el.queryInput.dispatchEvent(new Event('input'));
    el.queryInput.focus();
};

window.launchQuiz = async function (filename) {
    showToast('info', '🎓', 'Generando quiz...');
    try {
        const data = await apiFetch(`/api/quiz/${encodeURIComponent(filename)}`);
        el.quizContent.innerHTML = renderMarkdown(data.quiz);
        el.quizModal.hidden = false;
        el.quizContent.querySelectorAll('pre code').forEach(b => hljs.highlightElement(b));
    } catch (e) {
        showToast('error', '❌', `Error: ${e.message}`);
    }
};

window.launchSummary = async function (filename) {
    const shortName = filename.replace(/_/g, ' ').replace(/\.md$/, '');
    el.summaryTitle.textContent = `📝 Resumen: ${shortName}`;
    el.summaryContent.innerHTML = '<div class="doc-empty"><span class="spinner-mini"></span> Generando resumen...</div>';
    el.summaryModal.hidden = false;
    try {
        const data = await apiFetch(`/api/summarize/${encodeURIComponent(filename)}`);
        el.summaryContent.innerHTML = renderMarkdown(data.summary);
    } catch (e) {
        el.summaryContent.innerHTML = `<p style="color:var(--danger)">Error: ${escHtml(e.message)}</p>`;
    }
};

window.reindexDoc = async function (filename) {
    showToast('info', '🔄', `Re-indexando: ${filename}`);
    try {
        await apiFetch(`/api/reindex/${encodeURIComponent(filename)}`, { method: 'POST' });
        showToast('success', '✅', 'Re-indexado iniciado en background');
        setTimeout(loadDocuments, 3000);
    } catch (e) {
        showToast('error', '❌', `Error: ${e.message}`);
    }
};

/* ══════════════════════════════════════════════════════════════════════════════
   SESSIONS
══════════════════════════════════════════════════════════════════════════════ */

async function loadSessions() {
    try {
        const data = await apiFetch('/api/sessions');
        state.sessions = data.sessions;
        renderSessions();
    } catch (e) {
        console.warn('loadSessions:', e);
    }
}

function renderSessions() {
    if (!state.sessions.length) {
        el.sessionList.innerHTML = '<div class="doc-empty">Sin sesiones previas.</div>';
        return;
    }
    el.sessionList.innerHTML = state.sessions.map(s => `
    <div class="session-item ${s.id === state.sessionId ? 'active' : ''}" onclick="switchSession('${s.id}')">
      <span class="session-preview">${escHtml(s.preview)}</span>
      <span class="session-count">${s.messages}✉</span>
      <button class="session-delete" onclick="deleteSession(event, '${s.id}')" title="Eliminar">×</button>
    </div>`).join('');
}

async function newSession() {
    state.sessionId = null;
    clearMessages();
    await loadSessions();
    el.sessionBadge.textContent = 'Sesión: nueva';
    showToast('success', '✨', 'Nueva sesión iniciada');
}

window.switchSession = async function (sessionId) {
    try {
        const data = await apiFetch(`/api/sessions/${sessionId}`);
        state.sessionId = sessionId;
        clearMessages();
        if (data.history && data.history.length) {
            el.welcome.hidden = true;
            el.messages.hidden = false;
            for (const turn of data.history) {
                appendMessage('user', turn.user);
                appendMessage('ai', turn.ai);
                if (turn.sources && turn.sources.length) showSources(turn.sources);
            }
            scrollToBottom();
        }
        el.sessionBadge.textContent = `Sesión: ${sessionId}`;
        renderSessions();
        showToast('info', '💬', `Sesión ${sessionId} cargada`);
    } catch (e) {
        showToast('error', '❌', `Error: ${e.message}`);
    }
};

window.deleteSession = async function (event, sessionId) {
    event.stopPropagation();
    try {
        await apiFetch(`/api/sessions/${sessionId}`, { method: 'DELETE' });
        if (state.sessionId === sessionId) { state.sessionId = null; clearMessages(); }
        await loadSessions();
        showToast('success', '🗑️', 'Sesión eliminada');
    } catch (e) {
        showToast('error', '❌', `Error: ${e.message}`);
    }
};

/* ══════════════════════════════════════════════════════════════════════════════
   EXPORT
══════════════════════════════════════════════════════════════════════════════ */

async function exportSession() {
    if (!state.sessionId) {
        showToast('info', '💡', 'No hay sesión activa con mensajes.');
        return;
    }
    try {
        const r = await fetch(`/api/sessions/${state.sessionId}/export`);
        if (!r.ok) { const e = await r.json(); throw new Error(e.detail); }
        const blob = await r.blob();
        const filename = `chat_${state.sessionId}.md`;
        const a = document.createElement('a');
        a.href = URL.createObjectURL(blob);
        a.download = filename;
        document.body.appendChild(a);
        a.click();
        // Revoke after click, not after remove (avoids immediate revocation)
        setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 200);
        showToast('success', '⬇', `Exportado: ${filename}`);
    } catch (e) {
        showToast('error', '❌', `No se pudo exportar: ${e.message}`);
    }
}

/* ══════════════════════════════════════════════════════════════════════════════
   CHAT
══════════════════════════════════════════════════════════════════════════════ */

async function sendQuery() {
    const query = el.queryInput.value.trim();
    if (!query || state.isThinking) return;

    state.isThinking = true;
    el.btnSend.disabled = true;
    el.welcome.hidden = true;
    el.messages.hidden = false;
    el.sourcesBar.hidden = true;

    appendMessage('user', query);
    el.queryInput.value = '';
    el.queryInput.style.height = 'auto';
    showTypingIndicator();
    scrollToBottom();

    // ── Thinking timer — updates the typing indicator every second ──
    const thinkStart = Date.now();
    const thinkTimer = setInterval(() => {
        const secs = Math.round((Date.now() - thinkStart) / 1000);
        const timerEl = document.getElementById('thinkingTimer');
        if (timerEl) timerEl.textContent = `Pensando… ${secs}s`;
    }, 1000);

    // Safety timeout: always unblock after 10 minutes
    const safetyTimer = setTimeout(() => {
        state.isThinking = false;
        el.btnSend.disabled = false;
        removeTypingIndicator();
        clearInterval(thinkTimer);
    }, 600_000);

    try {
        const body = {
            query,
            session_id: state.sessionId || undefined,
            strict: state.queryMode === 'brain',
        };
        if (state.currentWorkspace && state.currentWorkspace !== 'all') {
            body.workspace = state.currentWorkspace;
        }

        // ── SSE streaming ──
        const resp = await fetch(`${API}/api/query/stream`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(body),
        });

        if (!resp.ok) {
            const errData = await resp.json().catch(() => ({}));
            throw new Error(errData.detail || `HTTP ${resp.status}`);
        }

        removeTypingIndicator();

        // Create an empty AI message bubble that we'll fill token by token
        const aiMsgEl = appendMessage('ai', '', /* streaming= */ true);
        const contentEl = aiMsgEl.querySelector('.msg-content .msg-text');
        let fullText = '';
        let metaData = null;

        const reader = resp.body.getReader();
        const decoder = new TextDecoder();
        let buffer = '';

        while (true) {
            const { done, value } = await reader.read();
            if (done) break;

            buffer += decoder.decode(value, { stream: true });
            const lines = buffer.split('\n');
            buffer = lines.pop(); // keep incomplete last line

            for (const line of lines) {
                // SSE keep-alive comment — ignore silently
                if (line.startsWith(': ')) continue;
                if (!line.startsWith('data: ')) continue;

                let evt;
                try { evt = JSON.parse(line.slice(6)); } catch { continue; }

                if (evt.type === 'meta') {
                    metaData = evt;
                    state.sessionId = evt.session_id;
                    el.sessionBadge.textContent = `Sesión: ${state.sessionId}`;

                } else if (evt.type === 'token') {
                    fullText += evt.text;
                    // Render markdown incrementally every few tokens to avoid thrashing
                    if (typeof marked !== 'undefined') {
                        contentEl.innerHTML = marked.parse(fullText);
                    } else {
                        contentEl.textContent = fullText;
                    }
                    scrollToBottom();

                } else if (evt.type === 'done') {
                    // Final render pass
                    if (typeof marked !== 'undefined') {
                        contentEl.innerHTML = marked.parse(
                            fullText.trim().length > 2
                                ? fullText
                                : '[🧠 Conocimiento general] No encontré información específica. Intenta reformular la pregunta.'
                        );
                    }
                    // Auto-speak the response if TTS is enabled
                    autoSpeak(fullText);
                    break;

                } else if (evt.type === 'error') {
                    throw new Error(evt.message);
                }
            }
        }

        // Apply tier badge & sources using metaData
        if (metaData) {
            const tierInfo = {
                'local': { icon: '🏠', label: 'Documentos locales', cls: 'tier-local' },
                'llm-knowledge': { icon: '🧠', label: 'Conocimiento de ' + (state.currentModel.split(':')[0] || 'IA'), cls: 'tier-llm' },
                'web-search': { icon: '🌐', label: 'Búsqueda web (DuckDuckGo)', cls: 'tier-web' },
            };
            const t = tierInfo[metaData.tier];
            if (t) {
                const badge = document.createElement('div');
                badge.className = `tier-badge ${t.cls}`;
                badge.innerHTML = `${t.icon} <span>${t.label}</span>`;
                aiMsgEl.querySelector('.msg-content').appendChild(badge);

                if (metaData.tier === 'llm-knowledge') {
                    showToast('info', '🧠', `Sin docs locales — respondió ${state.currentModel.split(':')[0]}`);
                } else if (metaData.tier === 'web-search') {
                    showToast('info', '🌐', 'Respuesta obtenida de la web');
                }
            }
            if (metaData.sources && metaData.sources.length) showSources(metaData.sources);
            else el.sourcesBar.hidden = true;
        }

        scrollToBottom();
        await loadSessions();

    } catch (e) {
        removeTypingIndicator();
        appendMessage('ai', `❌ **Error al conectar con el modelo:** ${e.message}\n\nVerifica que Ollama esté corriendo.`);
        showToast('error', '❌', e.message);
    } finally {
        clearTimeout(safetyTimer);
        clearInterval(thinkTimer);
        state.isThinking = false;
        el.btnSend.disabled = false;
        // Small delay before refocusing so DOM is settled
        setTimeout(() => el.queryInput.focus(), 100);
    }
}






function appendMessage(role, text, streaming = false) {
    const div = document.createElement('div');
    div.className = `message ${role === 'user' ? 'user-msg' : ''}`;
    const avatar = role === 'user'
        ? '<div class="msg-avatar user">👤</div>'
        : '<div class="msg-avatar ai">🧠</div>';
    const author = role === 'user' ? 'Tú' : 'SandboxLM';

    // Speaker button for AI messages (TTS)
    const speakerBtn = role === 'ai'
        ? `<button class="btn-speak" title="Leer en voz alta" onclick="speakMessage(this)">
             <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
               <polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5"/>
               <path d="M15.54 8.46a5 5 0 010 7.07"/>
             </svg>
           </button>`
        : '';

    // In streaming mode, create a span with class msg-text that we can update
    const bodyHtml = streaming
        ? `<div class="markdown-body msg-text"></div>`
        : `<div class="markdown-body">${renderMarkdown(text)}</div>`;

    div.innerHTML = `${avatar}
    <div class="msg-content">
      <div class="msg-author">${author} ${speakerBtn}</div>
      ${bodyHtml}
    </div>`;
    el.messages.appendChild(div);
    if (!streaming) {
        div.querySelectorAll('pre code').forEach(b => hljs.highlightElement(b));
    }
    return div;  // return element so caller can update streaming content
}


function showTypingIndicator() {
    const div = document.createElement('div');
    div.id = 'typingIndicator';
    div.className = 'typing-indicator';
    div.innerHTML = `<div class="msg-avatar ai">🧠</div>
    <div class="typing-dots">
      <div class="typing-dot"></div>
      <div class="typing-dot"></div>
      <div class="typing-dot"></div>
    </div>`;
    el.messages.appendChild(div);
}

function removeTypingIndicator() {
    const t = $('typingIndicator');
    if (t) t.remove();
}

function showSources(sources) {
    const MAX_VISIBLE = 5;
    const total = sources.length;
    const visible = sources.slice(0, MAX_VISIBLE);
    const hidden = sources.slice(MAX_VISIBLE);

    const chips = visible.map(s =>
        `<span class="source-chip" title="${escHtml(s)}">${escHtml(s.replace(/_/g, ' ').replace(/\.md$/, ''))}</span>`
    ).join('');

    const moreBtn = hidden.length > 0
        ? `<button class="btn-text" id="btnShowMoreSources" style="font-size:11px;margin-left:4px">+${hidden.length} más</button>`
        : '';

    el.sourcesChips.innerHTML = chips + moreBtn;
    el.sourcesBar.hidden = false;

    // Toggle extra sources
    const btnMore = document.getElementById('btnShowMoreSources');
    if (btnMore) {
        let expanded = false;
        btnMore.addEventListener('click', () => {
            expanded = !expanded;
            if (expanded) {
                const extraChips = hidden.map(s =>
                    `<span class="source-chip">${escHtml(s.replace(/_/g, ' ').replace(/\.md$/, ''))}</span>`
                ).join('');
                btnMore.insertAdjacentHTML('beforebegin', extraChips);
                btnMore.textContent = 'Ver menos';
            } else {
                // Remove extra chips
                el.sourcesChips.querySelectorAll('.source-chip').forEach((c, i) => {
                    if (i >= MAX_VISIBLE) c.remove();
                });
                btnMore.textContent = `+${hidden.length} más`;
            }
        });
    }

    // Toggle hide/show entire sources bar via label click
    el.sourcesBar.querySelector('.sources-label').title = 'Clic para ocultar fuentes';
}

function clearMessages() {
    el.messages.innerHTML = '';
    el.messages.hidden = true;
    el.welcome.hidden = false;
    el.sourcesBar.hidden = true;
    el.sessionBadge.textContent = 'Sesión: nueva';
}

function scrollToBottom() {
    setTimeout(() => { el.messages.scrollTop = el.messages.scrollHeight; }, 50);
}

/* ══════════════════════════════════════════════════════════════════════════════
   INGESTION
══════════════════════════════════════════════════════════════════════════════ */

function showUploadProgress(msg, indeterminate = true) {
    el.uploadStatus.hidden = false;
    el.uploadMsg.textContent = msg;
    if (indeterminate) {
        el.uploadFill.classList.add('indeterminate');
        el.uploadFill.style.width = '';
    } else {
        el.uploadFill.classList.remove('indeterminate');
        el.uploadFill.style.width = '0%';
    }
}
function hideUploadProgress() { el.uploadStatus.hidden = true; }

async function uploadFile(file) {
    showUploadProgress(`Subiendo: ${file.name}...`);
    const form = new FormData();
    form.append('file', file);
    try {
        const r = await fetch('/api/add-file', { method: 'POST', body: form });
        const data = await r.json();
        if (!r.ok) throw new Error(data.detail || `HTTP ${r.status}`);
        hideUploadProgress();
        showToast('success', '📄', data.message);
        await loadDocuments();
        await loadWorkspaces();
    } catch (e) {
        hideUploadProgress();
        showToast('error', '❌', `Error: ${e.message}`);
    }
}

async function addUrl() {
    const url = el.urlInput.value.trim();
    if (!url) { showToast('info', '💡', 'Ingresa una URL primero.'); return; }
    showUploadProgress(`Descargando: ${url.slice(0, 40)}...`);
    try {
        const data = await apiFetch('/api/add-url', {
            method: 'POST',
            body: JSON.stringify({ url, workspace: state.currentWorkspace !== 'all' ? state.currentWorkspace : 'general' }),
        });
        el.urlInput.value = '';
        hideUploadProgress();
        showToast('success', '🌐', data.message);
        await loadDocuments();
        await loadWorkspaces();
    } catch (e) {
        hideUploadProgress();
        showToast('error', '❌', `Error: ${e.message}`);
    }
}

/* ══════════════════════════════════════════════════════════════════════════════
   MODEL
══════════════════════════════════════════════════════════════════════════════ */

async function changeModel(model) {
    try {
        const data = await apiFetch('/api/model', { method: 'PUT', body: JSON.stringify({ model }) });
        state.currentModel = data.model;
        showToast('success', '🤖', `Modelo: ${data.model}`);
    } catch (e) {
        showToast('error', '❌', `No se pudo cambiar: ${e.message}`);
        el.modelSelect.value = state.currentModel;
    }
}

/* ══════════════════════════════════════════════════════════════════════════════
   TOASTS
══════════════════════════════════════════════════════════════════════════════ */

function showToast(type, icon, message) {
    const toast = document.createElement('div');
    toast.className = `toast ${type}`;
    toast.innerHTML = `<span class="toast-icon">${icon}</span><span>${escHtml(message)}</span>`;
    el.toastContainer.appendChild(toast);
    setTimeout(() => toast.remove(), 3200);
}

/* ══════════════════════════════════════════════════════════════════════════════
   MARKDOWN
══════════════════════════════════════════════════════════════════════════════ */

marked.setOptions({ gfm: true, breaks: true });
function renderMarkdown(text) {
    if (!text) return '';
    try { return marked.parse(text); }
    catch { return `<pre>${escHtml(text)}</pre>`; }
}
function escHtml(str) {
    return String(str)
        .replace(/&/g, '&amp;').replace(/</g, '&lt;')
        .replace(/>/g, '&gt;').replace(/"/g, '&quot;');
}

/* ══════════════════════════════════════════════════════════════════════════════
   EVENT LISTENERS
══════════════════════════════════════════════════════════════════════════════ */

el.queryInput.addEventListener('keydown', e => {
    if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); sendQuery(); }
});
el.queryInput.addEventListener('input', () => {
    el.queryInput.style.height = 'auto';
    el.queryInput.style.height = `${Math.min(el.queryInput.scrollHeight, 180)}px`;
});

el.btnSend.addEventListener('click', sendQuery);
el.btnNewSession.addEventListener('click', newSession);
el.btnClearChat.addEventListener('click', () => { clearMessages(); state.sessionId = null; });
el.modelSelect.addEventListener('change', e => changeModel(e.target.value));

// Workspace selector
el.workspaceSelect.addEventListener('change', async e => {
    state.currentWorkspace = e.target.value;
    if (state.currentWorkspace !== 'all') {
        el.workspaceIndicator.hidden = false;
        el.wsBadgeText.textContent = state.currentWorkspace;
    } else {
        el.workspaceIndicator.hidden = true;
    }
    await loadDocuments();
});
el.btnClearWorkspace.addEventListener('click', () => {
    el.workspaceSelect.value = 'all';
    state.currentWorkspace = 'all';
    el.workspaceIndicator.hidden = true;
    loadDocuments();
});

// ── RAG / Brain mode toggle ──────────────────────────────────────────────────
document.querySelectorAll('.rag-toggle-btn').forEach(btn => {
    btn.addEventListener('click', () => {
        const mode = btn.dataset.mode;          // 'rag' | 'brain'
        if (mode === state.queryMode) return;   // already active — no-op

        state.queryMode = mode;

        // Update button active states
        document.querySelectorAll('.rag-toggle-btn').forEach(b =>
            b.classList.toggle('active', b.dataset.mode === mode));

        // Visual feedback toast
        if (mode === 'brain') {
            showToast('info', '🧠', 'Modo Cerebro activado — usa solo el conocimiento interno del modelo');
        } else {
            showToast('info', '📚', 'Modo RAG activado — busca en tus documentos locales');
        }
    });
});

// Stats
el.btnStats.addEventListener('click', showStats);
el.btnCloseStats.addEventListener('click', () => { el.statsModal.hidden = true; });
el.statsModal.addEventListener('click', e => { if (e.target === el.statsModal) el.statsModal.hidden = true; });

// Export
el.btnExport.addEventListener('click', exportSession);

// File browse / drop
el.btnBrowse.addEventListener('click', () => el.fileInput.click());
el.fileInput.addEventListener('change', e => {
    if (e.target.files[0]) uploadFile(e.target.files[0]);
    e.target.value = '';
});
el.dropZone.addEventListener('dragover', e => {
    e.preventDefault(); el.dropZone.classList.add('drag-over');
});
el.dropZone.addEventListener('dragleave', () => el.dropZone.classList.remove('drag-over'));
el.dropZone.addEventListener('drop', e => {
    e.preventDefault(); el.dropZone.classList.remove('drag-over');
    const f = e.dataTransfer.files[0]; if (f) uploadFile(f);
});

// URL
el.btnAddUrl.addEventListener('click', addUrl);
el.urlInput.addEventListener('keydown', e => { if (e.key === 'Enter') addUrl(); });

// Doc filter
el.docSearch.addEventListener('input', () => renderDocuments(state.documents));

// Welcome chips
document.querySelectorAll('.chip').forEach(chip => {
    chip.addEventListener('click', () => {
        el.queryInput.value = chip.dataset.q;
        el.queryInput.dispatchEvent(new Event('input'));
        sendQuery();
    });
});

// Modal closes
el.btnCloseQuiz.addEventListener('click', () => { el.quizModal.hidden = true; });
el.btnCloseSummary.addEventListener('click', () => { el.summaryModal.hidden = true; });
el.quizModal.addEventListener('click', e => { if (e.target === el.quizModal) el.quizModal.hidden = true; });
el.summaryModal.addEventListener('click', e => { if (e.target === el.summaryModal) el.summaryModal.hidden = true; });

// Sources bar: click label to toggle chips visibility
el.sourcesBar.querySelector('.sources-label').addEventListener('click', () => {
    const chips = el.sourcesChips;
    chips.hidden = !chips.hidden;
    const label = el.sourcesBar.querySelector('.sources-label');
    const currentText = label.textContent || '';
    if (chips.hidden) {
        label.textContent = 'Fuentes ▶';
    } else {
        label.textContent = 'Fuentes ▼';
    }
});

// Escape hides sources bar
document.addEventListener('keydown', e => {
    if (e.key === 'Escape') {
        // Stop TTS if speaking
        if (window.speechSynthesis && window.speechSynthesis.speaking) {
            window.speechSynthesis.cancel();
            document.querySelectorAll('.btn-speak.speaking').forEach(b => b.classList.remove('speaking'));
        }
        // Stop mic if recording
        if (state.isRecording && state._recognition) {
            state._recognition.stop();
        }
        if (!el.statsModal.hidden) { el.statsModal.hidden = true; return; }
        if (!el.quizModal.hidden) { el.quizModal.hidden = true; return; }
        if (!el.summaryModal.hidden) { el.summaryModal.hidden = true; return; }
        if (!el.sourcesBar.hidden) { el.sourcesBar.hidden = true; }
    }
});

/* ══════════════════════════════════════════════════════════════════════════════
   🎙️ VOICE INPUT (Speech-to-Text) — 100% Local via Web Speech API
══════════════════════════════════════════════════════════════════════════════ */

const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;

function initVoiceInput() {
    if (!SpeechRecognition) {
        el.btnMic.title = 'Tu navegador no soporta Speech Recognition (usa Chrome o Edge)';
        el.btnMic.style.opacity = '0.3';
        el.btnMic.style.cursor = 'not-allowed';
        return;
    }

    const recognition = new SpeechRecognition();
    recognition.lang = 'es-ES';            // Default: Spanish
    recognition.interimResults = true;      // Show words as they're recognized
    recognition.continuous = true;          // Keep listening until manually stopped
    recognition.maxAlternatives = 1;
    state._recognition = recognition;

    recognition.onstart = () => {
        state.isRecording = true;
        el.btnMic.classList.add('recording');
        el.btnMic.title = 'Escuchando... (clic para detener)';
        showToast('info', '🎙️', 'Escuchando... habla ahora');
    };

    recognition.onend = () => {
        state.isRecording = false;
        el.btnMic.classList.remove('recording');
        el.btnMic.title = 'Dictar con micrófono (Speech-to-Text)';
    };

    recognition.onerror = (event) => {
        state.isRecording = false;
        el.btnMic.classList.remove('recording');
        if (event.error === 'not-allowed') {
            showToast('error', '🎙️', 'Permiso de micrófono denegado. Habilítalo en la configuración del navegador.');
        } else if (event.error !== 'aborted') {
            showToast('error', '🎙️', `Error de voz: ${event.error}`);
        }
    };

    let finalTranscript = '';

    recognition.onresult = (event) => {
        let interimTranscript = '';
        for (let i = event.resultIndex; i < event.results.length; i++) {
            const transcript = event.results[i][0].transcript;
            if (event.results[i].isFinal) {
                finalTranscript += transcript + ' ';
            } else {
                interimTranscript += transcript;
            }
        }
        // Show in textarea with interim results in gray
        el.queryInput.value = finalTranscript + interimTranscript;
        el.queryInput.dispatchEvent(new Event('input')); // auto-resize
    };

    el.btnMic.addEventListener('click', () => {
        if (state.isRecording) {
            recognition.stop();
            // Trim the final text
            el.queryInput.value = el.queryInput.value.trim();
        } else {
            finalTranscript = el.queryInput.value ? el.queryInput.value + ' ' : '';
            recognition.start();
        }
    });
}

/* ══════════════════════════════════════════════════════════════════════════════
   🔊 VOICE OUTPUT (Text-to-Speech) — 100% Local via SpeechSynthesis API
══════════════════════════════════════════════════════════════════════════════ */

function initVoiceOutput() {
    if (!window.speechSynthesis) {
        el.btnTTS.title = 'Tu navegador no soporta Text-to-Speech';
        el.btnTTS.style.opacity = '0.3';
        el.btnTTS.style.cursor = 'not-allowed';
        return;
    }

    // TTS Toggle button
    el.btnTTS.addEventListener('click', () => {
        state.ttsEnabled = !state.ttsEnabled;
        el.btnTTS.classList.toggle('tts-active', state.ttsEnabled);
        if (state.ttsEnabled) {
            showToast('info', '🔊', 'Lectura en voz alta activada');
        } else {
            // Stop any current speech
            window.speechSynthesis.cancel();
            document.querySelectorAll('.btn-speak.speaking').forEach(b => b.classList.remove('speaking'));
            showToast('info', '🔇', 'Lectura en voz alta desactivada');
        }
    });
}

/**
 * Strips markdown/HTML tags to get clean text for TTS.
 */
function stripForTTS(text) {
    return text
        .replace(/```[\s\S]*?```/g, ' (bloque de código omitido) ')  // code blocks
        .replace(/`[^`]+`/g, '')             // inline code
        .replace(/#{1,6}\s*/g, '')           // headers
        .replace(/\*{1,2}([^*]+)\*{1,2}/g, '$1')  // bold/italic
        .replace(/\[([^\]]+)\]\([^)]+\)/g, '$1')   // links
        .replace(/[\-\*]\s/g, ', ')          // list items
        .replace(/\n{2,}/g, '. ')            // paragraphs
        .replace(/\n/g, ' ')                 // newlines
        .replace(/\s{2,}/g, ' ')             // extra spaces
        .trim();
}

/**
 * Speaks the given text using the SpeechSynthesis API.
 * Returns the SpeechSynthesisUtterance for control.
 */
function speakText(text, onEnd) {
    if (!window.speechSynthesis) return null;

    // Cancel any in-progress speech
    window.speechSynthesis.cancel();

    const clean = stripForTTS(text);
    if (!clean || clean.length < 3) return null;

    const utterance = new SpeechSynthesisUtterance(clean);
    utterance.lang = 'es-ES';
    utterance.rate = 1.05;       // slightly faster than default
    utterance.pitch = 1.0;
    utterance.volume = 1.0;

    // Try to pick a good Spanish voice
    const voices = window.speechSynthesis.getVoices();
    const esVoice = voices.find(v => v.lang.startsWith('es') && v.localService)
        || voices.find(v => v.lang.startsWith('es'));
    if (esVoice) utterance.voice = esVoice;

    utterance.onend = () => {
        state.currentUtterance = null;
        if (onEnd) onEnd();
    };

    state.currentUtterance = utterance;
    window.speechSynthesis.speak(utterance);
    return utterance;
}

/**
 * Called when user clicks a speaker button on an AI message.
 */
window.speakMessage = function (btnEl) {
    // If already speaking this message, stop
    if (btnEl.classList.contains('speaking')) {
        window.speechSynthesis.cancel();
        btnEl.classList.remove('speaking');
        return;
    }

    // Stop other speakers
    document.querySelectorAll('.btn-speak.speaking').forEach(b => b.classList.remove('speaking'));
    window.speechSynthesis.cancel();

    // Get the text content from the sibling markdown-body
    const msgContent = btnEl.closest('.msg-content');
    const mdBody = msgContent ? msgContent.querySelector('.markdown-body') : null;
    if (!mdBody) return;

    const text = mdBody.innerText || mdBody.textContent;
    btnEl.classList.add('speaking');

    speakText(text, () => {
        btnEl.classList.remove('speaking');
    });
};

/**
 * Auto-speaks the text if TTS is enabled (called after AI response is complete).
 */
function autoSpeak(text) {
    if (!state.ttsEnabled || !text) return;
    speakText(text);
}

// Pre-load voices (Chrome loads them asynchronously)
if (window.speechSynthesis) {
    window.speechSynthesis.getVoices();
    window.speechSynthesis.onvoiceschanged = () => window.speechSynthesis.getVoices();
}

/* ══════════════════════════════════════════════════════════════════════════════
   INIT
══════════════════════════════════════════════════════════════════════════════ */

async function init() {
    await pollStatus();
    await loadWorkspaces();
    await loadDocuments();
    await loadSessions();
    initVoiceInput();
    initVoiceOutput();
    state.pollInterval = setInterval(pollStatus, 4000);
    el.queryInput.focus();
}

init();


/* ══════════════════════════════════════════════════════════════════════════════
   🔬 LABORATORIO v4.0
══════════════════════════════════════════════════════════════════════════════ */


const labState = {
    experiments: [],
    currentFilter: 'all',
    currentExpId: null,
    isRunning: false,
    activeTab: 'experiments', // 'experiments' | 'agent'
};

const labEl = {
    modal: () => $('labModal'),
    prompt: () => $('labPrompt'),
    charCount: () => $('labCharCount'),
    btnRun: () => $('btnRunLab'),
    runStatus: () => $('labRunStatus'),
    expList: () => $('labExpList'),
    detail: () => $('labDetail'),
    detailMeta: () => $('labDetailMeta'),
    detailContent: () => $('labDetailContent'),
    btnApprove: () => $('btnLabApprove'),
    btnForce: () => $('btnLabApproveForce'),
    btnRollback: () => $('btnLabRollback'),
    btnReject: () => $('btnLabReject'),
    btnDelete: () => $('btnLabDelete'),
    statsBadge: () => $('labStatsBadge'),
    tabExp: () => $('labTabExperiments'),
    tabAgent: () => $('labTabAgent'),
};

// ── Open / Close ─────────────────────────────────────────────────────────────
$('btnLab')?.addEventListener('click', () => {
    if (!labEl.modal()) return;
    labEl.modal().hidden = false;
    labSwitchTab('experiments');
    loadLabExperiments();
    loadLabStats();
});

$('btnCloseLab')?.addEventListener('click', () => { if (labEl.modal()) labEl.modal().hidden = true; });
labEl.modal()?.addEventListener('click', (e) => {
    if (e.target === labEl.modal()) labEl.modal().hidden = true;
});

// ── Tabs ─────────────────────────────────────────────────────────────────────
document.querySelectorAll('.lab-tab').forEach(tab => {
    tab.addEventListener('click', () => labSwitchTab(tab.dataset.tab));
});

function labSwitchTab(tab) {
    labState.activeTab = tab;
    document.querySelectorAll('.lab-tab').forEach(t =>
        t.classList.toggle('active', t.dataset.tab === tab));
    labEl.tabExp().hidden = (tab !== 'experiments');
    labEl.tabAgent().hidden = (tab !== 'agent');
    if (tab === 'agent') loadAgentStatus();
}

// ── Char counter ─────────────────────────────────────────────────────────────
labEl.prompt().addEventListener('input', () => {
    const len = labEl.prompt().value.length;
    labEl.charCount().textContent = `${len} / 3000`;
    labEl.charCount().style.color = len > 2700 ? 'var(--warning)' : '';
});

// ── Filter chips ─────────────────────────────────────────────────────────────
document.querySelectorAll('.lab-chip').forEach(chip => {
    chip.addEventListener('click', () => {
        document.querySelectorAll('.lab-chip').forEach(c => c.classList.remove('active'));
        chip.classList.add('active');
        labState.currentFilter = chip.dataset.filter;
        renderLabList();
    });
});

// ── Run experiment ────────────────────────────────────────────────────────────
$('btnRunLab').addEventListener('click', runLabExperiment);
labEl.prompt().addEventListener('keydown', (e) => {
    if (e.key === 'Enter' && e.ctrlKey) runLabExperiment();
});

async function runLabExperiment() {
    const prompt = labEl.prompt().value.trim();
    if (!prompt || labState.isRunning) return;

    labState.isRunning = true;
    labEl.btnRun().disabled = true;

    const status = labEl.runStatus();
    status.className = 'lab-run-status';
    status.hidden = false;
    status.innerHTML = `<span class="spinner-mini"></span> Ejecutando — el LLM está procesando (incluye validación semántica)...`;

    try {
        const runRes = await apiFetch('/api/lab/run', {
            method: 'POST',
            body: JSON.stringify({ prompt }),
        });

        const jobId = runRes.job_id;
        labEl.prompt().value = '';
        labEl.charCount().textContent = '0 / 3000';
        await loadLabExperiments();

        let meta = null;
        while (true) {
            await new Promise(r => setTimeout(r, 2000));
            meta = await apiFetch(`/api/lab/experiments/${jobId}`);
            if (meta && meta.status !== 'running') break;

            status.innerHTML = `<span class="spinner-mini"></span> El agente está ejecutando el experimento...`;
            await loadLabExperiments();
        }

        const score = meta.confidence_score ?? '?';
        const scorePct = Math.round((score / 10) * 100);
        const scoreColor = score >= 7 ? '#10b981' : score >= 5 ? '#f59e0b' : '#ef4444';
        const isOk = meta.status === 'success' || meta.status === 'success_low';

        status.className = `lab-run-status ${isOk ? '' : 'error'}`;
        status.innerHTML = isOk
            ? `✅ <strong>${meta.id}</strong> — ${meta.char_count} chars · Score: <strong style="color:${scoreColor}">${score}/10</strong>`
            : `❌ Error: ${meta.error || 'Sin detalles'} · Score: ${score}/10`;

        await loadLabExperiments();
        await loadLabStats();
        if (meta.id) showLabDetail(meta.id);

    } catch (err) {
        status.className = 'lab-run-status error';
        status.innerHTML = `❌ Error: ${err.message}`;
    } finally {
        labState.isRunning = false;
        labEl.btnRun().disabled = false;
    }
}

// ── Load & render experiment list ─────────────────────────────────────────────
async function loadLabExperiments() {
    try {
        labState.experiments = await apiFetch('/api/lab/experiments?limit=80');
    } catch {
        labState.experiments = [];
    }
    renderLabList();
}

function renderLabList() {
    const list = labEl.expList();
    const filter = labState.currentFilter;
    const filtered = filter === 'all'
        ? labState.experiments
        : labState.experiments.filter(e => e.status === filter);

    if (!filtered.length) {
        list.innerHTML = `<div class="doc-empty">${filter === 'all'
            ? 'No hay experimentos aún. ¡Ejecuta el primero!'
            : `No hay experimentos con estado "${filter}".`
            }</div>`;
        return;
    }

    const statusLabel = {
        success: '✅ Exitoso',
        success_low: '⚠️ Baja confianza',
        error: '❌ Error',
        approved: '🌱 Aprobado',
        rejected: '🚫 Rechazado',
        rolled_back: '↩️ Revertido',
        running: '⏳ Corriendo',
    };

    list.innerHTML = filtered.map(exp => {
        const date = new Date(exp.created).toLocaleString('es', {
            day: '2-digit', month: '2-digit',
            hour: '2-digit', minute: '2-digit',
        });
        const isActive = exp.id === labState.currentExpId ? 'active' : '';
        const score = exp.confidence_score != null ? exp.confidence_score : null;
        const scoreHtml = score !== null
            ? `<span style="font-size:10px;color:${score >= 7 ? '#10b981' : score >= 5 ? '#f59e0b' : '#ef4444'}">${score}/10</span>`
            : '';
        return `
        <div class="lab-exp-item ${isActive}" data-id="${exp.id}" onclick="showLabDetail('${exp.id}')">
          <div class="lab-exp-header">
            <span class="lab-exp-badge ${exp.status}">${statusLabel[exp.status] || exp.status}</span>
            <span class="lab-exp-category">${exp.category || 'general'}</span>
            ${scoreHtml}
          </div>
          <div class="lab-exp-prompt" title="${escHtml(exp.prompt)}">${escHtml(exp.prompt)}</div>
          <div class="lab-exp-footer">
            <span class="lab-exp-date">${date}</span>
            <span class="lab-exp-meta">${exp.char_count ? exp.char_count + ' chars' : ''}</span>
          </div>
        </div>`;
    }).join('');
}

// ── Show detail ───────────────────────────────────────────────────────────────
async function showLabDetail(expId) {
    labState.currentExpId = expId;
    renderLabList();

    const detail = labEl.detail();
    const metaEl = labEl.detailMeta();
    const contentEl = labEl.detailContent();

    detail.hidden = false;
    metaEl.innerHTML = `<span class="spinner-mini"></span> Cargando...`;
    contentEl.innerHTML = '';

    try {
        const exp = await apiFetch(`/api/lab/experiments/${expId}`);

        const score = exp.confidence_score ?? null;
        const scoreColor = score == null ? '#888' : score >= 7 ? '#10b981' : score >= 5 ? '#f59e0b' : '#ef4444';
        const scorePct = score != null ? Math.round((score / 10) * 100) : 0;
        const hallBadge = exp.has_hallucination
            ? `<span style="color:#ef4444;font-size:11px">⚠️ Posible alucinación</span>`
            : `<span style="color:#10b981;font-size:11px">✅ Sin alucinación</span>`;

        const statusColors = {
            success: '#10b981', success_low: '#f59e0b', error: 'var(--danger)',
            approved: 'var(--primary-light)', rejected: 'var(--text-muted)',
            rolled_back: 'var(--text-muted)',
        };
        const statusEmoji = {
            success: '✅', success_low: '⚠️', error: '❌',
            approved: '🌱', rejected: '🚫', rolled_back: '↩️',
        };
        const sc = statusColors[exp.status] || '#fff';

        metaEl.innerHTML = `
          <div style="display:flex;gap:12px;flex-wrap:wrap;align-items:center">
            <span style="color:${sc};font-weight:600">${statusEmoji[exp.status] || ''} ${exp.status}</span>
            <span>📁 <strong>${exp.category}</strong></span>
            <span>🕐 ${new Date(exp.created).toLocaleString('es')}</span>
            ${exp.has_code ? '<span>🐍 Código Python</span>' : ''}
            ${exp.approved ? `<span style="color:var(--primary-light)">🌱 En brain_truth/${exp.workspace}</span>` : ''}
          </div>
          ${score !== null ? `
          <div class="confidence-bar" style="margin-top:8px">
            <span style="font-size:11px;color:var(--text-muted)">Confianza:</span>
            <div class="confidence-track">
              <div class="confidence-fill" style="width:${scorePct}%;background:${scoreColor}"></div>
            </div>
            <span style="font-size:12px;font-weight:600;color:${scoreColor}">${score}/10</span>
            ${hallBadge}
          </div>
          ${exp.validation_feedback ? `<div style="font-size:11px;color:var(--text-muted);margin-top:4px;font-style:italic">${escHtml(exp.validation_feedback)}</div>` : ''}
          ` : ''}
          <div style="margin-top:6px;color:var(--text-secondary);font-size:12px">"${escHtml(exp.prompt)}"</div>
        `;

        // Markdown render
        if (typeof marked !== 'undefined') {
            contentEl.innerHTML = marked.parse(exp.content || '');
        } else {
            contentEl.textContent = exp.content || '';
        }
        contentEl.querySelectorAll('pre code').forEach(b => hljs.highlightElement(b));

        // ── Action buttons ────────────────────────────────────────────────────
        const isApproved = exp.status === 'approved';
        const canApprove = (exp.status === 'success' || exp.status === 'success_low') && !exp.approved;
        const safeApprove = exp.safe_to_approve !== false;
        const showForce = canApprove && !safeApprove;
        const showRollback = isApproved;

        labEl.btnApprove().style.display = canApprove && safeApprove ? '' : 'none';
        labEl.btnForce().style.display = showForce ? '' : 'none';
        labEl.btnRollback().style.display = showRollback ? '' : 'none';

        labEl.btnApprove().onclick = () => labApprove(expId, exp.prompt, false);
        labEl.btnForce().onclick = () => labApprove(expId, exp.prompt, true);
        labEl.btnRollback().onclick = () => labRollback(expId);
        labEl.btnReject().onclick = () => labReject(expId);
        labEl.btnDelete().onclick = () => labDelete(expId);

    } catch (err) {
        metaEl.innerHTML = `❌ Error al cargar: ${err.message}`;
    }
}

// ── Actions ───────────────────────────────────────────────────────────────────
async function labApprove(expId, prompt, force = false) {
    const workspace = prompt?.toLowerCase().includes('código') || prompt?.toLowerCase().includes('python')
        ? 'lab_codigo'
        : 'lab_resultados';

    const msg = force
        ? `⚡ Aprobar FORZADAMENTE este experimento?\n\nEl score de confianza es bajo, pero lo añadirás a brain_truth/${workspace}/`
        : `¿Aprobar este experimento?\n\nSe copiará a brain_truth/${workspace}/ y el sistema lo indexará.`;

    if (!confirm(msg)) return;

    const btn = force ? labEl.btnForce() : labEl.btnApprove();
    btn.disabled = true;
    btn.textContent = '⏳ Aprobando...';

    try {
        const endpoint = force
            ? `/api/lab/experiments/${expId}/approve_force?workspace=${workspace}`
            : `/api/lab/experiments/${expId}/approve?workspace=${workspace}`;
        await apiFetch(endpoint, { method: 'POST' });
        showToast('success', '🌱', `Aprobado → brain_truth/${workspace}/`);
        await loadLabExperiments();
        await loadLabStats();
        await showLabDetail(expId);
        await loadDocuments();
    } catch (err) {
        showToast('error', '❌', `Error: ${err.message}`);
        btn.disabled = false;
        btn.textContent = force ? '⚡ Forzar aprobación' : '🌱 Aprobar';
    }
}

async function labRollback(expId) {
    if (!confirm('↩️ ¿Revertir esta aprobación?\n\nSe eliminará el archivo de brain_truth/ y el índice se actualizará.')) return;

    labEl.btnRollback().disabled = true;
    labEl.btnRollback().textContent = '⏳ Revirtiendo...';

    try {
        await apiFetch(`/api/lab/experiments/${expId}/rollback`, { method: 'POST' });
        showToast('info', '↩️', 'Aprobación revertida. Conocimiento eliminado de brain_truth.');
        await loadLabExperiments();
        await loadLabStats();
        await showLabDetail(expId);
        await loadDocuments();
    } catch (err) {
        showToast('error', '❌', err.message);
        labEl.btnRollback().disabled = false;
        labEl.btnRollback().textContent = '↩️ Revertir';
    }
}

async function labReject(expId) {
    if (!confirm('¿Rechazar este experimento?')) return;
    try {
        await apiFetch(`/api/lab/experiments/${expId}/reject`, { method: 'POST' });
        showToast('info', '🚫', 'Experimento rechazado.');
        await loadLabExperiments();
        await showLabDetail(expId);
    } catch (err) { showToast('error', '❌', err.message); }
}

async function labDelete(expId) {
    if (!confirm('¿Eliminar permanentemente? Esta acción no se puede deshacer.')) return;
    try {
        await apiFetch(`/api/lab/experiments/${expId}`, { method: 'DELETE' });
        showToast('info', '🗑', 'Experimento eliminado.');
        labState.currentExpId = null;
        labEl.detail().hidden = true;
        await loadLabExperiments();
        await loadLabStats();
    } catch (err) { showToast('error', '❌', err.message); }
}

// ── Stats badge ───────────────────────────────────────────────────────────────
async function loadLabStats() {
    try {
        const stats = await apiFetch('/api/lab/stats');
        labEl.statsBadge().textContent =
            `${stats.total} exp · ${stats.approved || 0} aprobados · avg ${stats.avg_score}/10`;
    } catch { /* best effort */ }
}

// ── Utility ───────────────────────────────────────────────────────────────────
function escHtml(str) {
    return (str || '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
}


/* ══════════════════════════════════════════════════════════════════════════════
   🤖 AGENTE AUTÓNOMO
══════════════════════════════════════════════════════════════════════════════ */

async function loadAgentStatus() {
    try {
        const st = await apiFetch('/api/lab/agent/status');
        const dot = $('agentStatusDot');
        const text = $('agentStatusText');
        const info = $('agentStatusInfo');
        const badge = $('agentProposalsBadge');

        dot.className = 'agent-status-indicator' + (st.running ? ' running' : '');
        text.textContent = st.running ? '🤖 Agente activo' : '⏸ Agente inactivo';
        info.innerHTML = `
          Intervalo: ${Math.round(st.interval_seconds / 60)} min ·
          Modo: ${st.autonomous ? '⚡ Autónomo' : '👤 Manual (propone, tú apruebas)'}
          ${st.last_run ? `<br>Último ciclo: ${new Date(st.last_run).toLocaleString('es')}` : ''}
          <br>Propuestas pendientes: <strong>${st.proposals_pending}</strong>
        `;
        $('btnAgentStart').style.display = st.running ? 'none' : '';
        $('btnAgentStop').style.display = st.running ? '' : 'none';

        if (st.proposals_pending > 0) {
            badge.textContent = st.proposals_pending;
            badge.hidden = false;
        } else {
            badge.hidden = true;
        }

        await loadAgentProposals();
    } catch (err) {
        $('agentStatusInfo').textContent = `Error: ${err.message}`;
    }
}

async function loadAgentProposals() {
    const list = $('agentProposalsList');
    try {
        const proposals = await apiFetch('/api/lab/agent/proposals');
        const pending = proposals.filter(p => p.status === 'pending');
        if (!pending.length) {
            list.innerHTML = '<div class="doc-empty">No hay propuestas pendientes. Haz clic en "Proponer ahora" para generar.</div>';
            return;
        }
        list.innerHTML = pending.map(p => `
          <div class="agent-proposal-card" id="prop-${p.id}">
            <div class="agent-proposal-title">${escHtml(p.titulo)}</div>
            <div class="agent-proposal-prompt">"${escHtml(p.prompt)}"</div>
            <div class="agent-proposal-meta">
              <div style="display:flex;gap:6px;align-items:center">
                <span class="agent-proposal-type">${p.tipo || 'general'}</span>
                <span style="font-size:10px;color:var(--text-muted)">${escHtml(p.razon)}</span>
              </div>
              <div class="agent-proposal-actions">
                <button class="btn-success btn-small" onclick="agentRunProposal('${p.id}')">▶ Ejecutar</button>
                <button class="btn-outline btn-small" onclick="agentDismiss('${p.id}')">✕ Descartar</button>
              </div>
            </div>
          </div>
        `).join('');
    } catch (err) {
        list.innerHTML = `<div class="doc-empty">Error: ${err.message}</div>`;
    }
}

$('btnAgentStart').addEventListener('click', async () => {
    try {
        await apiFetch('/api/lab/agent/start?interval=3600', { method: 'POST' });
        showToast('success', '🤖', 'Agente iniciado. Genera propuestas cada hora.');
        await loadAgentStatus();
    } catch (err) { showToast('error', '❌', err.message); }
});

$('btnAgentStop').addEventListener('click', async () => {
    try {
        await apiFetch('/api/lab/agent/stop', { method: 'POST' });
        showToast('info', '⏸', 'Agente detenido.');
        await loadAgentStatus();
    } catch (err) { showToast('error', '❌', err.message); }
});

$('btnAgentPropose').addEventListener('click', async () => {
    const btn = $('btnAgentPropose');
    btn.disabled = true;
    btn.textContent = '💡 Generando...';
    try {
        const res = await apiFetch('/api/lab/agent/propose_now', { method: 'POST' });
        showToast('success', '💡', `${res.proposals_added} propuestas nuevas generadas.`);
        await loadAgentStatus();
    } catch (err) {
        showToast('error', '❌', err.message);
    } finally {
        btn.disabled = false;
        btn.textContent = '💡 Proponer ahora';
    }
});

async function agentRunProposal(proposalId) {
    const card = $(`prop-${proposalId}`);
    if (card) card.style.opacity = '0.5';
    try {
        const meta = await apiFetch(`/api/lab/agent/proposals/${proposalId}/run`, { method: 'POST' });
        showToast('success', '🔬', `Experimento generado: ${meta.id} · Score: ${meta.confidence_score ?? '?'}/10`);
        labSwitchTab('experiments');
        await loadLabExperiments();
        await loadLabStats();
        if (meta.id) showLabDetail(meta.id);
    } catch (err) {
        showToast('error', '❌', err.message);
        if (card) card.style.opacity = '1';
    }
}

async function agentDismiss(proposalId) {
    try {
        await apiFetch(`/api/lab/agent/proposals/${proposalId}`, { method: 'DELETE' });
        const card = $(`prop-${proposalId}`);
        if (card) { card.style.transition = 'opacity .3s'; card.style.opacity = '0'; setTimeout(() => card.remove(), 300); }
        await loadAgentStatus();
    } catch (err) { showToast('error', '❌', err.message); }
}


/* ══════════════════════════════════════════════════════════════════════════════
   🕸️  GRAFO DE CONOCIMIENTO (D3.js v7)
══════════════════════════════════════════════════════════════════════════════ */

const graphState = {
    data: null,          // { nodes, links }
    simulation: null,
    threshold: 0.55,
    selectedNode: null,
};

// ── Open / Close ─────────────────────────────────────────────────────────────
$('btnGraph').addEventListener('click', () => {
    $('graphModal').hidden = false;
    loadAndRenderGraph();
});
$('btnCloseGraph').addEventListener('click', () => { $('graphModal').hidden = true; });
$('graphModal').addEventListener('click', (e) => {
    if (e.target === $('graphModal')) $('graphModal').hidden = true;
});

$('btnRefreshGraph').addEventListener('click', loadAndRenderGraph);

// Threshold slider
$('graphThreshold').addEventListener('input', function () {
    $('graphThresholdVal').textContent = this.value;
    graphState.threshold = parseFloat(this.value);
    if (graphState.data) renderGraph(graphState.data);
});

// ── Load data ────────────────────────────────────────────────────────────────
async function loadAndRenderGraph() {
    const badge = $('graphStatsBadge');
    badge.textContent = 'Cargando...';
    $('graphEmpty').hidden = false;
    $('graphEmpty').textContent = 'Calculando similitudes...';
    $('graphSidebar').hidden = true;

    const container = $('graphSvgContainer');
    const existingSvg = container.querySelector('svg');
    if (existingSvg) existingSvg.remove();

    try {
        const threshold = graphState.threshold;
        const data = await apiFetch(`/api/knowledge/graph?threshold=${threshold}&max_edges=5`);
        graphState.data = data;

        badge.textContent = `${data.nodes?.length || 0} nodos · ${data.links?.length || 0} conexiones`;
        $('graphEmpty').hidden = true;

        if (!data.nodes || data.nodes.length === 0) {
            $('graphEmpty').hidden = false;
            $('graphEmpty').textContent = 'No hay suficientes documentos indexados para mostrar el grafo.';
            return;
        }
        renderGraph(data);
    } catch (err) {
        $('graphEmpty').hidden = false;
        $('graphEmpty').textContent = `Error: ${err.message}`;
        badge.textContent = 'Error';
    }
}

// ── D3 render ─────────────────────────────────────────────────────────────────
function renderGraph(data) {
    if (typeof d3 === 'undefined') {
        $('graphEmpty').hidden = false;
        $('graphEmpty').textContent = 'D3.js no cargado. Comprueba la conexión a internet.';
        return;
    }

    const container = $('graphSvgContainer');

    // Remove previous SVG + simulation
    const prev = container.querySelector('svg');
    if (prev) prev.remove();
    if (graphState.simulation) { graphState.simulation.stop(); graphState.simulation = null; }

    const W = container.clientWidth || 800;
    const H = container.clientHeight || 500;

    // Apply threshold filter
    const threshold = graphState.threshold;
    const filteredLinks = (data.links || []).filter(l => l.value >= threshold);
    const linkedNodeIds = new Set(filteredLinks.flatMap(l => [l.source, l.target,
    ...(typeof l.source === 'object' ? [l.source.id] : []),
    ...(typeof l.target === 'object' ? [l.target.id] : []),
    ]));
    const nodes = (data.nodes || []).map(n => ({ ...n }));
    const links = filteredLinks.map(l => ({ ...l }));

    // SVG setup
    const svg = d3.select(container).append('svg')
        .attr('width', W).attr('height', H);

    // Defs: arrowhead marker
    svg.append('defs').append('marker')
        .attr('id', 'arrow').attr('viewBox', '0 -5 10 10')
        .attr('refX', 20).attr('markerWidth', 6).attr('markerHeight', 6)
        .attr('orient', 'auto')
        .append('path').attr('d', 'M0,-5L10,0L0,5').attr('fill', '#555');

    const g = svg.append('g');

    // Zoom
    svg.call(d3.zoom()
        .scaleExtent([0.2, 4])
        .on('zoom', (event) => g.attr('transform', event.transform))
    );

    // Color scheme
    const workspaceColor = d3.scaleOrdinal()
        .range(['#6366f1', '#10b981', '#f59e0b', '#ec4899', '#14b8a6', '#8b5cf6', '#f97316']);

    function nodeColor(n) {
        if (n.workspace === 'lab_codigo' || n.workspace === 'lab_resultados') return '#10b981';
        if (!n.indexed) return '#f59e0b';
        return workspaceColor(n.workspace || 'default');
    }

    function nodeRadius(n) {
        const base = n.size ? Math.min(6 + Math.sqrt(n.size) * 0.5, 18) : 8;
        return base;
    }

    // Force simulation
    const simulation = d3.forceSimulation(nodes)
        .force('link', d3.forceLink(links).id(d => d.id).distance(d => 80 + (1 - d.value) * 60))
        .force('charge', d3.forceManyBody().strength(-120))
        .force('center', d3.forceCenter(W / 2, H / 2))
        .force('collision', d3.forceCollide().radius(d => nodeRadius(d) + 4));

    graphState.simulation = simulation;

    // Links
    const link = g.append('g').selectAll('line').data(links).join('line')
        .attr('class', 'graph-link')
        .attr('stroke-width', d => Math.max(1, d.value * 4));

    // Nodes
    const node = g.append('g').selectAll('g').data(nodes).join('g')
        .attr('class', 'graph-node')
        .call(d3.drag()
            .on('start', (event, d) => {
                if (!event.active) simulation.alphaTarget(0.3).restart();
                d.fx = d.x; d.fy = d.y;
            })
            .on('drag', (event, d) => { d.fx = event.x; d.fy = event.y; })
            .on('end', (event, d) => {
                if (!event.active) simulation.alphaTarget(0);
                d.fx = null; d.fy = null;
            })
        )
        .on('click', (event, d) => {
            event.stopPropagation();
            graphState.selectedNode = d.id;
            node.classed('selected', n => n.id === d.id);
            showGraphSidebar(d, data);
        });

    node.append('circle')
        .attr('r', d => nodeRadius(d))
        .attr('fill', d => nodeColor(d));

    node.append('text')
        .attr('dy', d => nodeRadius(d) + 12)
        .text(d => {
            const parts = d.id.split('/');
            const fname = parts[parts.length - 1];
            return fname.length > 20 ? fname.slice(0, 18) + '…' : fname;
        });

    // Tooltip
    const tooltip = document.createElement('div');
    tooltip.className = 'graph-tooltip';
    document.body.appendChild(tooltip);

    node
        .on('mouseenter', (event, d) => {
            tooltip.innerHTML = `
              <strong>${d.id.split('/').pop()}</strong><br>
              Workspace: ${d.workspace || '?'}<br>
              ${d.size ? `Tamaño: ${d.size} KB<br>` : ''}
              ${d.indexed ? '✅ Indexado' : '⚠️ Sin indexar'}
            `;
            tooltip.classList.add('visible');
        })
        .on('mousemove', (event) => {
            tooltip.style.left = (event.clientX + 14) + 'px';
            tooltip.style.top = (event.clientY - 8) + 'px';
        })
        .on('mouseleave', () => tooltip.classList.remove('visible'));

    // Simulation tick
    simulation.on('tick', () => {
        link
            .attr('x1', d => d.source.x).attr('y1', d => d.source.y)
            .attr('x2', d => d.target.x).attr('y2', d => d.target.y);
        node.attr('transform', d => `translate(${d.x},${d.y})`);
    });

    // Clean up tooltip when modal closes
    $('btnCloseGraph').addEventListener('click', () => {
        tooltip.remove();
    }, { once: true });

    // Click on background → deselect
    svg.on('click', () => {
        graphState.selectedNode = null;
        node.classed('selected', false);
        $('graphSidebar').hidden = true;
    });
}

// ── Sidebar detail ────────────────────────────────────────────────────────────
function showGraphSidebar(nodeData, graphData) {
    const sidebar = $('graphSidebar');
    sidebar.hidden = false;
    $('graphNodeTitle').textContent = nodeData.id.split('/').pop();

    const sizeKb = nodeData.size || 0;
    $('graphNodeMeta').innerHTML = `
      <strong>Workspace:</strong> ${nodeData.workspace || '?'}<br>
      <strong>Ruta:</strong> ${nodeData.id}<br>
      ${sizeKb ? `<strong>Tamaño:</strong> ${sizeKb} KB<br>` : ''}
      <strong>Estado:</strong> ${nodeData.indexed ? '✅ Indexado' : '⚠️ No indexado'}
    `;

    // Find related nodes from links
    const related = (graphData.links || [])
        .filter(l => {
            const sid = typeof l.source === 'object' ? l.source.id : l.source;
            const tid = typeof l.target === 'object' ? l.target.id : l.target;
            return sid === nodeData.id || tid === nodeData.id;
        })
        .map(l => {
            const sid = typeof l.source === 'object' ? l.source.id : l.source;
            const tid = typeof l.target === 'object' ? l.target.id : l.target;
            const otherId = sid === nodeData.id ? tid : sid;
            return { id: otherId, score: l.value };
        })
        .sort((a, b) => b.score - a.score)
        .slice(0, 8);

    const linksEl = $('graphNodeLinks');
    linksEl.innerHTML = related.length
        ? related.map(r => `
            <div class="graph-related-item">
              <span>${r.id.split('/').pop()}</span>
              <span style="color:#a78bfa;font-size:10px">${(r.score * 100).toFixed(0)}%</span>
            </div>
          `).join('')
        : '<div class="doc-empty">Sin conexiones visibles con el umbral actual.</div>';
}


