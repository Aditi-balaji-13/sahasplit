const input  = document.getElementById('server-url');
const saveBtn = document.getElementById('save-btn');
const status  = document.getElementById('status');

chrome.storage.sync.get(['serverUrl'], (res) => {
  input.value = res.serverUrl || 'http://localhost:8000';
});

saveBtn.addEventListener('click', () => {
  const url = input.value.trim().replace(/\/$/, '');
  if (!url) return;
  chrome.storage.sync.set({ serverUrl: url }, () => {
    status.textContent = 'Saved!';
    setTimeout(() => { status.textContent = ''; }, 2000);
  });
});
