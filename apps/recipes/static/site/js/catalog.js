/* Каталог: тірі іздеу, сүзгілер, шексіз айналдыру, ұсыныстар */
(function () {
  'use strict';
  const root = document.getElementById('catalog'); if (!root) return;
  const $ = (id) => document.getElementById(id);
  const grid = $('grid'), sentinel = $('sentinel'), countEl = $('count');
  const qInput = $('q'), clearBtn = $('q-clear'), suggest = $('suggest'), form = $('search-form');
  const cuisineSel = $('cuisine'), diffSel = $('difficulty'), sortSel = $('sort'), chips = $('chips'), chipFav = $('chip-fav');

  const activeCat = chips.querySelector('.chip.active[data-category]:not(#chip-fav)');
  const state = {
    q: qInput.value.trim(), category: activeCat ? activeCat.dataset.category : '',
    cuisine: cuisineSel.value, difficulty: diffSel.value, sort: sortSel.value,
    fav: chipFav.classList.contains('active'),
    page: Number(root.dataset.page) || 1, hasNext: root.dataset.hasNext === '1', loading: false,
  };
  clearBtn.hidden = !state.q;

  function params(page) {
    const p = new URLSearchParams();
    if (state.q) p.set('q', state.q);
    if (state.category) p.set('category', state.category);
    if (state.cuisine) p.set('cuisine', state.cuisine);
    if (state.difficulty) p.set('difficulty', state.difficulty);
    if (state.sort && state.sort !== 'new') p.set('sort', state.sort);
    if (state.fav) p.set('fav', '1');
    if (page > 1) p.set('page', page);
    return p;
  }
  function syncUrl() { const qs = params(1).toString(); history.replaceState(null, '', location.pathname + (qs ? '?' + qs : '')); }

  let controller = null, seq = 0;
  async function load(reset) {
    if (state.loading && !reset) return;
    if (reset) { if (controller) controller.abort(); state.page = 1; grid.innerHTML = '<div class="skeleton"></div>'.repeat(6); sentinel.hidden = true; }
    else state.page += 1;
    const my = ++seq, page = state.page;
    controller = new AbortController(); state.loading = true;
    try {
      const res = await fetch(root.dataset.url + '?' + params(page), { signal: controller.signal, credentials: 'same-origin', headers: { 'X-Requested-With': 'XMLHttpRequest' } });
      if (!res.ok) throw new Error(res.status);
      const data = await res.json();
      if (my !== seq) return;
      if (reset) grid.innerHTML = data.html; else grid.insertAdjacentHTML('beforeend', data.html);
      state.hasNext = data.has_next; if (data.count !== null) countEl.textContent = data.count + ' рецепт табылды'; sentinel.hidden = !state.hasNext;
      if (reset) syncUrl();
    } catch (err) {
      if (err.name === 'AbortError') return;
      if (window.RB) window.RB.toast('Жүктеу қатесі. Қайта көріңіз.', 'error');
      if (reset) grid.innerHTML = ''; else state.page -= 1;
    } finally {
      if (my === seq) { state.loading = false; if (io) { io.unobserve(sentinel); io.observe(sentinel); } }
    }
  }

  /* шексіз айналдыру */
  const io = 'IntersectionObserver' in window
    ? new IntersectionObserver((entries) => { if (entries[0].isIntersecting && state.hasNext && !state.loading) load(false); }, { rootMargin: '320px' })
    : null;
  if (io) io.observe(sentinel);

  /* тірі іздеу (debounce) */
  const debounce = (fn, ms) => { let t; return (...a) => { clearTimeout(t); t = setTimeout(() => fn(...a), ms); }; };
  const liveSearch = debounce(() => { state.q = qInput.value.trim(); clearBtn.hidden = !state.q; load(true); }, 350);
  qInput.addEventListener('input', () => { clearBtn.hidden = !qInput.value.trim(); liveSearch(); suggestSoon(); });
  clearBtn.addEventListener('click', () => { qInput.value = ''; state.q = ''; clearBtn.hidden = true; hideSuggest(); load(true); qInput.focus(); });
  form.addEventListener('submit', (e) => { e.preventDefault(); hideSuggest(); state.q = qInput.value.trim(); load(true); });

  /* ұсыныстар (autocomplete) */
  let sIndex = -1, sSeq = 0;
  function hideSuggest() { suggest.hidden = true; suggest.textContent = ''; sIndex = -1; }
  async function showSuggest() {
    const q = qInput.value.trim(); if (q.length < 2) { hideSuggest(); return; }
    const my = ++sSeq;
    try {
      const res = await fetch(root.dataset.suggestUrl + '?q=' + encodeURIComponent(q), { credentials: 'same-origin' });
      const data = await res.json(); if (my !== sSeq) return;
      suggest.textContent = ''; sIndex = -1;
      if (!data.results.length) { suggest.hidden = true; return; }
      data.results.forEach((r) => {
        const li = document.createElement('li'), a = document.createElement('a'); a.href = r.url;
        const i = document.createElement('span'); i.textContent = r.icon; const t = document.createElement('span'); t.textContent = r.title;
        a.append(i, t); li.appendChild(a); suggest.appendChild(li);
      });
      suggest.hidden = false;
    } catch (e) { hideSuggest(); }
  }
  const suggestSoon = debounce(showSuggest, 250);
  qInput.addEventListener('keydown', (e) => {
    const links = Array.from(suggest.querySelectorAll('a'));
    if (e.key === 'Escape') { hideSuggest(); return; }
    if (!links.length || suggest.hidden) return;
    if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
      e.preventDefault(); sIndex = (sIndex + (e.key === 'ArrowDown' ? 1 : -1) + links.length) % links.length;
      links.forEach((l, i) => l.classList.toggle('active', i === sIndex));
    } else if (e.key === 'Enter' && sIndex >= 0) { e.preventDefault(); location.href = links[sIndex].href; }
  });
  document.addEventListener('click', (e) => { if (!form.contains(e.target)) hideSuggest(); });

  /* санат чиптері */
  chips.addEventListener('click', (e) => {
    const chip = e.target.closest('.chip'); if (!chip) return;
    if (chip === chipFav) { state.fav = !state.fav; chipFav.classList.toggle('active', state.fav); load(true); return; }
    const value = chip.dataset.category;
    state.category = (chip.classList.contains('active') && value) ? '' : value;
    chips.querySelectorAll('.chip[data-category]').forEach((c) => c.classList.toggle('active', c.dataset.category === state.category));
    load(true);
  });
  cuisineSel.addEventListener('change', () => { state.cuisine = cuisineSel.value; load(true); });
  diffSel.addEventListener('change', () => { state.difficulty = diffSel.value; load(true); });
  sortSel.addEventListener('change', () => { state.sort = sortSel.value; load(true); });

  /* «Таңдаулылар» көрінісінде жүректі алса – карточка жоғалады */
  document.addEventListener('rb:fav', (e) => {
    if (!state.fav || e.detail.favorited) return;
    const card = grid.querySelector('.card[data-id="' + e.detail.id + '"]'); if (!card) return;
    card.classList.add('removing');
    setTimeout(() => { card.remove(); if (!grid.querySelector('.card')) load(true); else { const n = grid.querySelectorAll('.card').length; countEl.textContent = n + (state.hasNext ? '+' : '') + ' рецепт табылды'; } }, 380);
  });
})();
