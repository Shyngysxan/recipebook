/* Recipebook – ортақ JS: тақырып, хабарламалар, таңдаулылар, жақында қаралғандар */
(function () {
  'use strict';
  const $ = (s, r) => (r || document).querySelector(s);
  const $$ = (s, r) => Array.from((r || document).querySelectorAll(s));
  const body = document.body;
  const csrf = () => { const m = document.querySelector('meta[name="csrf-token"]'); return m ? m.content : ''; };

  /* ---------- хабарламалар (toast) ---------- */
  function dismiss(el) { el.classList.add('leaving'); setTimeout(() => el.remove(), 380); }
  function toast(message, type, ms) {
    const box = $('#toasts'); if (!box) return;
    const el = document.createElement('div');
    el.className = 'toast toast-' + (type || 'info'); el.setAttribute('role', 'status'); el.textContent = message;
    box.appendChild(el); setTimeout(() => dismiss(el), ms || 3200);
  }
  $$('#toasts .toast').forEach((el, i) => setTimeout(() => dismiss(el), 4200 + i * 400));

  /* ---------- жарық / қараңғы тақырып ---------- */
  const root = document.documentElement;
  const prefersDark = () => window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches;
  function isDark() { const t = root.getAttribute('data-theme'); return t === 'dark' || (t === 'auto' && prefersDark()); }
  const themeBtn = $('#theme-toggle');
  if (themeBtn) themeBtn.addEventListener('click', () => {
    const next = isDark() ? 'light' : 'dark';
    root.setAttribute('data-theme', next);
    try { localStorage.setItem('rb-theme', next); } catch (e) { /* жеке режим */ }
  });

  /* ---------- навигация: айналдырғанда көлеңке ---------- */
  const nav = $('#nav');
  if (nav) { const onScroll = () => nav.classList.toggle('scrolled', window.scrollY > 8); onScroll(); window.addEventListener('scroll', onScroll, { passive: true }); }

  /* ---------- таңдаулылар (серверде сақталады) ---------- */
  function goLogin() {
    toast('Таңдаулыға қосу үшін жүйеге кіріңіз', 'info');
    setTimeout(() => { location.href = body.dataset.loginUrl + '?next=' + encodeURIComponent(location.pathname + location.search); }, 900);
  }
  function setFav(id, on) {
    $$('.fav-btn[data-id="' + id + '"]').forEach((b) => {
      b.classList.toggle('on', on); b.setAttribute('aria-pressed', on ? 'true' : 'false');
      if (on) { b.classList.remove('pop'); void b.offsetWidth; b.classList.add('pop'); }
      const label = b.querySelector('.fav-label'); if (label) label.textContent = on ? 'Таңдаулыда' : 'Таңдаулыға қосу';
    });
  }
  document.addEventListener('click', async (e) => {
    const btn = e.target.closest('.fav-btn'); if (!btn) return;
    e.preventDefault();
    if (body.dataset.auth !== '1') { goLogin(); return; }
    if (btn.dataset.busy) return; btn.dataset.busy = '1';
    const id = btn.dataset.id;
    try {
      const res = await fetch(body.dataset.favUrl.replace(/\/0\/$/, '/' + id + '/'), {
        method: 'POST', credentials: 'same-origin', headers: { 'X-CSRFToken': csrf(), 'X-Requested-With': 'XMLHttpRequest' },
      });
      if (res.status === 401) { goLogin(); return; }
      if (!res.ok) throw new Error(res.status);
      const data = await res.json();
      setFav(id, data.favorited);
      toast(data.favorited ? 'Таңдаулыға қосылды ♥' : 'Таңдаулыдан алынды', data.favorited ? 'success' : 'info');
      document.dispatchEvent(new CustomEvent('rb:fav', { detail: { id: String(id), favorited: data.favorited } }));
    } catch (err) { toast('Қате шықты, қайта көріңіз', 'error'); }
    finally { delete btn.dataset.busy; }
  });

  /* ---------- бөлісу / басып шығару ---------- */
  document.addEventListener('click', async (e) => {
    if (e.target.closest('[data-print]')) { window.print(); return; }
    if (e.target.closest('[data-share]')) {
      const url = location.href, title = document.title;
      try {
        if (navigator.share) { await navigator.share({ title, url }); return; }
        await navigator.clipboard.writeText(url); toast('Сілтеме көшірілді 🔗', 'success');
      } catch (err) { /* пайдаланушы бас тартты */ }
    }
  });

  /* ---------- жақында қаралған рецепттер (браузерде, миграциясыз) ---------- */
  const KEY = 'rb-recent', MAX = 8;
  const recent = {
    get() { try { return JSON.parse(localStorage.getItem(KEY)) || []; } catch (e) { return []; } },
    set(list) { try { localStorage.setItem(KEY, JSON.stringify(list)); } catch (e) { /* ештеңе */ } },
    push(item) { this.set([item].concat(this.get().filter((x) => x.id !== item.id)).slice(0, MAX)); },
    clear() { this.set([]); },
  };
  const meta = $('[data-recipe]');
  if (meta) recent.push({ id: meta.dataset.id, title: meta.dataset.title, url: meta.dataset.url, icon: meta.dataset.icon });

  const strip = $('#recent');
  if (strip) {
    const row = $('#recent-row');
    const render = () => {
      const items = recent.get(); strip.hidden = items.length === 0; row.textContent = '';
      items.forEach((r, i) => {
        const a = document.createElement('a'); a.className = 'recent-card glass'; a.href = r.url; a.style.animationDelay = (i * 50) + 'ms';
        const ico = document.createElement('span'); ico.className = 'recent-ico'; ico.textContent = r.icon || '🍽️';
        const t = document.createElement('span'); t.textContent = r.title;
        a.append(ico, t); row.appendChild(a);
      });
    };
    render();
    const clr = $('#recent-clear'); if (clr) clr.addEventListener('click', () => { recent.clear(); render(); });
  }

  window.RB = { $, $$, toast, csrf, recent };
})();
