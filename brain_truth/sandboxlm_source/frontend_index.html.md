# Archivo: frontend\index.html

`html
<!DOCTYPE html>
<html lang="es">

<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>SandboxLM — Memoria de IA Local</title>
  <meta name="description"
    content="Sistema de conocimiento local con IA. Interroga tus documentos sin enviar datos a la nube." />
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link
    href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap"
    rel="stylesheet" />
  <script src="https://cdn.jsdelivr.net/npm/marked/marked.min.js"></script>
  <link rel="stylesheet"
    href="https://cdnjs.cloudflare.com/ajax/libs/highlight.js/11.9.0/styles/atom-one-dark.min.css" />
  <script src="https://cdnjs.cloudflare.com/ajax/libs/highlight.js/11.9.0/highlight.min.js"></script>
  <script src="https://d3js.org/d3.v7.min.js"></script>
  <link rel="stylesheet" href="style.css" />
</head>

<body>

  <!-- ═══ TOP BAR ═══════════════════════════════════════════════════════════ -->
  <header class="topbar" id="topbar">
    <div class="topbar-left">
      <div class="logo">
        <span class="logo-icon">🧠</span>
        <span class="logo-text">Mini <strong>NotebookLM</strong></span>
        <span class="logo-badge">v4.0</span>
      </div>
    </div>

    <div class="topbar-center">
      <div class="status-pill" id="statusPill">
        <span class="status-dot" id="statusDot"></span>
        <span id="statusText">Conectando...</span>
      </div>
    </div>

    <div class="topbar-right">
      <div class="model-selector-wrap">
        <span class="model-label">Modelo:</span>
        <select id="modelSelect" class="model-select" title="Cambiar modelo de IA">
          <option value="">Cargando...</option>
        </select>
      </div>
      <!-- Lab button -->
      <button id="btnLab" class="btn-icon btn-lab-glow" title="Laboratorio de experimentos">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
          <path
            d="M9 3H5a2 2 0 00-2 2v4m6-6h10a2 2 0 012 2v4M9 3v18m0 0h10a2 2 0 002-2V9M9 21H5a2 2 0 01-2-2V9m0 0h18" />
        </svg>
      </button>
      <!-- Knowledge Graph button -->
      <button id="btnGraph" class="btn-icon btn-graph-glow" title="Grafo de conocimiento">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
          <circle cx="12" cy="5" r="2" />
          <circle cx="5" cy="19" r="2" />
          <circle cx="19" cy="19" r="2" />
          <line x1="12" y1="7" x2="5" y2="17" />
          <line x1="12" y1="7" x2="19" y2="17" />
          <line x1="7" y1="19" x2="17" y2="19" />
        </svg>
      </button>
      <!-- Stats button -->
      <button id="btnStats" class="btn-icon" title="Estadísticas del knowledge base">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
          <path
            d="M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z" />
        </svg>
      </button>
      <!-- New session -->
      <button id="btnNewSession" class="btn-icon" title="Nueva sesión de chat">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
          <path d="M12 5v14M5 12h14" />
        </svg>
      </button>
    </div>
  </header>

  <!-- ═══ MAIN LAYOUT ════════════════════════════════════════════════════════ -->
  <div class="layout">

    <!-- ─── LEFT SIDEBAR ─────────────────────────────────────────────────── -->
    <aside class="sidebar" id="sidebar">

      <!-- WORKSPACE SELECTOR -->
      <section class="sidebar-section">
        <h3 class="sidebar-title">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" class="section-icon">
            <path
              d="M19 11H5m14 0a2 2 0 012 2v6a2 2 0 01-2 2H5a2 2 0 01-2-2v-6a2 2 0 012-2m14 0V9a2 2 0 00-2-2M5 11V9a2 2 0 012-2m0 0V5a2 2 0 012-2h6a2 2 0 012 2v2M7 7h10" />
          </svg>
          Workspace
        </h3>
        <select id="workspaceSelect" class="model-select" style="width:100%;font-size:12px;padding:7px 10px;">
          <option value="all">🌐 Todos los workspaces</option>
        </select>
      </section>

      <!-- ADD DOCUMENT -->
      <section class="sidebar-section">
        <h3 class="sidebar-title">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" class="section-icon">
            <path d="M12 5v14M5 12h14" />
          </svg>
          Añadir Conocimiento
        </h3>

        <div class="drop-zone" id="dropZone">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" class="drop-icon">
            <path d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1M16 12l-4-4m0 0l-4 4m4-4v12" />
          </svg>
          <span class="drop-text">Arrastra un archivo aquí</span>
          <span class="drop-sub">PDF · TXT · MD · DOCX</span>
          <input type="file" id="fileInput" accept=".pdf,.txt,.md,.docx" hidden />
          <button class="btn-outline btn-small" id="btnBrowse">Explorar archivo</button>
        </div>

        <div class="url-input-wrap">
          <input type="url" id="urlInput" class="text-input" placeholder="https://es.wikipedia.org/wiki/..." />
          <button class="btn-primary btn-small" id="btnAddUrl">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" style="width:14px">
              <path
                d="M13.828 10.172a4 4 0 00-5.656 0l-4 4a4 4 0 105.656 5.656l1.102-1.101m-.758-4.899a4 4 0 005.656 0l4-4a4 4 0 00-5.656-5.656l-1.1 1.1" />
            </svg>
            URL
          </button>
        </div>

        <div class="upload-status" id="uploadStatus" hidden>
          <div class="progress-bar-wrap">
            <div class="progress-bar-fill" id="uploadFill"></div>
          </div>
          <span id="uploadMsg">Procesando...</span>
        </div>
      </section>

      <!-- INDEXING STATUS -->
      <section class="sidebar-section" id="indexingSection" hidden>
        <h3 class="sidebar-title">
          <span class="spinner-mini"></span>
          Indexando en background
        </h3>
        <div class="indexing-info">
          <span id="indexingCurrent" class="indexing-file">—</span>
          <div class="progress-bar-wrap" style="height:3px;margin:4px 0">
            <div class="progress-bar-fill" id="indexingFill" style="width:0%"></div>
          </div>
          <span id="indexingCounter" class="indexing-count">0 / 0</span>
        </div>
      </section>

      <!-- DOCUMENTS -->
      <section class="sidebar-section sidebar-section--grow">
        <h3 class="sidebar-title">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" class="section-icon">
            <path
              d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
          </svg>
          Documentos
          <span class="badge" id="docCount">0</span>
        </h3>
        <input type="search" id="docSearch" class="text-input text-input--small" placeholder="Filtrar documentos..." />
        <div class="doc-list" id="docList">
          <div class="doc-empty">Cargando documentos...</div>
        </div>
      </section>

      <!-- SESSIONS -->
      <section class="sidebar-section">
        <h3 class="sidebar-title">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" class="section-icon">
            <path
              d="M8 12h.01M12 12h.01M16 12h.01M21 12c0 4.418-4.03 8-9 8a9.863 9.863 0 01-4.255-.949L3 20l1.395-3.72C3.512 15.042 3 13.574 3 12c0-4.418 4.03-8 9-8s9 3.582 9 8z" />
          </svg>
          Sesiones
        </h3>
        <div class="session-list" id="sessionList">
          <div class="doc-empty">Sin sesiones previas.</div>
        </div>
      </section>

    </aside>

    <!-- ─── CHAT AREA ─────────────────────────────────────────────────────── -->
    <main class="chat-area">

      <!-- Welcome -->
      <div class="welcome" id="welcome">
        <div class="welcome-icon">🧠</div>
        <h1 class="welcome-title">SandboxLM</h1>
        <p class="welcome-sub">Tu base de conocimiento personal — 100% local y privada.</p>
        <div class="welcome-chips">
          <button class="chip" data-q="¿Qué documentos tengo en mi base de conocimiento?">📚 ¿Qué documentos
            tengo?</button>
          <button class="chip" data-q="Resume los temas principales de mis documentos">📝 Resume mis documentos</button>
          <button class="chip" data-q="¿Qué es RAG y cómo funciona?">🔍 ¿Qué es RAG?</button>
          <button class="chip" data-q="Dame un dato interesante de mis documentos">💡 Dato interesante</button>
        </div>
      </div>

      <!-- Messages -->
      <div class="messages" id="messages" hidden></div>

      <!-- Sources bar -->
      <div class="sources-bar" id="sourcesBar" hidden>
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" style="width:14px;flex-shrink:0">
          <path
            d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
        </svg>
        <span class="sources-label">Fuentes:</span>
        <div class="sources-chips" id="sourcesChips"></div>
        <div style="margin-left:auto;display:flex;gap:6px">
          <button class="btn-text" id="btnExport" title="Exportar esta conversación como Markdown">⬇ Exportar
            chat</button>
        </div>
      </div>

      <!-- Input -->
      <div class="input-area">
        <div class="workspace-indicator" id="workspaceIndicator" hidden>
          🗂️ Buscando en workspace: <strong id="wsBadgeText">—</strong>
          <button class="btn-text" id="btnClearWorkspace">(limpiar)</button>
        </div>
        <div class="input-wrap">
          <textarea id="queryInput" class="query-input"
            placeholder="Escribe tu pregunta... (Enter para enviar, Shift+Enter para nueva línea)" rows="1"></textarea>
          <button class="btn-send" id="btnSend" title="Enviar">
            <svg viewBox="0 0 24 24" fill="currentColor">
              <path d="M2.01 21L23 12 2.01 3 2 10l15 2-15 2z" />
            </svg>
          </button>
        </div>
        <div class="input-meta">
          <span id="sessionBadge" class="session-badge">Sesión: nueva</span>
          <button class="btn-text" id="btnClearChat">Limpiar chat</button>
        </div>
      </div>

    </main>
  </div>

  <!-- ═══ TOAST ═══════════════════════════════════════════════════════════════ -->
  <div class="toast-container" id="toastContainer"></div>

  <!-- ═══ STATS MODAL ══════════════════════════════════════════════════════════ -->
  <div class="modal-overlay" id="statsModal" hidden>
    <div class="modal modal--wide">
      <div class="modal-header">
        <h2 class="modal-title">📊 Estadísticas del Knowledge Base</h2>
        <button class="btn-icon" id="btnCloseStats">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <path d="M6 18L18 6M6 6l12 12" />
          </svg>
        </button>
      </div>
      <div class="modal-body" id="statsBody">
        <div class="doc-empty">Cargando estadísticas...</div>
      </div>
    </div>
  </div>

  <!-- ═══ QUIZ MODAL ═══════════════════════════════════════════════════════════ -->
  <div class="modal-overlay" id="quizModal" hidden>
    <div class="modal">
      <div class="modal-header">
        <h2 class="modal-title">🎓 Quiz de Repaso</h2>
        <button class="btn-icon" id="btnCloseQuiz">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <path d="M6 18L18 6M6 6l12 12" />
          </svg>
        </button>
      </div>
      <div class="modal-body">
        <div id="quizContent" class="markdown-body"></div>
      </div>
    </div>
  </div>

  <!-- ═══ SUMMARY MODAL ════════════════════════════════════════════════════════ -->
  <div class="modal-overlay" id="summaryModal" hidden>
    <div class="modal">
      <div class="modal-header">
        <h2 class="modal-title" id="summaryTitle">📝 Resumen</h2>
        <button class="btn-icon" id="btnCloseSummary">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <path d="M6 18L18 6M6 6l12 12" />
          </svg>
        </button>
      </div>
      <div class="modal-body">
        <div id="summaryContent" class="markdown-body"></div>
      </div>
    </div>
  </div>




  <!-- ═══ LAB MODAL ════════════════════════════════════════════════════════════ -->
  <div class="modal-overlay" id="labModal" hidden>
    <div class="modal modal--lab">
      <div class="modal-header">
        <h2 class="modal-title">🔬 Laboratorio de Experimentos</h2>
        <div style="display:flex;align-items:center;gap:8px">
          <span id="labStatsBadge" class="lab-stats-badge">— experimentos</span>
          <!-- Lab tabs -->
          <div class="lab-tabs">
            <button class="lab-tab active" data-tab="experiments">🧪 Experimentos</button>
            <button class="lab-tab" data-tab="agent">🤖 Agente <span id="agentProposalsBadge"
                class="lab-proposals-badge" hidden>0</span></button>
          </div>
          <button class="btn-icon" id="btnCloseLab">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
              <path d="M6 18L18 6M6 6l12 12" />
            </svg>
          </button>
        </div>
      </div>

      <!-- TAB: Experimentos -->
      <div class="lab-layout" id="labTabExperiments">

        <!-- LEFT: New experiment + list -->
        <div class="lab-left">

          <!-- Run new experiment -->
          <div class="lab-run-section">
            <label class="lab-section-label">🧪 Nueva tarea / experimento</label>
            <textarea id="labPrompt" class="lab-textarea"
              placeholder="Escribe cualquier tarea o experimento...&#10;&#10;Ejemplos:&#10;• Crea una función Python para ordenar una lista por frecuencia&#10;• Explica la teoría de la relatividad con un ejemplo práctico&#10;• Analiza las ventajas y desventajas de RAG vs fine-tuning"
              rows="5" maxlength="3000"></textarea>
            <div class="lab-run-footer">
              <span id="labCharCount" class="lab-char-count">0 / 3000</span>
              <button id="btnRunLab" class="btn-primary">
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" style="width:14px">
                  <path d="M5 3l14 9-14 9V3z" />
                </svg>
                Ejecutar experimento
              </button>
            </div>
            <div id="labRunStatus" class="lab-run-status" hidden></div>
          </div>

          <!-- Filter bar -->
          <div class="lab-filter-bar">
            <span class="lab-section-label">📋 Experimentos guardados</span>
            <div class="lab-filter-chips">
              <button class="lab-chip active" data-filter="all">Todos</button>
              <button class="lab-chip" data-filter="success">✅ Exitosos</button>
              <button class="lab-chip" data-filter="success_low">⚠️ Baja confianza</button>
              <button class="lab-chip" data-filter="error">❌ Errores</button>
              <button class="lab-chip" data-filter="approved">🌱 Aprobados</button>
              <button class="lab-chip" data-filter="rolled_back">↩️ Revertidos</button>
            </div>
          </div>

          <!-- Experiment list -->
          <div id="labExpList" class="lab-exp-list">
            <div class="doc-empty">Cargando experimentos...</div>
          </div>

        </div>

        <!-- RIGHT: Experiment detail -->
        <div class="lab-right" id="labDetail" hidden>
          <div class="lab-detail-header">
            <div class="lab-detail-meta" id="labDetailMeta"></div>
            <div class="lab-detail-actions">
              <button id="btnLabApprove" class="btn-success btn-small"
                title="Copiar a brain_truth y expandir el conocimiento">
                🌱 Aprobar
              </button>
              <button id="btnLabApproveForce" class="btn-outline btn-small"
                title="Aprobar aunque el score sea bajo (forzado)" style="display:none">
                ⚡ Forzar aprobación
              </button>
              <button id="btnLabRollback" class="btn-outline btn-small"
                title="Revertir aprobación y eliminar de brain_truth" style="display:none">
                ↩️ Revertir
              </button>
              <button id="btnLabReject" class="btn-outline btn-small">❌ Rechazar</button>
              <button id="btnLabDelete" class="btn-danger btn-small">🗑 Eliminar</button>
            </div>
          </div>
          <div id="labDetailContent" class="lab-detail-content markdown-body"></div>
        </div>

      </div>

      <!-- TAB: Agente Autónomo -->
      <div class="lab-layout lab-agent-layout" id="labTabAgent" hidden>
        <div class="lab-agent-panel">

          <!-- Agent status card -->
          <div class="agent-status-card" id="agentStatusCard">
            <div class="agent-status-header">
              <div class="agent-status-indicator" id="agentStatusDot"></div>
              <span id="agentStatusText">Verificando estado...</span>
            </div>
            <div class="agent-status-info" id="agentStatusInfo"></div>
            <div class="agent-status-actions">
              <button id="btnAgentStart" class="btn-success btn-small">▶ Iniciar agente</button>
              <button id="btnAgentStop" class="btn-danger btn-small">⏹ Detener</button>
              <button id="btnAgentPropose" class="btn-outline btn-small">💡 Proponer ahora</button>
            </div>
          </div>

          <!-- Proposals list -->
          <div class="agent-proposals-section">
            <div class="lab-section-label" style="padding:0 0 10px">💡 Propuestas pendientes</div>
            <div id="agentProposalsList" class="agent-proposals-list">
              <div class="doc-empty">El agente no ha generado propuestas aún.</div>
            </div>
          </div>

        </div>
      </div>

    </div>
  </div>

  <!-- ═══ KNOWLEDGE GRAPH MODAL ═══════════════════════════════════════════════ -->
  <div class="modal-overlay" id="graphModal" hidden>
    <div class="modal modal--graph">
      <div class="modal-header">
        <h2 class="modal-title">🕸️ Grafo de Conocimiento</h2>
        <div style="display:flex;align-items:center;gap:10px">
          <span id="graphStatsBadge" class="graph-stats-badge">Cargando...</span>
          <div class="graph-controls">
            <label class="graph-ctrl-label">Umbral similitud:
              <input type="range" id="graphThreshold" min="0.3" max="0.9" step="0.05" value="0.55" style="width:90px">
              <span id="graphThresholdVal">0.55</span>
            </label>
          </div>
          <button id="btnRefreshGraph" class="btn-outline btn-small">↺ Actualizar</button>
          <button class="btn-icon" id="btnCloseGraph">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
              <path d="M6 18L18 6M6 6l12 12" />
            </svg>
          </button>
        </div>
      </div>
      <div class="graph-body">
        <div id="graphSvgContainer" class="graph-svg-container">
          <div class="doc-empty" id="graphEmpty">Cargando grafo...</div>
        </div>
        <!-- Node detail sidebar -->
        <div class="graph-sidebar" id="graphSidebar" hidden>
          <div class="graph-sidebar-title" id="graphNodeTitle">—</div>
          <div class="graph-sidebar-meta" id="graphNodeMeta"></div>
          <div class="graph-sidebar-links">
            <div class="lab-section-label">Documentos relacionados</div>
            <div id="graphNodeLinks"></div>
          </div>
        </div>
      </div>
      <div class="graph-legend">
        <span class="graph-legend-item"><span class="graph-dot" style="background:#6366f1"></span> Workspace</span>
        <span class="graph-legend-item"><span class="graph-dot" style="background:#10b981"></span> Lab aprobado</span>
        <span class="graph-legend-item"><span class="graph-dot" style="background:#f59e0b"></span> Sin indexar</span>
        <span class="graph-legend-item">↔ Grosor = similitud</span>
      </div>
    </div>
  </div>

  <script src="app.js"></script>
</body>

</html>
`
