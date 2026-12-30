// Run in the claude.ai tab BEFORE clicking "Read aloud".
// Keeps a copy of the speech stream in the page and silences playback.
// Nothing is sent anywhere. Reloading the tab removes it.
(() => {
  if (window.__readAloud) return 'already installed';
  const streams = [];
  const realFetch = window.fetch;
  const realStart = AudioBufferSourceNode.prototype.start;

  window.fetch = async function (...args) {
    const res = await realFetch.apply(this, args);
    const url = String(args[0]?.url || args[0]);
    if (url.includes('/text_to_speech/') && res.body) {
      const s = { http: res.status, bytes: 0, done: false, error: null, chunks: [] };
      streams.push(s);
      const reader = res.clone().body.getReader();
      (async () => {
        try {
          for (;;) {
            const { done, value } = await reader.read();
            if (done) break;
            s.chunks.push(value.slice());
            s.bytes += value.length;
          }
          s.done = true;
        } catch (e) { s.error = String(e); }
      })();
    }
    return res;
  };

  // Mute: blank each decoded buffer just before it plays. The saved copy is untouched.
  AudioBufferSourceNode.prototype.start = function (...args) {
    if (this.buffer) {
      for (let c = 0; c < this.buffer.numberOfChannels; c++) this.buffer.getChannelData(c).fill(0);
    }
    return realStart.apply(this, args);
  };

  const last = () => streams[streams.length - 1];
  window.__readAloud = {
    status() {
      const s = last();
      return JSON.stringify(s
        ? { streams: streams.length, http: s.http, bytes: s.bytes, done: s.done, error: s.error }
        : { streams: 0 });
    },
    // Wait up to `seconds` for the newest stream to finish, then report.
    async wait(seconds = 30) {
      const end = Date.now() + seconds * 1000;
      while (Date.now() < end && !(last()?.done || last()?.error)) await new Promise(r => setTimeout(r, 500));
      return this.status();
    },
    // Hand the raw stream to the browser's normal download.
    save(name) {
      const s = last();
      if (!s || !s.done) return 'not finished: ' + this.status();
      const a = document.createElement('a');
      a.href = URL.createObjectURL(new Blob(s.chunks, { type: 'application/octet-stream' }));
      a.download = name;
      document.body.appendChild(a);
      a.click();
      a.remove();
      setTimeout(() => URL.revokeObjectURL(a.href), 60000);
      return 'saving ' + name + ' (' + s.bytes + ' bytes)';
    },
    // Stop playback first, then call this to put the page back to normal.
    remove() {
      window.fetch = realFetch;
      AudioBufferSourceNode.prototype.start = realStart;
      delete window.__readAloud;
      return 'removed';
    },
  };
  return 'installed';
})()
