// GlyphGossip BBS client
(() => {
  const ASCII_LOGO = String.raw`
   ▄████  ██▓  ▓██   ██▓ ██▓███   ██░ ██   ▄████   ▒█████    ██████   ██████  ██▓ ██▓███
  ██▒ ▀█▒▓██▒   ▒██  ██▒▓██░  ██▒▓██░ ██▒ ██▒ ▀█▒ ▒██▒  ██▒▒██    ▒ ▒██    ▒ ▓██▒▓██░  ██▒
 ▒██░▄▄▄░▒██░    ▒██ ██░▓██░ ██▓▒▒██▀▀██░▒██░▄▄▄░ ▒██░  ██▒░ ▓██▄   ░ ▓██▄   ▒██▒▓██░ ██▓▒
 ░▓█  ██▓▒██░    ░ ▐██▓░▒██▄█▓▒ ▒░▓█ ░██ ░▓█  ██▓ ▒██   ██░  ▒   ██▒  ▒   ██▒░██░▒██▄█▓▒ ▒
 ░▒▓███▀▒░██████▒░ ██▒▓░▒██▒ ░  ░░▓█▒░██▓░▒▓███▀▒ ░ ████▓▒░▒██████▒▒▒██████▒▒░██░▒██▒ ░  ░
   ─── B B S ─────  a whisper on the wire  ──── since 1987 ────  NODE-07  ──── 2400 baud
`;

  const state = {
    currentBoard: null,      // {id, name, tag}
    currentThread: null,     // {id, title}
    sort: 'latest',
    boardsSortDesc: true,
    boardsCache: [],
  };

  const $ = (id) => document.getElementById(id);
  const el = (tag, cls, txt) => {
    const e = document.createElement(tag);
    if (cls) e.className = cls;
    if (txt !== undefined) e.textContent = txt;
    return e;
  };

  const escapeHtml = (s) => (s || '').replace(/[&<>"']/g, c => (
    {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]
  ));

  function fmtDate(iso) {
    if (!iso) return '-';
    try {
      const d = new Date(iso);
      const pad = n => String(n).padStart(2, '0');
      return `${d.getFullYear()}-${pad(d.getMonth()+1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}`;
    } catch { return iso; }
  }

  // ---- Header clock ----
  function tickClock() {
    const d = new Date();
    const pad = n => String(n).padStart(2, '0');
    $('clock-date').textContent = `${d.getFullYear()}-${pad(d.getMonth()+1)}-${pad(d.getDate())}`;
    $('clock-time').textContent = `${pad(d.getHours())}:${pad(d.getMinutes())}:${pad(d.getSeconds())}`;
  }
  setInterval(tickClock, 1000); tickClock();

  // Random node id
  const nodeNum = String(Math.floor(Math.random() * 30) + 1).padStart(2, '0');
  $('node-id').textContent = `NODE-${nodeNum}`;

  $('ansi-logo').textContent = ASCII_LOGO;

  // ---- View switching ----
  function showView(name) {
    document.querySelectorAll('.view').forEach(v => v.classList.remove('active'));
    $(`view-${name}`).classList.add('active');
    renderBreadcrumbs();
  }

  function renderBreadcrumbs() {
    const c = $('breadcrumbs');
    c.innerHTML = '';
    const main = el('span', 'crumb', 'MAIN');
    main.onclick = () => { state.currentBoard = null; state.currentThread = null; loadBoards(); showView('boards'); };
    c.appendChild(main);
    if (state.currentBoard) {
      c.appendChild(el('span', 'crumb sep', ' >> '));
      const b = el('span', 'crumb', state.currentBoard.tag);
      b.onclick = () => { state.currentThread = null; loadThreads(); showView('threads'); };
      c.appendChild(b);
    }
    if (state.currentThread) {
      c.appendChild(el('span', 'crumb sep', ' >> '));
      const t = el('span', 'crumb', truncate(state.currentThread.title, 40));
      c.appendChild(t);
    }
  }

  function truncate(s, n) { return (s.length > n) ? s.slice(0, n-1) + '…' : s; }

  // ---- Boards ----
  async function loadBoards() {
    try {
      const r = await fetch('/api/boards');
      const d = await r.json();
      state.boardsCache = d.boards;
      renderBoards();
    } catch (e) {
      console.error('Failed to load boards:', e);
    }
  }

  function renderBoards() {
    const tbody = document.querySelector('#boards-table tbody');
    tbody.innerHTML = '';
    let list = [...state.boardsCache];
    list.sort((a,b) => state.boardsSortDesc
      ? b.last_activity.localeCompare(a.last_activity)
      : a.last_activity.localeCompare(b.last_activity));
    list.forEach(b => {
      const tr = el('tr');
      tr.innerHTML = `
        <td class="tag-cell">[${escapeHtml(b.tag)}]</td>
        <td class="c-cyan">${escapeHtml(b.name)}</td>
        <td class="c-muted">${escapeHtml(b.description)}</td>
        <td class="num">${b.thread_count}</td>
        <td class="num">${b.post_count}</td>
        <td>${fmtDate(b.last_activity)}</td>`;
      tr.onclick = () => {
        state.currentBoard = { id: b.id, name: b.name, tag: b.tag };
        state.currentThread = null;
        loadThreads();
        showView('threads');
      };
      tbody.appendChild(tr);
    });
    $('sort-ind').textContent = state.boardsSortDesc ? '▼' : '▲';
  }

  $('sort-lastactivity').onclick = () => { state.boardsSortDesc = !state.boardsSortDesc; renderBoards(); };
  $('btn-refresh-boards').onclick = loadBoards;

  // ---- Threads ----
  async function loadThreads() {
    if (!state.currentBoard) return;
    try {
      const r = await fetch(`/api/boards/${state.currentBoard.id}/threads?sort=${state.sort}`);
      const d = await r.json();
      $('threads-title').textContent = `-- ${d.board_name} [${d.board_tag}] --`;
      const tbody = document.querySelector('#threads-table tbody');
      tbody.innerHTML = '';
      d.threads.forEach((t, i) => {
        const tr = el('tr');
        const pinned = t.pinned ? '<span class="pinned-mark">[*]</span>' : '';
        tr.innerHTML = `
          <td class="num">${i+1}</td>
          <td>${pinned}<span class="c-cyan">${escapeHtml(t.title)}</span></td>
          <td class="c-yellow">${escapeHtml(t.author)}</td>
          <td class="num">${t.reply_count}</td>
          <td class="num">${t.view_count}</td>
          <td>${fmtDate(t.last_reply_at)}</td>`;
        tr.onclick = () => { state.currentThread = { id: t.id, title: t.title }; loadThread(); showView('thread'); };
        tbody.appendChild(tr);
      });
    } catch (e) {
      console.error('Failed to load threads:', e);
    }
  }

  document.querySelectorAll('.sort-btn').forEach(btn => {
    btn.onclick = () => {
      document.querySelectorAll('.sort-btn').forEach(b => b.classList.remove('active'));
      btn.classList.add('active');
      state.sort = btn.dataset.sort;
      loadThreads();
    };
  });

  $('btn-new-thread').onclick = () => openCompose('new');

  // ---- Thread detail ----
  async function loadThread() {
    if (!state.currentThread) return;
    try {
      const r = await fetch(`/api/threads/${state.currentThread.id}`);
      if (!r.ok) return;
      const d = await r.json();
      $('thread-title-detail').textContent = `\u00bb ${d.thread.title} \u00ab`;
      $('thread-meta-detail').textContent = `Started by ${d.thread.author} on ${fmtDate(d.thread.created_at)} | ${d.thread.reply_count} replies | ${d.thread.view_count} views`;
      const wrap = $('posts-container');
      wrap.innerHTML = '';
      d.posts.forEach(p => wrap.appendChild(renderPost(p)));
    } catch (e) {
      console.error('Failed to load thread:', e);
    }
  }

  function renderPost(p) {
    const card = el('div', 'post-card');
    card.dataset.postId = p.id;
    const border = '\u2500'.repeat(60);
    card.innerHTML = `
      <div class="post-top-border">\u250c${border}\u2510</div>
      <div class="post-header">
        <div>
          <span class="post-author">\u00bb ${escapeHtml(p.author)} \u00ab</span>
          <span class="post-num">#${String(p.post_number).padStart(3,'0')}</span>
        </div>
        <div>
          <span class="post-time">${fmtDate(p.created_at)}</span>
          <button class="term-btn" title="Delete post" style="border-color:var(--red);color:var(--red);margin-left:8px;">[X]</button>
        </div>
      </div>
      <div class="post-body">${escapeHtml(p.body)}</div>
      <div class="post-top-border">\u2514${border}\u2518</div>`;
    card.querySelector('button').onclick = (ev) => { ev.stopPropagation(); deletePost(p.id, card); };
    return card;
  }

  async function deletePost(id, card) {
    if (!confirm('PURGE THIS TRANSMISSION? [Y/N]')) return;
    try {
      const r = await fetch(`/api/posts/${id}`, { method: 'DELETE' });
      if (r.status === 204) {
        card.classList.add('purging');
        const flash = el('div', 'new-post-flash', '>> PURGING... <<');
        card.appendChild(flash);
        setTimeout(() => {
          // if first post deleted, thread is gone; go back
          if (card.parentElement && card.parentElement.children.length === 1) {
            state.currentThread = null;
            loadThreads(); showView('threads');
          } else {
            card.remove();
            loadThread();
          }
        }, 700);
      }
    } catch (e) {
      console.error('Failed to delete post:', e);
    }
  }

  $('btn-back-threads').onclick = () => { state.currentThread = null; showView('threads'); loadThreads(); };
  $('btn-reply').onclick = () => openCompose('reply');

  // ---- Compose ----
  let composeMode = 'new';
  function openCompose(mode) {
    composeMode = mode;
    $('subject-row').style.display = (mode === 'new') ? '' : 'none';
    $('f-subject').value = '';
    $('f-author').value = localStorage.getItem('gg_handle') || '';
    $('f-body').value = '';
    $('compose-status').textContent = '';
    updateCharCount();
    $('compose-overlay').classList.remove('hidden');
    setTimeout(() => (mode === 'new' ? $('f-subject') : $('f-author')).focus(), 50);
  }

  function closeCompose() { $('compose-overlay').classList.add('hidden'); }
  $('btn-abort').onclick = closeCompose;
  document.addEventListener('keydown', (e) => { if (e.key === 'Escape') closeCompose(); });

  function updateCharCount() {
    const n = $('f-body').value.length;
    const counter = $('char-count');
    counter.textContent = `[${n}/2000]`;
    counter.classList.toggle('warn', n > 1800);
  }
  $('f-body').addEventListener('input', updateCharCount);

  $('btn-transmit').onclick = async () => {
    const author = $('f-author').value.trim();
    const body = $('f-body').value.trim();
    if (!author || !body) { $('compose-status').textContent = 'ERR: missing fields'; return; }
    if (composeMode === 'new') {
      const title = $('f-subject').value.trim();
      if (!title) { $('compose-status').textContent = 'ERR: subject required'; return; }
    }
    localStorage.setItem('gg_handle', author);

    // spinner - use plain ASCII hyphen to avoid encoding issues
    let i = 0;
    const frames = ['|', '/', '-', '\\'];
    const st = $('compose-status');
    const spinInt = setInterval(() => { st.textContent = `SENDING... ${frames[i++ % 4]}`; }, 120);

    try {
      let r;
      if (composeMode === 'new') {
        r = await fetch(`/api/boards/${state.currentBoard.id}/threads`, {
          method: 'POST', headers: {'Content-Type':'application/json'},
          body: JSON.stringify({ title: $('f-subject').value.trim(), author, body }),
        });
      } else {
        r = await fetch(`/api/threads/${state.currentThread.id}/posts`, {
          method: 'POST', headers: {'Content-Type':'application/json'},
          body: JSON.stringify({ author, body }),
        });
      }
      clearInterval(spinInt);
      if (r.ok) {
        st.textContent = 'MESSAGE POSTED OK';
        st.style.color = 'var(--accent)';
        const savedMode = composeMode;
        setTimeout(() => {
          st.style.color = '';
          closeCompose();
          if (savedMode === 'new') { load