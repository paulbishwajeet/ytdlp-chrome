const WATCH_URL_RE = /^https:\/\/(www\.)?youtube\.com\/watch\?.*\bv=/;

function stripTitleSuffix(title) {
  return title.replace(/\s*-\s*YouTube\s*$/, '');
}

function render(node) {
  document.getElementById('app').replaceChildren(node);
}

function buildNotOnYouTube() {
  const p = document.createElement('p');
  p.id = 'message';
  p.textContent = 'Open a YouTube video to use this extension.';
  return p;
}

function buildDownloadView(url, title) {
  const container = document.createElement('div');

  const heading = document.createElement('h1');
  heading.textContent = title.length > 80 ? title.slice(0, 77) + '…' : title;
  container.appendChild(heading);

  const button = document.createElement('button');
  button.textContent = 'Download Transcript';
  container.appendChild(button);

  const status = document.createElement('p');
  status.id = 'status';
  container.appendChild(status);

  button.addEventListener('click', () => {
    button.disabled = true;
    status.textContent = 'Fetching transcript…';

    chrome.runtime.sendMessage({ action: 'fetchTranscript', url, title }, (response) => {
      button.disabled = false;

      if (chrome.runtime.lastError) {
        status.textContent = `Error: ${chrome.runtime.lastError.message}`;
        return;
      }
      if (response && response.status === 'ok') {
        status.textContent = `Saved as ${response.filename} to Downloads`;
      } else {
        status.textContent = `Error: ${response ? response.message : 'no response from host'}`;
      }
    });
  });

  return container;
}

async function init() {
  const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });

  if (!tab || !tab.url || !WATCH_URL_RE.test(tab.url)) {
    render(buildNotOnYouTube());
    return;
  }

  const title = stripTitleSuffix(tab.title || 'transcript');
  render(buildDownloadView(tab.url, title));
}

init();
