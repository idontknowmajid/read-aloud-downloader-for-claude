// Loudness of sample.mp3 in 96 equal slices.
const peaks = [11,78,94,34,6,4,4,4,4,66,25,59,61,55,88,50,12,20,48,22,58,54,41,43,29,11,17,91,76,67,31,36,63,32,11,31,27,16,45,36,30,34,48,27,17,7,4,17,100,94,42,39,50,33,19,18,8,4,44,71,47,64,66,29,42,23,65,31,11,4,4,4,36,78,22,79,49,44,32,60,59,17,42,58,35,42,57,26,34,39,52,83,35,5,4,4];
const $ = (id) => document.getElementById(id);
const audio = $('audio'), wave = $('wave'), play = $('play');
const box = document.querySelector('.player');
const words = [...document.querySelectorAll('#words span')];
const length = () => audio.duration || 9;

const bars = peaks.map((p) => {
  const bar = document.createElement('i');
  bar.style.height = p + '%';
  wave.append(bar);
  return bar;
});

function draw() {
  const t = audio.currentTime;
  bars.forEach((b, i) => b.classList.toggle('past', t > 0 && i / bars.length < t / length()));
  words.forEach((w) => w.classList.toggle('on', t >= +w.dataset.from));
  wave.setAttribute('aria-valuenow', t.toFixed(1));
  wave.setAttribute('aria-valuetext', `${t.toFixed(1)} of ${length().toFixed(1)} seconds`);
  if (!audio.paused) requestAnimationFrame(draw);
}
function seek(t) {
  audio.currentTime = Math.min(Math.max(t, 0), length());
  box.classList.add('playing');
  draw();
}

play.addEventListener('click', () => (audio.paused ? audio.play() : audio.pause()));
audio.addEventListener('play', () => {
  box.classList.add('playing', 'running');
  play.setAttribute('aria-label', 'Pause sample');
  draw();
});
audio.addEventListener('pause', () => {
  box.classList.remove('running');
  play.setAttribute('aria-label', 'Play sample');
});
audio.addEventListener('seeked', draw);
audio.addEventListener('ended', () => {
  audio.currentTime = 0;
  box.classList.remove('playing');
});
wave.addEventListener('click', (e) => {
  const r = wave.getBoundingClientRect();
  seek(((e.clientX - r.left) / r.width) * length());
});
wave.addEventListener('keydown', (e) => {
  const step = { ArrowRight: 1, ArrowUp: 1, ArrowLeft: -1, ArrowDown: -1 }[e.key];
  if (step) { e.preventDefault(); seek(audio.currentTime + step); }
});

for (const button of document.querySelectorAll('.copy')) {
  button.addEventListener('click', async () => {
    const code = button.parentElement.querySelector('code');
    try {
      await navigator.clipboard.writeText(code.textContent);
      button.textContent = 'Copied';
    } catch {
      getSelection().selectAllChildren(code);
      button.textContent = 'Selected';
    }
    setTimeout(() => (button.textContent = 'Copy'), 1800);
  });
}
