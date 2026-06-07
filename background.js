const HOST_NAME = 'com.ytdlp_chrome.host';

chrome.runtime.onMessage.addListener((message, _sender, sendResponse) => {
  if (!message || message.action !== 'fetchTranscript') {
    return false;
  }

  const port = chrome.runtime.connectNative(HOST_NAME);
  let responded = false;

  port.onMessage.addListener((response) => {
    responded = true;
    sendResponse(response);
    port.disconnect();
  });

  port.onDisconnect.addListener(() => {
    if (!responded) {
      const reason = chrome.runtime.lastError
        ? chrome.runtime.lastError.message
        : 'Native host disconnected unexpectedly.';
      sendResponse({ status: 'error', message: reason });
    }
  });

  port.postMessage({ action: 'fetchTranscript', url: message.url, title: message.title });
  return true; // keep the message channel open for the async response
});
