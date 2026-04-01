(() => {
  // Avoid injecting twice (e.g. on SPA navigation)
  if (document.getElementById('sahasplit-root')) return;

  // ── Config ──────────────────────────────────────────────────────────────────
  const DEFAULT_SERVER = 'http://localhost:8000';
  let serverUrl = DEFAULT_SERVER;

  chrome.storage.sync.get(['serverUrl'], (res) => {
    if (res.serverUrl) serverUrl = res.serverUrl.replace(/\/$/, '');
  });

  // ── DOM ─────────────────────────────────────────────────────────────────────
  const root = document.createElement('div');
  root.id = 'sahasplit-root';

  root.innerHTML = `
    <button id="ss-mic-btn" title="Add expense by voice (SahaSplit)">
      <svg id="ss-mic-icon" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
        <rect x="9" y="2" width="6" height="12" rx="3" fill="currentColor"/>
        <path d="M5 11a7 7 0 0 0 14 0" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
        <line x1="12" y1="18" x2="12" y2="22" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
        <line x1="8" y1="22" x2="16" y2="22" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
      </svg>
    </button>

    <div id="ss-panel" class="ss-hidden">
      <div id="ss-panel-header">
        <span id="ss-status-label">Tap mic to speak</span>
        <button id="ss-close-btn" title="Close">✕</button>
      </div>
      <div id="ss-transcript-box">
        <span id="ss-transcript-placeholder">e.g. "I paid $60 for dinner with John and Sarah"</span>
        <span id="ss-transcript-text"></span>
      </div>
      <div id="ss-result-box" class="ss-hidden"></div>
      <div id="ss-actions">
        <button id="ss-submit-btn" class="ss-hidden">Add Expense</button>
        <button id="ss-retry-btn" class="ss-hidden">Re-record</button>
      </div>
      <div id="ss-wave-bars" class="ss-hidden">
        <span></span><span></span><span></span><span></span><span></span>
      </div>
    </div>
  `;

  document.body.appendChild(root);

  // ── Element refs ─────────────────────────────────────────────────────────────
  const micBtn       = document.getElementById('ss-mic-btn');
  const panel        = document.getElementById('ss-panel');
  const closeBtn     = document.getElementById('ss-close-btn');
  const statusLabel  = document.getElementById('ss-status-label');
  const placeholder  = document.getElementById('ss-transcript-placeholder');
  const transcriptEl = document.getElementById('ss-transcript-text');
  const resultBox    = document.getElementById('ss-result-box');
  const submitBtn    = document.getElementById('ss-submit-btn');
  const retryBtn     = document.getElementById('ss-retry-btn');
  const waveBars     = document.getElementById('ss-wave-bars');

  // ── State ───────────────────────────────────────────────────────────────────
  let recognition = null;
  let finalTranscript = '';
  let isListening = false;

  // ── Helpers ─────────────────────────────────────────────────────────────────
  function setStatus(msg) { statusLabel.textContent = msg; }

  function showResult(success, message) {
    resultBox.textContent = message;
    resultBox.className = success ? 'ss-success' : 'ss-error';
    resultBox.classList.remove('ss-hidden');
  }

  function resetPanel() {
    finalTranscript = '';
    transcriptEl.textContent = '';
    placeholder.classList.remove('ss-hidden');
    resultBox.className = 'ss-hidden';
    submitBtn.classList.add('ss-hidden');
    retryBtn.classList.add('ss-hidden');
    waveBars.classList.add('ss-hidden');
    setStatus('Tap mic to speak');
    micBtn.classList.remove('ss-listening');
  }

  function openPanel() {
    panel.classList.remove('ss-hidden');
    micBtn.classList.add('ss-panel-open');
  }

  function closePanel() {
    stopListening();
    panel.classList.add('ss-hidden');
    micBtn.classList.remove('ss-panel-open');
    resetPanel();
  }

  // ── Speech Recognition ───────────────────────────────────────────────────────
  const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;

  if (!SpeechRecognition) {
    micBtn.title = 'Speech recognition not supported in this browser';
    micBtn.style.opacity = '0.4';
    micBtn.style.cursor = 'not-allowed';
  }

  function startListening() {
    if (!SpeechRecognition) return;

    recognition = new SpeechRecognition();
    recognition.lang = 'en-US';
    recognition.interimResults = true;
    recognition.continuous = false;

    finalTranscript = '';
    placeholder.classList.add('ss-hidden');
    transcriptEl.textContent = '';
    resultBox.className = 'ss-hidden';
    submitBtn.classList.add('ss-hidden');
    retryBtn.classList.add('ss-hidden');
    waveBars.classList.remove('ss-hidden');
    micBtn.classList.add('ss-listening');
    setStatus('Listening…');
    isListening = true;

    recognition.onresult = (event) => {
      let interim = '';
      for (let i = event.resultIndex; i < event.results.length; i++) {
        const t = event.results[i][0].transcript;
        if (event.results[i].isFinal) finalTranscript += t;
        else interim += t;
      }
      transcriptEl.textContent = finalTranscript || interim;
    };

    recognition.onend = () => {
      isListening = false;
      micBtn.classList.remove('ss-listening');
      waveBars.classList.add('ss-hidden');
      if (finalTranscript.trim()) {
        setStatus('Got it! Review below.');
        submitBtn.classList.remove('ss-hidden');
        retryBtn.classList.remove('ss-hidden');
      } else {
        setStatus('Nothing heard — try again.');
        retryBtn.classList.remove('ss-hidden');
      }
    };

    recognition.onerror = (event) => {
      isListening = false;
      micBtn.classList.remove('ss-listening');
      waveBars.classList.add('ss-hidden');
      const msg = event.error === 'not-allowed'
        ? 'Microphone access denied. Allow it in browser settings.'
        : `Speech error: ${event.error}`;
      setStatus(msg);
      retryBtn.classList.remove('ss-hidden');
    };

    recognition.start();
  }

  function stopListening() {
    if (recognition && isListening) {
      recognition.stop();
      isListening = false;
    }
  }

  // ── Add Expense API call ─────────────────────────────────────────────────────
  async function submitExpense() {
    const text = finalTranscript.trim();
    if (!text) return;

    submitBtn.disabled = true;
    retryBtn.disabled = true;
    setStatus('Adding to Splitwise…');

    try {
      const resp = await fetch(`${serverUrl}/api/add-expense`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ text }),
      });

      const data = await resp.json();

      if (data.success) {
        showResult(true, '✓ ' + data.message);
        setStatus('Expense added!');
        submitBtn.classList.add('ss-hidden');
        retryBtn.textContent = 'Add another';
        retryBtn.disabled = false;
      } else {
        showResult(false, '✗ ' + data.message);
        setStatus('Something went wrong.');
        submitBtn.disabled = false;
        retryBtn.disabled = false;
      }
    } catch (err) {
      showResult(false, '✗ Could not reach SahaSplit server. Is it running at ' + serverUrl + '?');
      setStatus('Connection failed.');
      submitBtn.disabled = false;
      retryBtn.disabled = false;
    }
  }

  // ── Event listeners ──────────────────────────────────────────────────────────
  micBtn.addEventListener('click', () => {
    if (panel.classList.contains('ss-hidden')) {
      openPanel();
      startListening();
    } else if (isListening) {
      stopListening();
    } else {
      startListening();
    }
  });

  closeBtn.addEventListener('click', (e) => {
    e.stopPropagation();
    closePanel();
  });

  submitBtn.addEventListener('click', submitExpense);

  retryBtn.addEventListener('click', () => {
    retryBtn.textContent = 'Re-record';
    resetPanel();
    startListening();
  });

  // Close panel on outside click
  document.addEventListener('click', (e) => {
    if (!root.contains(e.target)) closePanel();
  });

})();
