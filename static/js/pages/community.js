/* FitLog — community.js */

let allFeed = [], currentFilter = 'all';

const typeIcons = { meal:'🍽', workout:'💪', badge:'🏆', level_up:'⭐', challenge_created:'🏅', challenge_join:'🏅', friend_request:'👋', friend_accept:'🤝', joined:'🎉', plan:'📅' };

function setFilter(f, btn) {
  currentFilter = f;
  document.querySelectorAll('.act-btn').forEach(b=>b.classList.remove('active'));
  btn.classList.add('active');
  renderFeed();
}

async function loadFeed() {
  document.getElementById('feed-list').innerHTML = '<div class="loading-state"><div class="spinner"></div> Loading…</div>';
  try {
    allFeed = await api('GET','/api/feed');
    renderFeed();
  } catch(e) { document.getElementById('feed-list').innerHTML='<div class="empty-state"><div class="icon">🌐</div>Could not load feed.</div>'; }
}

function renderFeed() {
  const filtered = currentFilter==='all' ? allFeed : allFeed.filter(f=>f.activity_type.startsWith(currentFilter));
  const el = document.getElementById('feed-list');
  if (!filtered.length) { el.innerHTML='<div class="empty-state"><div class="icon">🌐</div>Nothing here yet. Add friends and complete activities!</div>'; return; }
  el.innerHTML = filtered.map(item=>{
    const icon = typeIcons[item.activity_type] || '📌';
    const who = item.name || item.email || 'Someone';
    return `<div class="feed-item">
      <div class="feed-type-icon">${icon}</div>
      <div class="avatar" style="width:34px;height:34px;font-size:.78rem;">${initials(item.name,item.email)}</div>
      <div class="feed-body">
        <div class="feed-header"><strong>${escHtml(who)}</strong> ${escHtml(item.description)}</div>
        <div class="feed-time">${timeAgo(item.created_at)}</div>
      </div>
    </div>`;
  }).join('');
}

setInterval(loadFeed, 30000);
loadFeed();
