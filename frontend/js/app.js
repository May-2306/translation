/* ═══════════════════════════════════════════════════════════════════
   ThaiDub.AI — iOS-style Frontend Application Logic
   ═══════════════════════════════════════════════════════════════════ */

'use strict';

// ── State ──────────────────────────────────────────────────────────

const state = {
  videoFile: null,
  scriptText: '',
  selectedVoiceId: null,
  voices: [],
  taskId: null,
  status: 'idle',
  progress: 0,
  downloadUrl: null,
  userTier: 'free',
  usesToday: 0,
  usesLimit: 2,
  pollingTimer: null,
};

// ── DOM Refs ───────────────────────────────────────────────────────

const $ = (sel) => document.querySelector(sel);
const uploadArea = $('#uploadArea');
const fileInput = $('#fileInput');
const uploadedFile = $('#uploadedFile');
const fileName = $('#fileName');
const fileSize = $('#fileSize');
const scriptInput = $('#scriptInput');
const charCount = $('#charCount');
const translationPreview = $('#translationPreview');
const voiceGrid = $('#voiceGrid');
const voiceTabs = $('#voiceTabs');
const processBtn = $('#processBtn');
const errorMsg = $('#errorMsg');
const progressSection = $('#progressSection');
const progressFill = $('#progressFill');
const progressPercent = $('#progressPercent');
const progressStep = $('#progressStep');
const progressTitle = $('#progressTitle');
const resultSection = $('#resultSection');
const resultFileName = $('#resultFileName');
const usageCount = $('#usageCount');

// ── Init ───────────────────────────────────────────────────────────

document.addEventListener('DOMContentLoaded', async () => {
  await Promise.all([loadVoices(), checkUsage()]);
  setupEventListeners();
});

// ── API Client ─────────────────────────────────────────────────────

const API = {
  async get(path) {
    const res = await fetch(path);
    if (!res.ok) throw new Error(await res.text());
    return res.json();
  },
  async post(path, data) {
    const res = await fetch(path, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data),
    });
    if (!res.ok) throw new Error((await res.json()).detail || res.statusText);
    return res.json();
  },
  async postForm(path, formData) {
    const res = await fetch(path, {
      method: 'POST',
      body: formData,
    });
    if (!res.ok) throw new Error((await res.json()).detail || res.statusText);
    return res.json();
  },
};

// ── Voices ─────────────────────────────────────────────────────────

async function loadVoices() {
  try {
    const data = await API.get('/api/voices');
    state.voices = data.voices || [];
    renderVoices(state.voices);
  } catch (err) {
    console.error('Failed to load voices:', err);
    showError('无法加载声音角色，请检查服务器连接');
  }
}

function renderVoices(voices) {
  voiceGrid.innerHTML = '';
  voices.forEach(v => {
    const card = document.createElement('div');
    card.className = `voice-card${v.id === state.selectedVoiceId ? ' selected' : ''}`;
    card.dataset.voiceId = v.id;

    const locked = isLocked(v);
    if (locked) card.classList.add('locked');

    card.innerHTML = `
      <div class="voice-tier-badge ${v.tier}">
        ${v.tier === 'free' ? 'FREE' : v.tier === 'pro' ? 'PRO' : 'BIZ'}
      </div>
      <div class="voice-icon">${v.icon}</div>
      <div class="voice-name">${v.name}</div>
      <div class="voice-desc">${v.description}</div>
      ${locked ? '<div class="lock-icon">🔒</div>' : ''}
      <button class="play-btn">▶</button>
    `;

    card.addEventListener('click', () => {
      if (locked) { showUpgradeModal(); return; }
      state.selectedVoiceId = v.id;
      renderVoices(voices);
      updateProcessBtn();
    });

    const playBtn = card.querySelector('.play-btn');
    playBtn.addEventListener('click', async (e) => {
      e.stopPropagation();
      if (locked) { showUpgradeModal(); return; }
      await previewVoice(v);
    });

    voiceGrid.appendChild(card);
  });
}

function isLocked(v) {
  if (state.userTier === 'business') return false;
  if (state.userTier === 'pro') return v.tier === 'business';
  return v.tier !== 'free';
}

// ── Voice Preview ──────────────────────────────────────────────────

let activeAudio = null;

async function previewVoice(voice) {
  try {
    const fd = new FormData();
    fd.append('text', 'สวัสดีครับ ยินดีต้อนรับสู่บริการของเรา');
    fd.append('voice_id', voice.id);

    const res = await fetch('/api/tts-preview', { method: 'POST', body: fd });
    if (!res.ok) throw new Error('试听失败');

    if (activeAudio) { activeAudio.pause(); activeAudio = null; }
    activeAudio = new Audio(URL.createObjectURL(await res.blob()));
    activeAudio.play().catch(() => {});

    // Flash the card green briefly
    const card = voiceGrid.querySelector(`[data-voice-id="${voice.id}"] .play-btn`);
    if (card) {
      card.textContent = '🔊';
      card.style.background = 'var(--blue)';
      card.style.color = 'white';
      setTimeout(() => {
        card.textContent = '▶';
        card.style.background = '';
        card.style.color = '';
      }, 2000);
    }
  } catch (err) {
    console.debug('Preview failed:', err);
  }
}

// ── Segmented Control ─────────────────────────────────────────────

voiceTabs.addEventListener('click', (e) => {
  const item = e.target.closest('.seg-item');
  if (!item) return;

  voiceTabs.querySelectorAll('.seg-item').forEach(t => t.classList.remove('active'));
  item.classList.add('active');

  const tier = item.dataset.tier;
  const filtered = tier === 'all'
    ? state.voices
    : state.voices.filter(v => v.tier === tier);
  renderVoices(filtered);
});

// ── Usage ──────────────────────────────────────────────────────────

async function checkUsage() {
  try {
    const data = await API.post('/api/usage/check', { user_id: 'anonymous' });
    state.userTier = data.tier;
    state.usesToday = data.uses_today;
    state.usesLimit = data.uses_limit;
    updateUsageDisplay();
  } catch (_) {}
}

function updateUsageDisplay() {
  const rem = state.usesLimit - state.usesToday;
  usageCount.textContent = `${rem} / ${state.usesLimit} 次`;
  usageCount.className = 'usage-count';
  if (rem <= 0) usageCount.classList.add('empty');
  else if (rem <= 1) usageCount.classList.add('low');
}

// ── Events ─────────────────────────────────────────────────────────

function setupEventListeners() {
  uploadArea.addEventListener('click', () => fileInput.click());

  uploadArea.addEventListener('dragover', (e) => {
    e.preventDefault();
    uploadArea.classList.add('drag-over');
  });
  uploadArea.addEventListener('dragleave', () => {
    uploadArea.classList.remove('drag-over');
  });
  uploadArea.addEventListener('drop', (e) => {
    e.preventDefault();
    uploadArea.classList.remove('drag-over');
    if (e.dataTransfer.files.length) handleFile(e.dataTransfer.files[0]);
  });
  fileInput.addEventListener('change', () => {
    if (fileInput.files.length) handleFile(fileInput.files[0]);
  });

  scriptInput.addEventListener('input', () => {
    state.scriptText = scriptInput.value;
    updateCharCount();
    updateProcessBtn();
    debouncedTranslate();
  });
}

// ── File ───────────────────────────────────────────────────────────

function handleFile(file) {
  const max = 200 * 1024 * 1024;
  const allowed = ['.mp4', '.mov', '.avi', '.webm', '.mkv'];
  const ext = '.' + file.name.split('.').pop().toLowerCase();

  if (!allowed.includes(ext)) {
    return showError(`不支持 ${ext} 格式，请上传 MP4 / MOV / AVI`);
  }
  if (file.size > max) {
    return showError(`文件过大 (${(file.size / 1024 / 1024).toFixed(1)}MB)，最大 200MB`);
  }

  state.videoFile = file;
  fileName.textContent = file.name;
  fileSize.textContent = (file.size / 1024 / 1024).toFixed(1) + ' MB';
  uploadedFile.classList.add('show');
  uploadArea.querySelector('h3').textContent = '✅ 已选择视频';
  uploadArea.querySelector('p').textContent = '点击更换文件';
  uploadArea.querySelector('.hint').textContent = '';
  hideError();
  updateProcessBtn();
}

function removeFile() {
  state.videoFile = null;
  uploadedFile.classList.remove('show');
  fileInput.value = '';
  uploadArea.querySelector('h3').textContent = '拖拽视频到此处';
  uploadArea.querySelector('p').textContent = '或点击选择文件';
  uploadArea.querySelector('.hint').textContent = 'MP4 · MOV · AVI · 最大 200MB';
  updateProcessBtn();
}

// ── Translate Preview ──────────────────────────────────────────────

let translateTimer = null;

function debouncedTranslate() {
  clearTimeout(translateTimer);
  const t = scriptInput.value.trim();
  if (t.length < 10) { translationPreview.value = ''; return; }
  translateTimer = setTimeout(() => doPreview(t), 800);
}

async function doPreview(text) {
  try {
    const data = await API.post('/api/translate', {
      text: text.slice(0, 500),
      source_lang: 'zh',
      target_lang: 'th',
    });
    translationPreview.value = data.translated_text || '';
  } catch (_) {}
}

// ── Char Count ─────────────────────────────────────────────────────

function updateCharCount() {
  const len = scriptInput.value.length;
  const max = 5000;
  charCount.textContent = `${len} / ${max}`;
  charCount.className = 'char-count';
  if (len > max) charCount.classList.add('over');
  else if (len > max * 0.9) charCount.classList.add('warning');
}

// ── Process Btn ────────────────────────────────────────────────────

function updateProcessBtn() {
  processBtn.disabled = !(state.videoFile && state.scriptText.trim() && state.selectedVoiceId);
}

// ── Start Dubbing ──────────────────────────────────────────────────

async function startDubbing() {
  if (!state.videoFile || !state.scriptText.trim() || !state.selectedVoiceId) return;

  hideError();
  state.status = 'uploading';
  setProcessing(true);

  const fd = new FormData();
  fd.append('video', state.videoFile);
  fd.append('script', state.scriptText);
  fd.append('voice_id', state.selectedVoiceId);
  fd.append('user_id', 'anonymous');

  try {
    const data = await API.postForm('/api/dub', fd);
    state.taskId = data.task_id;
    state.status = 'processing';
    startPolling();
  } catch (err) {
    state.status = 'error';
    setProcessing(false);
    showError(err.message || '配音启动失败');
  }
}

// ── Polling ────────────────────────────────────────────────────────

function startPolling() {
  state.pollingTimer = setInterval(pollStatus, 2000);
}

async function pollStatus() {
  if (!state.taskId) return;
  try {
    const data = await API.get(`/api/status/${state.taskId}`);
    state.progress = data.progress || 0;
    updateProgress(data);

    if (data.status === 'completed') {
      clearInterval(state.pollingTimer);
      state.pollingTimer = null;
      state.status = 'completed';
      state.downloadUrl = `/api/download/${state.taskId}`;
      setProcessing(false);
      showResult(data);
    } else if (data.status === 'failed') {
      clearInterval(state.pollingTimer);
      state.pollingTimer = null;
      state.status = 'error';
      setProcessing(false);
      showError(data.error || '配音失败，请重试');
    }
  } catch (_) {}
}

// ── Progress ───────────────────────────────────────────────────────

function updateProgress(data) {
  progressSection.classList.add('show');
  progressFill.style.width = `${data.progress}%`;
  progressPercent.textContent = `${data.progress}%`;
  progressStep.textContent = data.current_step || '处理中...';

  if (data.progress < 15) progressTitle.textContent = '准备中';
  else if (data.progress < 70) progressTitle.textContent = '翻译配音中';
  else if (data.progress < 90) progressTitle.textContent = '合成视频中';
  else progressTitle.textContent = '即将完成';
}

// ── Result ─────────────────────────────────────────────────────────

function showResult(data) {
  resultSection.classList.add('show');
  progressSection.classList.remove('show');
  resultFileName.textContent = data.file_name || 'dubbed_video.mp4';
}

function downloadVideo() {
  if (!state.downloadUrl) return;
  const a = document.createElement('a');
  a.href = state.downloadUrl;
  a.download = resultFileName.textContent || 'dubbed_video.mp4';
  a.click();
}

function resetForm() {
  state.taskId = null;
  state.downloadUrl = null;
  state.status = 'idle';
  state.progress = 0;
  state.selectedVoiceId = null;
  resultSection.classList.remove('show');
  progressSection.classList.remove('show');
  progressFill.style.width = '0%';
  removeFile();
  scriptInput.value = '';
  state.scriptText = '';
  translationPreview.value = '';
  updateCharCount();
  renderVoices(state.voices);
  updateProcessBtn();
  checkUsage();
}

// ── UI ─────────────────────────────────────────────────────────────

function setProcessing(on) {
  if (on) {
    processBtn.disabled = true;
    processBtn.innerHTML = '<span class="spinner"></span> 处理中';
    processBtn.classList.add('loading');
  } else {
    processBtn.innerHTML = '开始配音';
    processBtn.classList.remove('loading');
    updateProcessBtn();
  }
}

function showError(msg) {
  errorMsg.textContent = msg;
  errorMsg.classList.add('show');
  // Auto-hide after 8s
  setTimeout(() => errorMsg.classList.remove('show'), 8000);
}

function hideError() {
  errorMsg.classList.remove('show');
}

function showUpgradeModal() {
  document.getElementById('upgradeModal').classList.add('show');
}

function closeUpgradeModal() {
  document.getElementById('upgradeModal').classList.remove('show');
}

document.getElementById('upgradeModal').addEventListener('click', (e) => {
  if (e.target === e.currentTarget) closeUpgradeModal();
});
