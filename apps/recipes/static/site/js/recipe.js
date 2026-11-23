/* Рецепт беті: порция бойынша мөлшерді есептеу, таймерлер, ингредиент тізімі.
   Таза функциялар (scaleLine, parseDurations ...) Node-та тестіленеді. */
(function (global, factory) {
  if (typeof module === 'object' && module.exports) module.exports = factory(global);
  else global.RBRecipe = factory(global);
})(typeof window !== 'undefined' ? window : globalThis, function (global) {
  'use strict';

  /* ===================== мөлшерді есептеу ===================== */
  const FR = { '½': 0.5, '¼': 0.25, '¾': 0.75, '⅓': 1 / 3, '⅔': 2 / 3 };
  const NUM = '(?:\\d+\\s+\\d\\/\\d|\\d+\\/\\d+|\\d+(?:[.,]\\d+)?[½¼¾⅓⅔]?|[½¼¾⅓⅔])';
  const QTY_RE = new RegExp('(^|\\+\\s*)(' + NUM + ')(?:\\s*[-–]\\s*(' + NUM + '))?(?=\\s|$)', 'g');
  const STEPS = [[0, ''], [0.25, '¼'], [1 / 3, '⅓'], [0.5, '½'], [2 / 3, '⅔'], [0.75, '¾'], [1, '']];

  function toNumber(token) {
    const t = token.trim(); let m;
    if ((m = t.match(/^(\d+)\s+(\d)\/(\d)$/))) return +m[1] + (+m[2]) / (+m[3]);
    if ((m = t.match(/^(\d+)\/(\d+)$/))) return (+m[1]) / (+m[2]);
    if ((m = t.match(/^(\d+(?:[.,]\d+)?)([½¼¾⅓⅔])?$/))) return parseFloat(m[1].replace(',', '.')) + (m[2] ? FR[m[2]] : 0);
    if (FR[t] !== undefined) return FR[t];
    return NaN;
  }

  function formatQty(n) {
    if (!isFinite(n) || n <= 0) return String(n);
    if (n >= 10) return String(Math.round(n));
    const whole = Math.floor(n), frac = n - whole;
    let best = STEPS[0], bd = Infinity;
    STEPS.forEach((s) => { const d = Math.abs(frac - s[0]); if (d < bd) { bd = d; best = s; } });
    if (bd <= 0.06) {
      const w = whole + (best[0] === 1 ? 1 : 0);
      if (w === 0 && !best[1]) return String(Math.round(n * 100) / 100).replace('.', ',');
      return (w ? String(w) : '') + best[1];
    }
    return String(Math.round(n * 10) / 10).replace('.', ',');
  }

  function scaleLine(line, factor) {
    if (factor === 1) return line;
    return line.replace(QTY_RE, function (m, pre, a, b) {
      const na = toNumber(a); if (isNaN(na)) return m;
      let out = pre + formatQty(na * factor);
      if (b) { const nb = toNumber(b); if (isNaN(nb)) return m; out += '–' + formatQty(nb * factor); }
      return out;
    });
  }

  /* ===================== таймер ұзақтығы ===================== */
  const DUR_RE = /(\d+(?:[.,]\d+)?)(?:\s*[-–]\s*(\d+(?:[.,]\d+)?))?\s*(сағат|сағ|минут|мин|секунд|сек)[а-яәіңғүұқөһё]*/gi;

  function parseDurations(text) {
    const out = []; let m; DUR_RE.lastIndex = 0;
    while ((m = DUR_RE.exec(text)) && out.length < 3) {
      const value = parseFloat((m[2] || m[1]).replace(',', '.'));
      const unit = m[3].toLowerCase();
      const mult = unit.indexOf('сағ') === 0 ? 3600 : (unit.indexOf('сек') === 0 ? 1 : 60);
      out.push({ seconds: Math.round(value * mult), label: m[0].trim() });
    }
    return out;
  }

  function formatTime(sec) {
    const s = Math.max(0, Math.round(sec)), h = Math.floor(s / 3600), m = Math.floor((s % 3600) / 60), r = s % 60;
    const two = (x) => (x < 10 ? '0' : '') + x;
    return (h ? h + ':' + two(m) : m) + ':' + two(r);
  }
  function shortLabel(sec) { return sec >= 3600 ? (Math.round(sec / 360) / 10) + ' сағ' : Math.round(sec / 60) + ' мин'; }

  /* ===================== DOM ===================== */
  function init() {
    const doc = global.document, $ = (s, r) => (r || doc).querySelector(s), $$ = (s, r) => Array.from((r || doc).querySelectorAll(s));
    const meta = $('[data-recipe]'); if (!meta) return;
    const recipeId = meta.dataset.id;
    const toast = (m, t) => { if (global.RB) global.RB.toast(m, t); };

    /* --- порция --- */
    const box = $('#servings'), valEl = $('#servings-val'), hint = $('#scale-hint'), factorEl = $('#scale-factor');
    const base = Number(box.dataset.base) || 1; let current = base;
    const items = $$('#ingredients li');
    function apply(n, animate) {
      current = Math.min(50, Math.max(1, n)); const factor = current / base;
      valEl.textContent = current;
      if (animate) { valEl.classList.remove('bump'); void valEl.offsetWidth; valEl.classList.add('bump'); }
      items.forEach((li) => {
        const txt = $('.txt', li), next = scaleLine(li.dataset.raw, factor);
        if (txt.textContent !== next) { txt.textContent = next; if (animate) { txt.classList.remove('flash'); void txt.offsetWidth; txt.classList.add('flash'); } }
      });
      hint.hidden = current === base; factorEl.textContent = '×' + formatQty(factor);
      $('[data-dir="-1"]', box).disabled = current <= 1; $('[data-dir="1"]', box).disabled = current >= 50;
    }
    box.addEventListener('click', (e) => { const b = e.target.closest('.step-btn'); if (b) apply(current + Number(b.dataset.dir), true); });
    $('#scale-reset').addEventListener('click', () => apply(base, true));
    apply(base, false);

    /* --- ингредиент белгілері (жергілікті сақталады) --- */
    const CK = 'rb-checked-' + recipeId; let checked = [];
    try { checked = JSON.parse(localStorage.getItem(CK)) || []; } catch (e) { checked = []; }
    items.forEach((li, i) => {
      const cb = $('input', li); cb.checked = checked.indexOf(i) !== -1;
      cb.addEventListener('change', () => {
        checked = checked.filter((x) => x !== i); if (cb.checked) checked.push(i);
        try { localStorage.setItem(CK, JSON.stringify(checked)); } catch (e) { /* ештеңе */ }
      });
    });

    /* --- таймерлер --- */
    const dock = $('#timer-dock'), timers = []; let audio = null, baseTitle = doc.title;
    function beep() {
      try {
        audio = audio || new (global.AudioContext || global.webkitAudioContext)();
        [0, 0.28, 0.56].forEach((d) => {
          const o = audio.createOscillator(), g = audio.createGain(); o.frequency.value = 880; o.type = 'sine';
          g.gain.setValueAtTime(0.0001, audio.currentTime + d); g.gain.exponentialRampToValueAtTime(0.25, audio.currentTime + d + 0.03);
          g.gain.exponentialRampToValueAtTime(0.0001, audio.currentTime + d + 0.22);
          o.connect(g); g.connect(audio.destination); o.start(audio.currentTime + d); o.stop(audio.currentTime + d + 0.25);
        });
      } catch (e) { /* дыбыс қолдау жоқ */ }
      if (global.navigator.vibrate) global.navigator.vibrate([200, 100, 200]);
    }
    function unlockAudio() { try { audio = audio || new (global.AudioContext || global.webkitAudioContext)(); if (audio.state === 'suspended') audio.resume(); } catch (e) { /* ештеңе */ } }
    function restoreTitle() { if (!timers.some((t) => t.done)) doc.title = baseTitle; }
    function startTimer(name, seconds) {
      if (timers.length >= 4) { toast('Бір мезгілде 4 таймерден артық болмайды', 'info'); return; }
      unlockAudio();
      const t = { name, remaining: seconds, end: Date.now() + seconds * 1000, running: true, done: false };
      const el = doc.createElement('div'); el.className = 'timer glass';
      el.innerHTML = '<span class="timer-label"></span><span class="timer-time"></span>' +
        '<button type="button" class="icon-btn" data-act="toggle" aria-label="Тоқтата тұру">⏸</button>' +
        '<button type="button" class="icon-btn" data-act="close" aria-label="Жабу">✕</button>';
      $('.timer-label', el).textContent = '⏲ ' + name; t.el = el; t.timeEl = $('.timer-time', el); t.btn = $('[data-act="toggle"]', el);
      t.timeEl.textContent = formatTime(seconds); dock.appendChild(el); timers.push(t);
      el.addEventListener('click', (e) => {
        const act = e.target.closest('[data-act]'); if (!act) return;
        if (act.dataset.act === 'close') { timers.splice(timers.indexOf(t), 1); el.remove(); restoreTitle(); return; }
        if (t.done) return;
        if (t.running) { t.running = false; t.btn.textContent = '▶'; } else { t.running = true; t.end = Date.now() + t.remaining * 1000; t.btn.textContent = '⏸'; }
      });
      toast('Таймер басталды: ' + name, 'success');
    }
    global.setInterval(function () {
      timers.forEach((t) => {
        if (!t.running || t.done) return;
        t.remaining = Math.max(0, Math.ceil((t.end - Date.now()) / 1000)); t.timeEl.textContent = formatTime(t.remaining);
        if (t.remaining === 0) {
          t.done = true; t.running = false; t.el.classList.add('done'); t.btn.remove(); beep(); doc.title = '⏰ ' + t.name + ' — дайын!';
          toast('Таймер аяқталды: ' + t.name, 'success', 6000);
        }
      });
    }, 250);

    /* қадамдардағы «15 минут» т.б. – автоматты таймер батырмалары */
    $$('#steps li').forEach((li) => {
      const text = $('.step-text', li), wrap = doc.createElement('div'); wrap.className = 'step-body';
      li.insertBefore(wrap, text); wrap.appendChild(text);
      const found = parseDurations(li.dataset.raw);
      if (found.length) {
        const row = doc.createElement('div'); row.className = 'step-timers';
        found.forEach((d) => {
          const b = doc.createElement('button'); b.type = 'button'; b.className = 'timer-chip'; b.textContent = '⏲ ' + shortLabel(d.seconds);
          b.title = d.label + ' – таймерді бастау'; b.addEventListener('click', () => startTimer(shortLabel(d.seconds) + ' · ' + (li.dataset.raw.slice(0, 22) + '…'), d.seconds));
          row.appendChild(b);
        });
        wrap.appendChild(row);
      }
    });
    $('#manual-timer').addEventListener('submit', (e) => {
      e.preventDefault(); const min = Number($('#manual-min').value);
      if (!(min >= 1 && min <= 600)) { toast('Минутты 1–600 аралығында енгізіңіз', 'error'); return; }
      startTimer(min + ' мин', Math.round(min * 60));
    });
    doc.addEventListener('visibilitychange', () => { if (!doc.hidden) restoreTitle(); });
  }

  if (global.document) {
    if (global.document.readyState === 'loading') global.document.addEventListener('DOMContentLoaded', init); else init();
  }
  return { scaleLine, formatQty, toNumber, parseDurations, formatTime };
});
