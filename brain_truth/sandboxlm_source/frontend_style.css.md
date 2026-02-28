# Archivo: frontend\style.css

`css
/* ============================================================
   MINI NOTEBOOKLM v2.0 — DESIGN SYSTEM
   Dark glassmorphism · Indigo/Cyan accents · Inter font
   ============================================================ */

/* ── Reset & tokens ─────────────────────────────────────────── */
*,
*::before,
*::after {
  box-sizing: border-box;
  margin: 0;
  padding: 0;
}

:root {
  /* Colors */
  --bg-base: #080c18;
  --bg-surface: #0f1629;
  --bg-elevated: #161d35;
  --bg-hover: #1c2440;
  --bg-active: #1e2847;

  --border: rgba(99, 102, 241, 0.18);
  --border-strong: rgba(99, 102, 241, 0.35);

  --primary: #6366f1;
  --primary-light: #818cf8;
  --primary-dark: #4f46e5;
  --secondary: #06b6d4;
  --secondary-light: #22d3ee;
  --success: #10b981;
  --warning: #f59e0b;
  --danger: #ef4444;

  --text-primary: #e2e8f0;
  --text-secondary: #94a3b8;
  --text-muted: #64748b;
  --text-code: #a5f3fc;

  /* Glow effects */
  --glow-primary: 0 0 20px rgba(99, 102, 241, 0.25);
  --glow-secondary: 0 0 20px rgba(6, 182, 212, 0.25);

  /* Layout */
  --topbar-h: 60px;
  --sidebar-w: 320px;
  --radius-sm: 6px;
  --radius-md: 10px;
  --radius-lg: 16px;
  --radius-xl: 24px;

  /* Transitions */
  --t-fast: 0.12s ease;
  --t-mid: 0.22s ease;
  --t-slow: 0.4s cubic-bezier(0.4, 0, 0.2, 1);
}

/* ── Base ─────────────────────────────────────────────────── */
html {
  height: 100%;
  scroll-behavior: smooth;
}

body {
  height: 100%;
  font-family: 'Inter', sans-serif;
  background: var(--bg-base);
  color: var(--text-primary);
  overflow: hidden;
  line-height: 1.6;
  -webkit-font-smoothing: antialiased;
}

/* Subtle dark grid background */
body::before {
  content: '';
  position: fixed;
  inset: 0;
  background:
    radial-gradient(ellipse 80% 50% at 20% 10%, rgba(99, 102, 241, 0.06) 0%, transparent 60%),
    radial-gradient(ellipse 60% 40% at 80% 90%, rgba(6, 182, 212, 0.05) 0%, transparent 60%),
    repeating-linear-gradient(0deg, transparent, transparent 39px, rgba(255, 255, 255, 0.015) 40px),
    repeating-linear-gradient(90deg, transparent, transparent 39px, rgba(255, 255, 255, 0.015) 40px);
  pointer-events: none;
  z-index: 0;
}

/* ── Top Bar ──────────────────────────────────────────────── */
.topbar {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  height: var(--topbar-h);
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 20px;
  background: rgba(8, 12, 24, 0.85);
  backdrop-filter: blur(20px);
  border-bottom: 1px solid var(--border);
  z-index: 100;
}

.topbar-left,
.topbar-right {
  display: flex;
  align-items: center;
  gap: 12px;
}

.topbar-center {
  display: flex;
  align-items: center;
}

.logo {
  display: flex;
  align-items: center;
  gap: 8px;
  user-select: none;
}

.logo-icon {
  font-size: 22px;
}

.logo-text {
  font-size: 16px;
  font-weight: 400;
  color: var(--text-secondary);
  letter-spacing: -0.01em;
}

.logo-text strong {
  color: var(--text-primary);
  font-weight: 700;
}

.logo-badge {
  font-size: 10px;
  font-weight: 600;
  background: linear-gradient(135deg, var(--primary), var(--secondary));
  color: #fff;
  padding: 2px 7px;
  border-radius: 20px;
  letter-spacing: 0.05em;
}

.status-pill {
  display: flex;
  align-items: center;
  gap: 7px;
  padding: 5px 14px;
  border-radius: 20px;
  background: var(--bg-elevated);
  border: 1px solid var(--border);
  font-size: 12px;
  color: var(--text-secondary);
}

.status-dot {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: var(--text-muted);
  transition: background var(--t-mid), box-shadow var(--t-mid);
}

.status-dot.online {
  background: var(--success);
  box-shadow: 0 0 8px var(--success);
}

.status-dot.offline {
  background: var(--danger);
  box-shadow: 0 0 8px var(--danger);
}

.model-selector-wrap {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 12px;
  color: var(--text-muted);
}

.model-select {
  background: var(--bg-elevated);
  border: 1px solid var(--border);
  color: var(--text-secondary);
  font-family: inherit;
  font-size: 12px;
  padding: 4px 10px;
  border-radius: var(--radius-sm);
  cursor: pointer;
  outline: none;
  transition: border-color var(--t-fast);
}

.model-select:hover {
  border-color: var(--primary);
}

.model-select option {
  background: var(--bg-elevated);
}

/* ── Layout ───────────────────────────────────────────────── */
.layout {
  position: fixed;
  top: var(--topbar-h);
  left: 0;
  right: 0;
  bottom: 0;
  display: flex;
  z-index: 1;
}

/* ── Sidebar ──────────────────────────────────────────────── */
.sidebar {
  width: var(--sidebar-w);
  flex-shrink: 0;
  display: flex;
  flex-direction: column;
  gap: 0;
  overflow-y: auto;
  background: var(--bg-surface);
  border-right: 1px solid var(--border);
  padding: 16px 12px;
  scrollbar-width: thin;
  scrollbar-color: var(--bg-hover) transparent;
}

.sidebar::-webkit-scrollbar {
  width: 4px;
}

.sidebar::-webkit-scrollbar-thumb {
  background: var(--bg-hover);
  border-radius: 2px;
}

.sidebar-section {
  padding: 12px 0;
  border-bottom: 1px solid var(--border);
}

.sidebar-section:last-child {
  border-bottom: none;
}

.sidebar-section--grow {
  flex: 1;
}

.sidebar-title {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 11px;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.08em;
  color: var(--text-muted);
  margin-bottom: 10px;
}

.section-icon {
  width: 14px;
  height: 14px;
}

/* Drop zone */
.drop-zone {
  border: 1.5px dashed var(--border-strong);
  border-radius: var(--radius-md);
  padding: 18px 12px;
  text-align: center;
  cursor: pointer;
  transition: all var(--t-mid);
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 6px;
  margin-bottom: 10px;
}

.drop-zone:hover,
.drop-zone.drag-over {
  border-color: var(--primary);
  background: rgba(99, 102, 241, 0.06);
  box-shadow: var(--glow-primary);
}

.drop-icon {
  width: 28px;
  height: 28px;
  color: var(--text-muted);
}

.drop-text {
  font-size: 13px;
  font-weight: 500;
  color: var(--text-secondary);
}

.drop-sub {
  font-size: 11px;
  color: var(--text-muted);
}

/* URL input */
.url-input-wrap {
  display: flex;
  gap: 6px;
  margin-bottom: 8px;
}

/* Text inputs */
.text-input {
  width: 100%;
  background: var(--bg-elevated);
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  color: var(--text-primary);
  font-family: inherit;
  font-size: 12px;
  padding: 7px 10px;
  outline: none;
  transition: border-color var(--t-fast), box-shadow var(--t-fast);
  flex: 1;
}

.text-input::placeholder {
  color: var(--text-muted);
}

.text-input:focus {
  border-color: var(--primary);
  box-shadow: 0 0 0 3px rgba(99, 102, 241, 0.15);
}

.text-input--small {
  font-size: 12px;
  padding: 6px 10px;
}

/* Upload status */
.upload-status {
  display: flex;
  flex-direction: column;
  gap: 5px;
  font-size: 11px;
  color: var(--text-muted);
  padding: 8px 0;
}

.progress-bar-wrap {
  height: 3px;
  background: var(--bg-hover);
  border-radius: 2px;
  overflow: hidden;
}

.progress-bar-fill {
  height: 100%;
  background: linear-gradient(90deg, var(--primary), var(--secondary));
  border-radius: 2px;
  transition: width 0.3s ease;
  width: 0%;
}

.progress-bar-fill.indeterminate {
  width: 40%;
  animation: indeterminate 1.4s infinite ease-in-out;
}

@keyframes indeterminate {
  0% {
    margin-left: -40%;
  }

  100% {
    margin-left: 140%;
  }
}

/* Indexing */
.indexing-info {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.indexing-file {
  font-size: 10px;
  color: var(--secondary);
  font-family: 'JetBrains Mono', monospace;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.indexing-count {
  font-size: 10px;
  color: var(--text-muted);
  text-align: right;
}

#indexingSection .progress-bar-wrap {
  height: 3px;
  margin: 2px 0;
}

/* Doc list */
.doc-search-wrap {
  margin-bottom: 8px;
}

.doc-list {
  display: flex;
  flex-direction: column;
  gap: 3px;
  max-height: 260px;
  overflow-y: auto;
  scrollbar-width: thin;
  scrollbar-color: var(--bg-hover) transparent;
}

.doc-empty {
  text-align: center;
  color: var(--text-muted);
  font-size: 12px;
  padding: 20px 0;
}

.doc-item {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 7px 8px;
  border-radius: var(--radius-sm);
  cursor: pointer;
  transition: background var(--t-fast);
  border: 1px solid transparent;
}

.doc-item:hover {
  background: var(--bg-hover);
  border-color: var(--border);
}

.doc-dot {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  flex-shrink: 0;
}

.doc-dot.indexed {
  background: var(--success);
}

.doc-dot.pending {
  background: var(--warning);
  animation: pulse 1.5s infinite;
}

.doc-dot.unindexed {
  background: var(--text-muted);
}

.doc-name {
  font-size: 11px;
  color: var(--text-secondary);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  flex: 1;
}

.doc-meta {
  font-size: 10px;
  color: var(--text-muted);
  flex-shrink: 0;
}

.doc-actions {
  display: none;
  gap: 4px;
}

.doc-item:hover .doc-actions {
  display: flex;
}

.doc-action-btn {
  background: none;
  border: none;
  color: var(--text-muted);
  cursor: pointer;
  font-size: 10px;
  padding: 2px 5px;
  border-radius: 4px;
  transition: all var(--t-fast);
}

.doc-action-btn:hover {
  color: var(--primary);
  background: rgba(99, 102, 241, 0.1);
}

/* Session list */
.session-list {
  display: flex;
  flex-direction: column;
  gap: 3px;
  max-height: 150px;
  overflow-y: auto;
}

.session-item {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 6px 8px;
  border-radius: var(--radius-sm);
  cursor: pointer;
  border: 1px solid transparent;
  transition: all var(--t-fast);
}

.session-item:hover {
  background: var(--bg-hover);
  border-color: var(--border);
}

.session-item.active {
  background: rgba(99, 102, 241, 0.1);
  border-color: var(--primary);
}

.session-preview {
  font-size: 11px;
  color: var(--text-secondary);
  flex: 1;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.session-count {
  font-size: 10px;
  color: var(--text-muted);
  flex-shrink: 0;
}

.session-delete {
  background: none;
  border: none;
  color: var(--text-muted);
  cursor: pointer;
  opacity: 0;
  padding: 2px;
  border-radius: 3px;
  transition: all var(--t-fast);
  font-size: 12px;
  line-height: 1;
}

.session-item:hover .session-delete {
  opacity: 1;
}

.session-delete:hover {
  color: var(--danger);
  background: rgba(239, 68, 68, 0.1);
}

/* ── Chat area ───────────────────────────────────────────── */
.chat-area {
  flex: 1;
  display: flex;
  flex-direction: column;
  overflow: hidden;
  position: relative;
}

/* Welcome screen */
.welcome {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 40px 20px;
  text-align: center;
  animation: fadeIn 0.5s ease;
}

.welcome-icon {
  font-size: 56px;
  margin-bottom: 16px;
  filter: drop-shadow(0 0 30px rgba(99, 102, 241, 0.4));
  animation: float 3s ease-in-out infinite;
}

@keyframes float {

  0%,
  100% {
    transform: translateY(0);
  }

  50% {
    transform: translateY(-8px);
  }
}

.welcome-title {
  font-size: 28px;
  font-weight: 700;
  background: linear-gradient(135deg, var(--primary-light), var(--secondary));
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  background-clip: text;
  margin-bottom: 8px;
  letter-spacing: -0.03em;
}

.welcome-sub {
  font-size: 15px;
  color: var(--text-muted);
  margin-bottom: 32px;
  max-width: 400px;
}

.welcome-chips {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  justify-content: center;
  max-width: 520px;
}

.chip {
  background: var(--bg-elevated);
  border: 1px solid var(--border-strong);
  color: var(--text-secondary);
  font-family: inherit;
  font-size: 13px;
  padding: 8px 16px;
  border-radius: 20px;
  cursor: pointer;
  transition: all var(--t-mid);
}

.chip:hover {
  background: rgba(99, 102, 241, 0.12);
  border-color: var(--primary);
  color: var(--primary-light);
  transform: translateY(-1px);
  box-shadow: var(--glow-primary);
}

/* Messages */
.messages {
  flex: 1;
  overflow-y: auto;
  padding: 24px 28px 16px;
  display: flex;
  flex-direction: column;
  gap: 0;
  scrollbar-width: thin;
  scrollbar-color: var(--bg-hover) transparent;
}

.messages::-webkit-scrollbar {
  width: 5px;
}

.messages::-webkit-scrollbar-thumb {
  background: var(--bg-hover);
  border-radius: 3px;
}

.message {
  display: flex;
  gap: 14px;
  padding: 18px 0;
  border-bottom: 1px solid rgba(255, 255, 255, 0.04);
  animation: fadeInUp 0.25s ease;
}

.message:last-child {
  border-bottom: none;
}

@keyframes fadeInUp {
  from {
    opacity: 0;
    transform: translateY(10px);
  }

  to {
    opacity: 1;
    transform: translateY(0);
  }
}

@keyframes fadeIn {
  from {
    opacity: 0;
  }

  to {
    opacity: 1;
  }
}

.msg-avatar {
  width: 36px;
  height: 36px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 16px;
  flex-shrink: 0;
  margin-top: 2px;
}

.msg-avatar.user {
  background: linear-gradient(135deg, var(--primary-dark), var(--primary));
}

.msg-avatar.ai {
  background: linear-gradient(135deg, #0ea5e9, var(--secondary));
}

.msg-content {
  flex: 1;
  min-width: 0;
}

.msg-author {
  font-size: 12px;
  font-weight: 600;
  color: var(--text-muted);
  text-transform: uppercase;
  letter-spacing: 0.06em;
  margin-bottom: 6px;
}

/* Markdown body */
.markdown-body {
  font-size: 14px;
  line-height: 1.75;
  color: var(--text-primary);
}

.markdown-body h1,
.markdown-body h2,
.markdown-body h3 {
  margin: 1em 0 0.5em;
  color: var(--primary-light);
  font-weight: 600;
  line-height: 1.3;
}

.markdown-body h1 {
  font-size: 1.4em;
  border-bottom: 1px solid var(--border);
  padding-bottom: 0.3em;
}

.markdown-body h2 {
  font-size: 1.2em;
}

.markdown-body h3 {
  font-size: 1.05em;
}

.markdown-body p {
  margin: 0.6em 0;
}

.markdown-body ul,
.markdown-body ol {
  margin: 0.6em 0;
  padding-left: 1.5em;
}

.markdown-body li {
  margin: 0.25em 0;
}

.markdown-body code {
  font-family: 'JetBrains Mono', monospace;
  font-size: 12px;
  color: var(--text-code);
  background: rgba(6, 182, 212, 0.08);
  border: 1px solid rgba(6, 182, 212, 0.15);
  padding: 1px 6px;
  border-radius: 4px;
}

.markdown-body pre {
  background: #0d1117;
  border: 1px solid var(--border);
  border-radius: var(--radius-md);
  padding: 14px;
  overflow-x: auto;
  margin: 0.8em 0;
}

.markdown-body pre code {
  color: inherit;
  background: none;
  border: none;
  padding: 0;
  font-size: 13px;
}

.markdown-body blockquote {
  border-left: 3px solid var(--primary);
  padding-left: 14px;
  color: var(--text-secondary);
  margin: 0.8em 0;
  font-style: italic;
}

.markdown-body strong {
  color: var(--text-primary);
  font-weight: 600;
}

.markdown-body em {
  color: var(--secondary-light);
}

.markdown-body table {
  width: 100%;
  border-collapse: collapse;
  margin: 0.8em 0;
  font-size: 13px;
}

.markdown-body th,
.markdown-body td {
  border: 1px solid var(--border);
  padding: 8px 12px;
  text-align: left;
}

.markdown-body th {
  background: var(--bg-elevated);
  color: var(--primary-light);
  font-weight: 600;
}

.markdown-body td {
  background: rgba(255, 255, 255, 0.01);
}

.markdown-body tr:hover td {
  background: rgba(99, 102, 241, 0.04);
}

.markdown-body a {
  color: var(--secondary);
  text-decoration: none;
}

.markdown-body a:hover {
  text-decoration: underline;
}

.markdown-body hr {
  border: none;
  border-top: 1px solid var(--border);
  margin: 1em 0;
}

/* User message bubble */
.message.user-msg .msg-content {
  background: rgba(99, 102, 241, 0.06);
  border: 1px solid rgba(99, 102, 241, 0.15);
  border-radius: var(--radius-md);
  padding: 12px 16px;
}

/* Typing indicator */
.typing-indicator {
  display: flex;
  gap: 14px;
  padding: 18px 28px;
  animation: fadeIn 0.2s ease;
}

.typing-dots {
  display: flex;
  align-items: center;
  gap: 5px;
  padding: 14px 18px;
  background: var(--bg-elevated);
  border: 1px solid var(--border);
  border-radius: var(--radius-md);
  margin-top: 2px;
}

.typing-dot {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: var(--primary);
  animation: bounce 1.2s infinite ease-in-out;
}

.typing-dot:nth-child(2) {
  animation-delay: 0.2s;
}

.typing-dot:nth-child(3) {
  animation-delay: 0.4s;
}

@keyframes bounce {

  0%,
  60%,
  100% {
    transform: translateY(0);
    opacity: 0.5;
  }

  30% {
    transform: translateY(-7px);
    opacity: 1;
  }
}

/* Sources bar */
.sources-bar {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 28px;
  background: rgba(6, 182, 212, 0.04);
  border-top: 1px solid rgba(6, 182, 212, 0.12);
  font-size: 12px;
  color: var(--text-muted);
  flex-wrap: wrap;
  animation: fadeIn 0.2s ease;
}

.sources-label {
  font-weight: 500;
  white-space: nowrap;
  cursor: pointer;
  user-select: none;
  display: flex;
  align-items: center;
  gap: 4px;
}

.sources-label:hover {
  color: var(--text-secondary);
}

.sources-chips {
  display: flex;
  flex-wrap: wrap;
  gap: 5px;
}

.source-chip {
  background: rgba(6, 182, 212, 0.08);
  border: 1px solid rgba(6, 182, 212, 0.2);
  color: var(--secondary);
  font-size: 11px;
  padding: 2px 9px;
  border-radius: 12px;
  font-family: 'JetBrains Mono', monospace;
  white-space: nowrap;
  max-width: 200px;
  overflow: hidden;
  text-overflow: ellipsis;
  cursor: default;
}

/* Input area */
.input-area {
  padding: 14px 20px;
  background: rgba(8, 12, 24, 0.7);
  backdrop-filter: blur(16px);
  border-top: 1px solid var(--border);
}

.input-wrap {
  display: flex;
  gap: 10px;
  align-items: flex-end;
  background: var(--bg-elevated);
  border: 1px solid var(--border);
  border-radius: var(--radius-lg);
  padding: 10px 12px;
  transition: border-color var(--t-fast), box-shadow var(--t-fast);
}

.input-wrap:focus-within {
  border-color: var(--primary);
  box-shadow: 0 0 0 3px rgba(99, 102, 241, 0.12);
}

.query-input {
  flex: 1;
  background: none;
  border: none;
  outline: none;
  color: var(--text-primary);
  font-family: inherit;
  font-size: 14px;
  line-height: 1.5;
  resize: none;
  max-height: 180px;
  overflow-y: auto;
}

.query-input::placeholder {
  color: var(--text-muted);
}

.input-meta {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-top: 6px;
  padding: 0 2px;
}

.session-badge {
  font-size: 11px;
  color: var(--text-muted);
  font-family: 'JetBrains Mono', monospace;
}

/* ── Buttons ──────────────────────────────────────────────── */
.btn-send {
  width: 36px;
  height: 36px;
  border-radius: 50%;
  background: linear-gradient(135deg, var(--primary-dark), var(--primary));
  border: none;
  color: white;
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  flex-shrink: 0;
  transition: transform var(--t-fast), box-shadow var(--t-fast);
  box-shadow: 0 0 12px rgba(99, 102, 241, 0.3);
}

.btn-send svg {
  width: 18px;
  height: 18px;
}

.btn-send:hover {
  transform: scale(1.08);
  box-shadow: 0 0 20px rgba(99, 102, 241, 0.55);
}

.btn-send:disabled {
  opacity: 0.4;
  cursor: not-allowed;
  transform: none;
}

.btn-primary {
  background: linear-gradient(135deg, var(--primary-dark), var(--primary));
  border: none;
  color: white;
  font-family: inherit;
  font-size: 12px;
  font-weight: 500;
  padding: 7px 13px;
  border-radius: var(--radius-sm);
  cursor: pointer;
  display: flex;
  align-items: center;
  gap: 5px;
  white-space: nowrap;
  transition: all var(--t-fast);
}

.btn-primary:hover {
  opacity: 0.9;
  transform: translateY(-1px);
}

.btn-outline {
  background: transparent;
  border: 1px solid var(--border-strong);
  color: var(--text-secondary);
  font-family: inherit;
  font-size: 12px;
  padding: 6px 12px;
  border-radius: var(--radius-sm);
  cursor: pointer;
  transition: all var(--t-fast);
}

.btn-outline:hover {
  border-color: var(--primary);
  color: var(--primary-light);
}

.btn-small {
  padding: 5px 10px;
  font-size: 11px;
}

.btn-text {
  background: none;
  border: none;
  color: var(--text-muted);
  font-family: inherit;
  font-size: 11px;
  cursor: pointer;
  transition: color var(--t-fast);
}

.btn-text:hover {
  color: var(--primary-light);
}

.btn-icon {
  background: none;
  border: 1px solid var(--border);
  color: var(--text-secondary);
  width: 32px;
  height: 32px;
  border-radius: var(--radius-sm);
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  transition: all var(--t-fast);
}

.btn-icon svg {
  width: 16px;
  height: 16px;
}

.btn-icon:hover {
  border-color: var(--primary);
  color: var(--primary-light);
  background: rgba(99, 102, 241, 0.08);
}

/* Badge */
.badge {
  background: var(--bg-hover);
  border: 1px solid var(--border);
  color: var(--text-muted);
  font-size: 10px;
  font-weight: 600;
  padding: 1px 6px;
  border-radius: 10px;
  margin-left: auto;
  font-variant-numeric: tabular-nums;
}

/* ── Toast notifications ──────────────────────────────────── */
.toast-container {
  position: fixed;
  bottom: 24px;
  right: 24px;
  display: flex;
  flex-direction: column;
  gap: 8px;
  z-index: 999;
}

.toast {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 12px 18px;
  border-radius: var(--radius-md);
  background: var(--bg-elevated);
  border: 1px solid var(--border);
  font-size: 13px;
  color: var(--text-secondary);
  box-shadow: 0 8px 30px rgba(0, 0, 0, 0.4);
  animation: slideInRight 0.25s ease, fadeOut 0.3s ease 2.7s forwards;
  max-width: 320px;
}

.toast.success {
  border-color: rgba(16, 185, 129, 0.4);
}

.toast.error {
  border-color: rgba(239, 68, 68, 0.4);
}

.toast.info {
  border-color: rgba(99, 102, 241, 0.4);
}

.toast-icon {
  font-size: 16px;
  flex-shrink: 0;
}

@keyframes slideInRight {
  from {
    transform: translateX(50px);
    opacity: 0;
  }

  to {
    transform: translateX(0);
    opacity: 1;
  }
}

@keyframes fadeOut {
  to {
    opacity: 0;
    transform: translateY(10px);
  }
}

/* ── Modal ────────────────────────────────────────────────── */
.modal-overlay {
  position: fixed;
  inset: 0;
  background: rgba(0, 0, 0, 0.7);
  backdrop-filter: blur(8px);
  z-index: 200;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 20px;
  animation: fadeIn 0.2s ease;
}

.modal-overlay[hidden] {
  display: none;
}

.modal {
  background: var(--bg-surface);
  border: 1px solid var(--border-strong);
  border-radius: var(--radius-xl);
  width: 100%;
  max-width: 680px;
  max-height: 85vh;
  display: flex;
  flex-direction: column;
  box-shadow: 0 25px 60px rgba(0, 0, 0, 0.5), var(--glow-primary);
  animation: scaleIn 0.25s cubic-bezier(0.34, 1.56, 0.64, 1);
}

@keyframes scaleIn {
  from {
    transform: scale(0.92);
    opacity: 0;
  }

  to {
    transform: scale(1);
    opacity: 1;
  }
}

.modal-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 20px 24px;
  border-bottom: 1px solid var(--border);
}

.modal-title {
  font-size: 18px;
  font-weight: 600;
}

.modal-body {
  padding: 24px;
  overflow-y: auto;
  flex: 1;
}

/* ── Animations ───────────────────────────────────────────── */
@keyframes pulse {

  0%,
  100% {
    opacity: 1;
  }

  50% {
    opacity: 0.4;
  }
}

.spinner-mini {
  display: inline-block;
  width: 12px;
  height: 12px;
  border: 2px solid var(--border);
  border-top-color: var(--secondary);
  border-radius: 50%;
  animation: spin 0.7s linear infinite;
}

@keyframes spin {
  to {
    transform: rotate(360deg);
  }
}

/* ── Scrollbar ────────────────────────────────────────────── */
::-webkit-scrollbar {
  width: 5px;
  height: 5px;
}

::-webkit-scrollbar-track {
  background: transparent;
}

::-webkit-scrollbar-thumb {
  background: var(--bg-hover);
  border-radius: 3px;
}

::-webkit-scrollbar-thumb:hover {
  background: var(--bg-active);
}

/* ── Workspace indicator ──────────────────────────────────── */
.workspace-indicator {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 11px;
  color: var(--secondary);
  background: rgba(6, 182, 212, 0.07);
  border: 1px solid rgba(6, 182, 212, 0.18);
  border-radius: var(--radius-sm);
  padding: 5px 12px;
  margin-bottom: 8px;
  animation: fadeIn 0.2s ease;
}

.workspace-indicator strong {
  font-weight: 600;
}

/* ── Stats modal ──────────────────────────────────────────── */
.modal--wide {
  max-width: 760px;
}

.stats-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(130px, 1fr));
  gap: 12px;
  margin-bottom: 24px;
}

.stat-card {
  background: var(--bg-elevated);
  border: 1px solid var(--border);
  border-radius: var(--radius-md);
  padding: 14px 16px;
  text-align: center;
  transition: border-color var(--t-fast), box-shadow var(--t-fast);
}

.stat-card:hover {
  border-color: var(--primary);
  box-shadow: var(--glow-primary);
}

.stat-value {
  font-size: 24px;
  font-weight: 700;
  background: linear-gradient(135deg, var(--primary-light), var(--secondary));
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  background-clip: text;
  display: block;
  font-variant-numeric: tabular-nums;
  line-height: 1.2;
}

.stat-label {
  font-size: 10px;
  color: var(--text-muted);
  text-transform: uppercase;
  letter-spacing: 0.06em;
  margin-top: 4px;
  display: block;
}

/* Workspace breakdown */
.stats-section-title {
  font-size: 11px;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.08em;
  color: var(--text-muted);
  margin-bottom: 12px;
}

.ws-row {
  display: grid;
  grid-template-columns: 1fr 52px 52px 100px;
  align-items: center;
  gap: 10px;
  padding: 8px 0;
  border-bottom: 1px solid rgba(255, 255, 255, 0.04);
  font-size: 12px;
}

.ws-row:last-child {
  border-bottom: none;
}

.ws-name {
  color: var(--text-secondary);
  font-family: 'JetBrains Mono', monospace;
  font-size: 11px;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.ws-total {
  color: var(--text-muted);
  text-align: right;
  font-variant-numeric: tabular-nums;
}

.ws-indexed {
  color: var(--success);
  text-align: right;
  font-variant-numeric: tabular-nums;
}

.ws-bar-wrap {
  height: 5px;
  background: var(--bg-hover);
  border-radius: 3px;
  overflow: hidden;
}

.ws-bar-fill {
  height: 100%;
  background: linear-gradient(90deg, var(--primary), var(--secondary));
  border-radius: 3px;
  transition: width 0.6s ease;
}

/* ── Tier badge ───────────────────────────────────────────── */
.tier-badge {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  font-size: 10px;
  font-weight: 500;
  padding: 3px 9px;
  border-radius: 12px;
  margin-top: 10px;
  letter-spacing: 0.04em;
  border: 1px solid;
  opacity: 0.75;
}

.tier-badge span {
  font-family: 'JetBrains Mono', monospace;
}

.tier-local {
  color: var(--primary-light);
  border-color: rgba(99, 102, 241, 0.3);
  background: rgba(99, 102, 241, 0.08);
}

.tier-llm {
  color: var(--secondary);
  border-color: rgba(6, 182, 212, 0.3);
  background: rgba(6, 182, 212, 0.08);
}

.tier-web {
  color: #f59e0b;
  border-color: rgba(245, 158, 11, 0.3);
  background: rgba(245, 158, 11, 0.08);
}

/* ══════════════════════════════════════════════════════
   🔬  LABORATORIO
   ══════════════════════════════════════════════════════ */

/* Lab button glow */
.btn-lab-glow {
  color: #10b981 !important;
  border-color: rgba(16, 185, 129, 0.35) !important;
  position: relative;
}

.btn-lab-glow::after {
  content: '';
  position: absolute;
  inset: -1px;
  border-radius: inherit;
  box-shadow: 0 0 10px rgba(16, 185, 129, 0.3);
  pointer-events: none;
  transition: box-shadow var(--t-mid);
}

.btn-lab-glow:hover::after {
  box-shadow: 0 0 20px rgba(16, 185, 129, 0.55);
}

.btn-lab-glow:hover {
  background: rgba(16, 185, 129, 0.12) !important;
}

/* Lab Modal — full-screen two-column layout */
.modal--lab {
  width: min(1100px, 96vw);
  max-height: 90vh;
  display: flex;
  flex-direction: column;
}

.lab-layout {
  display: grid;
  grid-template-columns: 380px 1fr;
  gap: 0;
  flex: 1;
  overflow: hidden;
  border-top: 1px solid var(--border);
}

/* LEFT column */
.lab-left {
  display: flex;
  flex-direction: column;
  gap: 0;
  overflow-y: auto;
  border-right: 1px solid var(--border);
  scrollbar-width: thin;
  scrollbar-color: var(--bg-hover) transparent;
}

/* Run section */
.lab-run-section {
  padding: 16px;
  border-bottom: 1px solid var(--border);
  background: rgba(16, 185, 129, 0.03);
}

.lab-section-label {
  display: block;
  font-size: 11px;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.07em;
  color: var(--text-muted);
  margin-bottom: 10px;
}

.lab-textarea {
  width: 100%;
  background: var(--bg-elevated);
  border: 1px solid var(--border);
  border-radius: var(--radius-md);
  color: var(--text-primary);
  font-family: inherit;
  font-size: 13px;
  line-height: 1.6;
  padding: 10px 12px;
  resize: vertical;
  outline: none;
  transition: border-color var(--t-fast), box-shadow var(--t-fast);
}

.lab-textarea:focus {
  border-color: #10b981;
  box-shadow: 0 0 0 3px rgba(16, 185, 129, 0.15);
}

.lab-textarea::placeholder {
  color: var(--text-muted);
  font-size: 12px;
}

.lab-run-footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-top: 8px;
}

.lab-char-count {
  font-size: 11px;
  color: var(--text-muted);
}

.lab-run-status {
  margin-top: 10px;
  padding: 8px 12px;
  border-radius: var(--radius-sm);
  font-size: 12px;
  background: rgba(16, 185, 129, 0.08);
  border: 1px solid rgba(16, 185, 129, 0.2);
  color: #10b981;
  display: flex;
  align-items: center;
  gap: 8px;
}

.lab-run-status.error {
  background: rgba(239, 68, 68, 0.08);
  border-color: rgba(239, 68, 68, 0.25);
  color: var(--danger);
}

/* Filter bar */
.lab-filter-bar {
  padding: 12px 16px 8px;
  border-bottom: 1px solid var(--border);
}

.lab-filter-chips {
  display: flex;
  flex-wrap: wrap;
  gap: 5px;
  margin-top: 6px;
}

.lab-chip {
  background: var(--bg-elevated);
  border: 1px solid var(--border);
  color: var(--text-muted);
  font-family: inherit;
  font-size: 10px;
  font-weight: 500;
  padding: 3px 10px;
  border-radius: 20px;
  cursor: pointer;
  transition: all var(--t-fast);
}

.lab-chip:hover,
.lab-chip.active {
  background: rgba(16, 185, 129, 0.12);
  border-color: #10b981;
  color: #10b981;
}

/* Experiment list */
.lab-exp-list {
  flex: 1;
  overflow-y: auto;
  padding: 8px;
  display: flex;
  flex-direction: column;
  gap: 4px;
  scrollbar-width: thin;
  scrollbar-color: var(--bg-hover) transparent;
}

.lab-exp-item {
  padding: 10px 12px;
  border-radius: var(--radius-md);
  border: 1px solid transparent;
  cursor: pointer;
  transition: all var(--t-fast);
  background: var(--bg-elevated);
}

.lab-exp-item:hover {
  border-color: var(--border-strong);
  background: var(--bg-hover);
}

.lab-exp-item.active {
  border-color: #10b981;
  background: rgba(16, 185, 129, 0.07);
}

.lab-exp-header {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 4px;
}

.lab-exp-badge {
  font-size: 10px;
  font-weight: 600;
  padding: 2px 7px;
  border-radius: 20px;
  flex-shrink: 0;
}

.lab-exp-badge.success {
  background: rgba(16, 185, 129, .15);
  color: #10b981;
  border: 1px solid rgba(16, 185, 129, .3);
}

.lab-exp-badge.error {
  background: rgba(239, 68, 68, .15);
  color: var(--danger);
  border: 1px solid rgba(239, 68, 68, .3);
}

.lab-exp-badge.approved {
  background: rgba(99, 102, 241, .15);
  color: var(--primary-light);
  border: 1px solid rgba(99, 102, 241, .3);
}

.lab-exp-badge.rejected {
  background: rgba(100, 116, 139, .1);
  color: var(--text-muted);
  border: 1px solid rgba(100, 116, 139, .2);
}

.lab-exp-badge.running {
  background: rgba(245, 158, 11, .15);
  color: var(--warning);
  border: 1px solid rgba(245, 158, 11, .3);
}

.lab-exp-category {
  font-size: 10px;
  color: var(--text-muted);
  background: var(--bg-hover);
  padding: 1px 6px;
  border-radius: 20px;
}

.lab-exp-prompt {
  font-size: 12px;
  color: var(--text-secondary);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  line-height: 1.4;
}

.lab-exp-footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-top: 5px;
}

.lab-exp-date {
  font-size: 10px;
  color: var(--text-muted);
}

.lab-exp-meta {
  font-size: 10px;
  color: var(--text-muted);
}

/* RIGHT column — detail panel */
.lab-right {
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.lab-detail-header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  padding: 14px 18px;
  border-bottom: 1px solid var(--border);
  gap: 12px;
  flex-shrink: 0;
}

.lab-detail-meta {
  flex: 1;
  font-size: 12px;
  color: var(--text-muted);
  line-height: 1.6;
}

.lab-detail-actions {
  display: flex;
  gap: 6px;
  flex-shrink: 0;
  flex-wrap: wrap;
}

.lab-detail-content {
  flex: 1;
  overflow-y: auto;
  padding: 18px 22px;
  scrollbar-width: thin;
  scrollbar-color: var(--bg-hover) transparent;
  font-size: 13.5px;
}

/* Lab stats badge in modal header */
.lab-stats-badge {
  font-size: 11px;
  color: #10b981;
  background: rgba(16, 185, 129, 0.1);
  border: 1px solid rgba(16, 185, 129, 0.25);
  padding: 3px 10px;
  border-radius: 20px;
}

/* Button variants */
.btn-success {
  background: linear-gradient(135deg, #059669, #10b981);
  color: #fff;
  border: none;
  border-radius: var(--radius-sm);
  font-family: inherit;
  font-weight: 600;
  cursor: pointer;
  padding: 7px 14px;
  transition: all var(--t-fast);
  font-size: 12px;
  display: inline-flex;
  align-items: center;
  gap: 5px;
}

.btn-success:hover {
  opacity: 0.88;
  transform: translateY(-1px);
  box-shadow: 0 4px 16px rgba(16, 185, 129, 0.35);
}

.btn-danger {
  background: rgba(239, 68, 68, 0.12);
  color: var(--danger);
  border: 1px solid rgba(239, 68, 68, 0.3);
  border-radius: var(--radius-sm);
  font-family: inherit;
  font-weight: 500;
  cursor: pointer;
  padding: 6px 12px;
  transition: all var(--t-fast);
  font-size: 12px;
}

.btn-danger:hover {
  background: rgba(239, 68, 68, 0.2);
}

/* ══════════════════════════════════════════════════════
   🔬 LAB TABS
   ══════════════════════════════════════════════════════ */

.lab-tabs {
  display: flex;
  gap: 4px;
  background: var(--bg-elevated);
  padding: 3px;
  border-radius: var(--radius-sm);
  border: 1px solid var(--border);
}

.lab-tab {
  background: transparent;
  border: none;
  color: var(--text-muted);
  font-family: inherit;
  font-size: 11px;
  font-weight: 500;
  padding: 5px 12px;
  border-radius: calc(var(--radius-sm) - 2px);
  cursor: pointer;
  transition: all var(--t-fast);
  display: flex;
  align-items: center;
  gap: 5px;
  white-space: nowrap;
}

.lab-tab:hover {
  background: var(--bg-hover);
  color: var(--text-primary);
}

.lab-tab.active {
  background: rgba(16, 185, 129, .15);
  color: #10b981;
  font-weight: 600;
}

.lab-proposals-badge {
  background: #f59e0b;
  color: #000;
  font-size: 9px;
  font-weight: 700;
  min-width: 16px;
  height: 16px;
  border-radius: 10px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  padding: 0 4px;
}

/* Extra status badges */
.lab-exp-badge.success_low {
  background: rgba(245, 158, 11, .15);
  color: var(--warning);
  border: 1px solid rgba(245, 158, 11, .3);
}

.lab-exp-badge.rolled_back {
  background: rgba(100, 116, 139, .12);
  color: var(--text-muted);
  border: 1px solid rgba(100, 116, 139, .2);
}

/* Confidence score bar in experiment detail */
.confidence-bar {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-top: 4px;
}

.confidence-track {
  flex: 1;
  height: 5px;
  background: var(--bg-hover);
  border-radius: 10px;
  overflow: hidden;
  max-width: 120px;
}

.confidence-fill {
  height: 100%;
  border-radius: 10px;
  transition: width .4s ease;
}

/* ══════════════════════════════════════════════════════
   🤖 AGENTE AUTÓNOMO
   ══════════════════════════════════════════════════════ */

.lab-agent-layout {
  display: block !important;
  overflow-y: auto;
}

.lab-agent-panel {
  max-width: 680px;
  margin: 0 auto;
  padding: 24px;
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.agent-status-card {
  background: var(--bg-elevated);
  border: 1px solid var(--border);
  border-radius: var(--radius-md);
  padding: 18px 20px;
}

.agent-status-header {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 10px;
  font-weight: 600;
  font-size: 14px;
}

.agent-status-indicator {
  width: 10px;
  height: 10px;
  border-radius: 50%;
  background: var(--text-muted);
  flex-shrink: 0;
  transition: background .3s;
}

.agent-status-indicator.running {
  background: #10b981;
  box-shadow: 0 0 8px rgba(16, 185, 129, .5);
  animation: pulse-dot 2s infinite;
}

@keyframes pulse-dot {

  0%,
  100% {
    box-shadow: 0 0 6px rgba(16, 185, 129, .4);
  }

  50% {
    box-shadow: 0 0 14px rgba(16, 185, 129, .8);
  }
}

.agent-status-info {
  font-size: 12px;
  color: var(--text-muted);
  line-height: 1.7;
  margin-bottom: 14px;
}

.agent-status-actions {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
}

.agent-proposals-section {
  flex: 1;
}

.agent-proposals-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.agent-proposal-card {
  background: var(--bg-elevated);
  border: 1px solid var(--border);
  border-left: 3px solid #f59e0b;
  border-radius: var(--radius-md);
  padding: 14px 16px;
  transition: border-color var(--t-fast), background var(--t-fast);
}

.agent-proposal-card:hover {
  border-color: var(--primary-light);
  background: var(--bg-hover);
}

.agent-proposal-title {
  font-weight: 600;
  font-size: 13px;
  color: var(--text-primary);
  margin-bottom: 4px;
}

.agent-proposal-prompt {
  font-size: 12px;
  color: var(--text-secondary);
  margin-bottom: 8px;
  font-style: italic;
}

.agent-proposal-meta {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
}

.agent-proposal-type {
  font-size: 10px;
  background: rgba(245, 158, 11, .12);
  color: #f59e0b;
  padding: 2px 8px;
  border-radius: 20px;
  font-weight: 500;
}

.agent-proposal-actions {
  display: flex;
  gap: 6px;
}

/* ══════════════════════════════════════════════════════
   🕸️  GRAFO DE CONOCIMIENTO
   ══════════════════════════════════════════════════════ */

/* Graph button glow (violet) */
.btn-graph-glow {
  color: #a78bfa !important;
  border-color: rgba(167, 139, 250, 0.35) !important;
  position: relative;
}

.btn-graph-glow::after {
  content: '';
  position: absolute;
  inset: -1px;
  border-radius: inherit;
  box-shadow: 0 0 10px rgba(167, 139, 250, 0.3);
  pointer-events: none;
  transition: box-shadow var(--t-mid);
}

.btn-graph-glow:hover::after {
  box-shadow: 0 0 20px rgba(167, 139, 250, 0.6);
}

.btn-graph-glow:hover {
  background: rgba(167, 139, 250, 0.1) !important;
}

/* Graph Modal */
.modal--graph {
  width: min(1200px, 97vw);
  height: 90vh;
  display: flex;
  flex-direction: column;
}

.graph-body {
  flex: 1;
  display: grid;
  grid-template-columns: 1fr 280px;
  overflow: hidden;
  border-top: 1px solid var(--border);
}

.graph-svg-container {
  position: relative;
  overflow: hidden;
  background: var(--bg-base);
}

.graph-svg-container svg {
  width: 100%;
  height: 100%;
  display: block;
}

/* D3 node/link styles */
.graph-link {
  stroke: var(--border-strong);
  stroke-opacity: 0.6;
}

.graph-link:hover {
  stroke-opacity: 1;
}

.graph-node circle {
  stroke: var(--bg-elevated);
  stroke-width: 2;
  cursor: pointer;
  transition: filter .15s;
}

.graph-node circle:hover {
  filter: brightness(1.3);
}

.graph-node.selected circle {
  stroke: #fff;
  stroke-width: 3;
}

.graph-node text {
  font-family: 'Inter', sans-serif;
  font-size: 10px;
  fill: var(--text-muted);
  pointer-events: none;
  text-anchor: middle;
}

/* Sidebar */
.graph-sidebar {
  border-left: 1px solid var(--border);
  padding: 18px 16px;
  overflow-y: auto;
  display: flex;
  flex-direction: column;
  gap: 14px;
  scrollbar-width: thin;
  scrollbar-color: var(--bg-hover) transparent;
}

.graph-sidebar-title {
  font-weight: 600;
  font-size: 13px;
  color: var(--text-primary);
  word-break: break-all;
}

.graph-sidebar-meta {
  font-size: 12px;
  color: var(--text-muted);
  line-height: 1.7;
}

.graph-sidebar-links {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.graph-related-item {
  font-size: 11px;
  background: var(--bg-elevated);
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  padding: 6px 10px;
  cursor: pointer;
  transition: border-color var(--t-fast);
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.graph-related-item:hover {
  border-color: #a78bfa;
}

/* Controls & legend */
.graph-controls {
  display: flex;
  align-items: center;
}

.graph-ctrl-label {
  font-size: 11px;
  color: var(--text-muted);
  display: flex;
  align-items: center;
  gap: 6px;
}

.graph-stats-badge {
  font-size: 11px;
  color: #a78bfa;
  background: rgba(167, 139, 250, 0.1);
  border: 1px solid rgba(167, 139, 250, 0.25);
  padding: 3px 10px;
  border-radius: 20px;
}

.graph-legend {
  display: flex;
  align-items: center;
  gap: 18px;
  padding: 8px 18px;
  border-top: 1px solid var(--border);
  font-size: 11px;
  color: var(--text-muted);
  flex-shrink: 0;
}

.graph-legend-item {
  display: flex;
  align-items: center;
  gap: 5px;
}

.graph-dot {
  width: 9px;
  height: 9px;
  border-radius: 50%;
  flex-shrink: 0;
}

/* Tooltip */
.graph-tooltip {
  position: fixed;
  background: var(--bg-elevated);
  border: 1px solid var(--border-strong);
  border-radius: var(--radius-sm);
  padding: 8px 12px;
  font-size: 11px;
  color: var(--text-primary);
  pointer-events: none;
  z-index: 9999;
  max-width: 220px;
  box-shadow: 0 8px 24px rgba(0, 0, 0, .4);
  line-height: 1.5;
  opacity: 0;
  transition: opacity .15s;
}

.graph-tooltip.visible {
  opacity: 1;
}
`
