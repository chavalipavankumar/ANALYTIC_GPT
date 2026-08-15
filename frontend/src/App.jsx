import { useState, useEffect, useRef, useCallback } from 'react';
import axios from 'axios';
import './App.css';

// Upload states
const UPLOAD_STATE = { IDLE: 'idle', UPLOADING: 'uploading', SUCCESS: 'success', ERROR: 'error' };

// ── Config ────────────────────────────────────────────────────────────────────
// In production (Netlify), set VITE_API_URL to your deployed backend URL (e.g. Render).
// In development, leave it empty so the Vite proxy forwards /api/* → localhost:8000
const API = import.meta.env.VITE_API_URL || '';

// ── Helpers ───────────────────────────────────────────────────────────────────
function formatTime(isoOrSqlite) {
  try {
    if (!isoOrSqlite) return '';
    let d = isoOrSqlite;
    if (d.includes(' ') && !d.includes('T')) d = d.replace(' ', 'T') + 'Z';
    const date = new Date(d);
    if (isNaN(date)) return '';
    return date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
  } catch { return ''; }
}

function boldify(text) {
  return text
    .replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
    .replace(/`(.+?)`/g, '<code>$1</code>');
}

function renderAIText(text) {
  const lines = text.split('\n');
  const elements = [];
  let listItems = [];
  let key = 0;

  const flushList = () => {
    if (listItems.length) {
      elements.push(<ul key={`ul-${key++}`}>{listItems}</ul>);
      listItems = [];
    }
  };

  lines.forEach((line) => {
    const trimmed = line.trim();
    if (!trimmed) { flushList(); return; }

    // Heading lines
    if (trimmed.startsWith('### ')) {
      flushList();
      elements.push(<h4 key={key++} dangerouslySetInnerHTML={{ __html: boldify(trimmed.slice(4)) }} />);
    } else if (trimmed.startsWith('## ')) {
      flushList();
      elements.push(<h3 key={key++} dangerouslySetInnerHTML={{ __html: boldify(trimmed.slice(3)) }} />);
    } else if (trimmed.startsWith('- ') || trimmed.startsWith('• ')) {
      listItems.push(
        <li key={key++} dangerouslySetInnerHTML={{ __html: boldify(trimmed.slice(2)) }} />
      );
    } else {
      flushList();
      elements.push(<p key={key++} dangerouslySetInnerHTML={{ __html: boldify(trimmed) }} />);
    }
  });
  flushList();
  return elements;
}

// ── Quick-action prompts ──────────────────────────────────────────────────────
const QUICK_ACTIONS = [
  { icon: '📊', label: 'Summarise the financial highlights',     prompt: 'Summarise the financial highlights from the report.' },
  { icon: '🔍', label: 'What are the key findings?',             prompt: 'What are the key findings in this report?' },
  { icon: '📈', label: 'What trends are identified?',            prompt: 'What major trends or patterns are identified in this report?' },
  { icon: '💡', label: 'Recommended next actions?',              prompt: 'What is the recommended next action based on the report?' },
  { icon: '⚠️', label: 'Main risks mentioned?',                  prompt: 'What are the main risks or challenges mentioned in this report?' },
  { icon: '📋', label: 'Executive summary',                      prompt: 'Provide a concise executive summary of the entire report.' },
];

// ── App ───────────────────────────────────────────────────────────────────────
export default function App() {
  const [question,    setQuestion]    = useState('');
  const [chat,        setChat]        = useState([]);
  const [loading,     setLoading]     = useState(false);
  const [history,     setHistory]     = useState([]);
  const [status,      setStatus]      = useState('checking');
  const [copied,      setCopied]      = useState(null); // index of copied msg
  const [currentDoc,  setCurrentDoc]  = useState('No document loaded');
  const [docStats,    setDocStats]    = useState({ pages: 0, words: 0 });
  const [uploadState, setUploadState] = useState(UPLOAD_STATE.IDLE);
  const [uploadMsg,   setUploadMsg]   = useState('');
  const [isDragOver,  setIsDragOver]  = useState(false);

  const chatEndRef   = useRef(null);
  const textareaRef  = useRef(null);
  const fileInputRef = useRef(null);

  // Auto-scroll
  useEffect(() => { chatEndRef.current?.scrollIntoView({ behavior: 'smooth' }); }, [chat, loading]);

  // Auto-resize textarea
  useEffect(() => {
    const el = textareaRef.current;
    if (!el) return;
    el.style.height = 'auto';
    el.style.height = Math.min(el.scrollHeight, 140) + 'px';
  }, [question]);

  const loadHistory = async () => {
    try {
      const res = await axios.get(`${API}/api/history`);
      setHistory(res.data.history || []);
    } catch { /* optional */ }
  };

  // Health check + history on mount
  useEffect(() => {
    let cancelled = false;
    (async () => {
      try {
        await axios.get(`${API}/`);
        if (!cancelled) setStatus('online');
      } catch {
        if (!cancelled) setStatus('offline');
      }
      await loadHistory();
      // Fetch the currently loaded document name and stats from the backend
      try {
        const docRes = await axios.get(`${API}/api/current-doc`);
        if (docRes.data.filename && !cancelled) {
          setCurrentDoc(docRes.data.filename);
          setDocStats({
            pages: docRes.data.total_pages || 0,
            words: docRes.data.total_words || 0
          });
        }
      } catch { /* ignore */ }
    })();
    return () => { cancelled = true; };
  }, []);

  // ── Ask question ────────────────────────────────────────────────────────────
  const askQuestion = useCallback(async (q = question) => {
    const trimmed = (typeof q === 'string' ? q : question).trim();
    if (!trimmed || loading) return;

    setChat(prev => [...prev, { role: 'user', text: trimmed, time: new Date().toISOString() }]);
    setLoading(true);
    setQuestion('');

    try {
      const res = await axios.post(`${API}/api/ask`, { question: trimmed });
      setChat(prev => [...prev, { role: 'ai', text: res.data.answer, time: new Date().toISOString() }]);
      loadHistory();
    } catch (err) {
      const detail = err.response?.data?.detail || 'Backend not connected. Start your FastAPI server!';
      setChat(prev => [...prev, { role: 'ai', text: `⚠️ ${detail}`, time: new Date().toISOString() }]);
      setStatus('offline');
    } finally {
      setLoading(false);
    }
  }, [question, loading]);

  // ── Clear ───────────────────────────────────────────────────────────────────
  const clearChat = async () => {
    setChat([]);
    try { await axios.delete(`${API}/api/history`); setHistory([]); } catch { /* ignore */ }
  };

  // ── Copy message ────────────────────────────────────────────────────────────
  const copyMessage = (text, idx) => {
    navigator.clipboard.writeText(text).then(() => {
      setCopied(idx);
      setTimeout(() => setCopied(null), 2000);
    });
  };

  // ── Library Management ──────────────────────────────────────────────────────
  const clearLibrary = async () => {
    try {
      await axios.delete(`${API}/api/clear-docs`);
      setCurrentDoc('No document loaded');
      setDocStats({ pages: 0, words: 0 });
      setChat([]);
      loadHistory();
    } catch (err) {
      alert('Failed to clear library.');
    }
  };

  // ── Upload ──────────────────────────────────────────────────────────────────
  const uploadFiles = useCallback(async (files) => {
    if (!files || files.length === 0) return;
    
    // Check if all files are PDFs
    const validFiles = Array.from(files).filter(f => f.name.toLowerCase().endsWith('.pdf'));
    if (validFiles.length === 0) {
      setUploadState(UPLOAD_STATE.ERROR);
      setUploadMsg('Only PDF files are supported.');
      setTimeout(() => setUploadState(UPLOAD_STATE.IDLE), 3000);
      return;
    }

    setUploadState(UPLOAD_STATE.UPLOADING);
    setUploadMsg('');
    const formData = new FormData();
    validFiles.forEach(file => formData.append('files', file)); // Use 'files' plural for backend

    try {
      const res = await axios.post(`${API}/api/upload`, formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
      });
      
      const count = res.data.filenames?.length || 0;
      setCurrentDoc(count === 1 ? res.data.filenames[0] : `${count} files indexed`);
      setDocStats({
        pages: res.data.total_pages || 0,
        words: res.data.total_words || 0
      });
      setUploadState(UPLOAD_STATE.SUCCESS);
      setUploadMsg(res.data.message || 'Project indexed successfully!');
      setChat([]);
      setTimeout(() => setUploadState(UPLOAD_STATE.IDLE), 4000);
    } catch (err) {
      const detail = err.response?.data?.detail || 'Upload failed. Please try again.';
      setUploadState(UPLOAD_STATE.ERROR);
      setUploadMsg(detail);
      setTimeout(() => setUploadState(UPLOAD_STATE.IDLE), 4000);
    }
  }, []);

  const handleFileChange = (e) => {
    const files = e.target.files;
    if (files) uploadFiles(files);
    e.target.value = '';
  };

  const handleDrop = (e) => {
    e.preventDefault();
    setIsDragOver(false);
    const files = e.dataTransfer.files;
    if (files) uploadFiles(files);
  };

  // ── Keyboard ────────────────────────────────────────────────────────────────
  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); askQuestion(); }
  };

  // ── Render ──────────────────────────────────────────────────────────────────
  return (
    <div className="app-shell">

      {/* ─── Sidebar ────────────────────────────────────────────────────────── */}
      <aside className="sidebar">
        {/* Logo */}
        <div className="sidebar-logo">
          <div className="logo-icon">✦</div>
          <span className="logo-text">Analytics GPT</span>
        </div>

        {/* New chat */}
        <button id="new-chat-btn" className="new-chat-btn" onClick={() => setChat([])}>
          <span>＋</span> New chat
        </button>

        {/* Project Analysis Card */}
        <div className="doc-card">
          <div className="doc-card-header">
            <div className="doc-icon">📁</div>
            <div className="doc-info">
              <div className="doc-name" title={currentDoc}>{currentDoc}</div>
              <div className="doc-meta">
                {uploadState === UPLOAD_STATE.UPLOADING 
                  ? '⏳ indexing document…' 
                  : docStats.pages > 0 
                    ? `⚡ ${docStats.pages} page${docStats.pages > 1 ? 's' : ''} loaded (${docStats.words.toLocaleString()} words)` 
                    : 'Analytical Engine Ready'}
              </div>
            </div>
            {uploadState === UPLOAD_STATE.UPLOADING ? (
              <div className="upload-spinner" />
            ) : (
              <button className="clear-library-btn" onClick={clearLibrary} title="Clear Library">
                ✕
              </button>
            )}
          </div>

          {/* Drag-and-drop upload zone */}
          <div
            className={`upload-zone project-mode ${
              isDragOver ? 'drag-over' : ''
            } ${
              uploadState === UPLOAD_STATE.SUCCESS ? 'upload-success' : ''
            } ${
              uploadState === UPLOAD_STATE.ERROR ? 'upload-error' : ''
            } ${
              uploadState === UPLOAD_STATE.UPLOADING ? 'upload-loading' : ''
            }`}
            onClick={() => uploadState !== UPLOAD_STATE.UPLOADING && fileInputRef.current?.click()}
            onDragOver={(e) => { e.preventDefault(); setIsDragOver(true); }}
            onDragLeave={() => setIsDragOver(false)}
            onDrop={handleDrop}
            role="button"
            aria-label="Upload Project Documents"
            tabIndex={0}
            onKeyDown={(e) => e.key === 'Enter' && fileInputRef.current?.click()}
          >
            {uploadState === UPLOAD_STATE.UPLOADING ? (
              <>
                <span className="upload-zone-icon">⚡</span>
                <span className="upload-zone-text">Processing Document…</span>
              </>
            ) : uploadState === UPLOAD_STATE.SUCCESS ? (
              <>
                <span className="upload-zone-icon">✨</span>
                <span className="upload-zone-text upload-zone-success">{uploadMsg}</span>
              </>
            ) : uploadState === UPLOAD_STATE.ERROR ? (
              <>
                <span className="upload-zone-icon">⚠️</span>
                <span className="upload-zone-text upload-zone-error">{uploadMsg}</span>
              </>
            ) : (
              <>
                <span className="upload-zone-icon">{isDragOver ? '📥' : '🚀'}</span>
                <span className="upload-zone-text">
                  {isDragOver ? 'Drop PDF Here' : 'Analyze New PDF'}
                </span>
                <span className="upload-zone-hint">Supports up to 250+ pages per PDF</span>
              </>
            )}
          </div>

          {/* Hidden file input - Multiple files enabled */}
          <input
            ref={fileInputRef}
            id="file-upload-input"
            type="file"
            accept=".pdf"
            multiple
            style={{ display: 'none' }}
            onChange={handleFileChange}
          />

          <div className="doc-tags">
            <span className="doc-tag">PDF</span>
            <span className="doc-tag">RAG</span>
            <span className="doc-tag">Groq LLM</span>
          </div>
        </div>

        {/* Quick Actions */}
        <span className="sidebar-label">Quick Actions</span>
        <div className="quick-actions-list">
          {QUICK_ACTIONS.map((qa) => (
            <button
              key={qa.label}
              className="quick-action-item"
              onClick={() => askQuestion(qa.prompt)}
              disabled={loading}
              title={qa.prompt}
            >
              <span className="qa-icon">{qa.icon}</span>
              <span className="qa-label">{qa.label}</span>
            </button>
          ))}
        </div>

        {/* Recent history */}
        <span className="sidebar-label">Recent</span>
        <div className="history-list">
          {history.length === 0 && (
            <p className="history-empty">No history yet.</p>
          )}
          {history.map((h) => (
            <div
              key={h.id}
              className="history-item"
              onClick={() => askQuestion(h.question)}
              title={h.question}
            >
              <div className="history-q">{h.question}</div>
              <div className="history-ts">{formatTime(h.timestamp)}</div>
            </div>
          ))}
        </div>
      </aside>

      {/* ─── Main ───────────────────────────────────────────────────────────── */}
      <div className="main-content">

        {/* Header */}
        <header className="header">
          <div>
            <div className="header-title">Analytics GPT</div>
            <div className="header-subtitle">
              AI-powered insights from your PDF report
            </div>
          </div>
          <div className="header-right">
            <div className="status-indicator">
              <span className={`status-dot ${status}`} />
              {status === 'online'
                ? 'Backend connected'
                : status === 'offline'
                  ? 'Backend offline'
                  : 'Checking…'}
            </div>
            {chat.length > 0 && (
              <button id="clear-btn" className="clear-btn" onClick={clearChat}>
                🗑 Clear
              </button>
            )}
          </div>
        </header>

        {/* Chat Window */}
        <div className="chat-window" id="chat-window">
          {chat.length === 0 && !loading ? (
            /* ── Empty state ── */
            <div className="empty-state">
              <div className="empty-glow" />
              <div className="empty-icon">✦</div>
              <div className="empty-title">What can I help you analyse?</div>
              <div className="empty-subtitle">
                Your PDF report is loaded and indexed. Ask anything or choose a quick action below.
              </div>

              {/* Document pill */}
              <div className="doc-pill">
                <span>📄</span>
                <span title={currentDoc}>{currentDoc}</span>
                {docStats.pages > 0 && (
                  <span style={{ fontSize: '0.8rem', opacity: 0.8, background: 'rgba(255,255,255,0.1)', padding: '2px 8px', borderRadius: '12px' }}>
                    {docStats.pages} pages
                  </span>
                )}
                <span className="doc-pill-ready">● Ready</span>
              </div>

              {/* Suggestion chips */}
              <div className="suggestion-chips">
                {QUICK_ACTIONS.map((qa) => (
                  <button
                    key={qa.label}
                    id={`chip-${qa.label.toLowerCase().replace(/\s+/g, '-').replace(/[^a-z0-9-]/g, '')}`}
                    className="chip"
                    onClick={() => askQuestion(qa.prompt)}
                  >
                    {qa.icon} {qa.label}
                  </button>
                ))}
              </div>
            </div>
          ) : (
            <>
              {chat.map((msg, i) => (
                <div key={i} className={`message-row ${msg.role}`}>
                  <div className={`avatar ${msg.role}`}>
                    {msg.role === 'ai' ? '✦' : '👤'}
                  </div>
                  <div className="bubble-wrap">
                    <div className={`bubble ${msg.role}`}>
                      {msg.role === 'ai' ? renderAIText(msg.text) : msg.text}
                    </div>
                    <div className="msg-footer">
                      <span className="msg-time">{formatTime(msg.time)}</span>
                      {msg.role === 'ai' && (
                        <button
                          className="copy-btn"
                          onClick={() => copyMessage(msg.text, i)}
                          title="Copy response"
                        >
                          {copied === i ? '✓ Copied' : '⎘ Copy'}
                        </button>
                      )}
                    </div>
                  </div>
                </div>
              ))}

              {/* Typing indicator */}
              {loading && (
                <div className="message-row ai">
                  <div className="avatar ai">✦</div>
                  <div className="bubble-wrap">
                    <div className="typing-indicator">
                      <span className="typing-dot" />
                      <span className="typing-dot" />
                      <span className="typing-dot" />
                    </div>
                    <span className="msg-time">Analysing report…</span>
                  </div>
                </div>
              )}
            </>
          )}
          <div ref={chatEndRef} />
        </div>

        {/* Input Bar */}
        <div className="input-bar">
          {/* Quick action row above input */}
          {chat.length === 0 && (
            <div className="input-quick-row">
              <span className="input-quick-label">Try:</span>
              {QUICK_ACTIONS.slice(0, 3).map((qa) => (
                <button
                  key={qa.label}
                  className="input-quick-chip"
                  onClick={() => askQuestion(qa.prompt)}
                  disabled={loading}
                >
                  {qa.icon} {qa.label}
                </button>
              ))}
            </div>
          )}
          <div className="input-wrap">
            <textarea
              id="question-input"
              ref={textareaRef}
              className="chat-input"
              rows={1}
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
              onKeyDown={handleKeyDown}
              placeholder="Ask anything about the loaded PDF report…"
              disabled={loading}
            />
            <button
              id="send-btn"
              className="send-btn"
              onClick={() => askQuestion()}
              disabled={loading || !question.trim()}
              aria-label="Send"
            >
              {loading ? (
                <span className="send-spinner" />
              ) : (
                <svg width="16" height="16" viewBox="0 0 24 24" fill="none">
                  <path d="M22 2L11 13" stroke="white" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round"/>
                  <path d="M22 2L15 22L11 13L2 9L22 2Z" stroke="white" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round"/>
                </svg>
              )}
            </button>
          </div>
          <div className="input-hint">
            Press <strong>Enter</strong> to send · <strong>Shift+Enter</strong> for new line
          </div>
        </div>
      </div>
    </div>
  );
}