/* FitLog — friends.js */

let searchTimer;

async function loadAll() {
  await Promise.all([loadFriends(), loadCompetitive()]);
}

async function loadFriends() {
  const data = await api('GET','/api/friends');
  const pending = data.filter(f=>f.status==='pending');
  const accepted = data.filter(f=>f.status==='accepted');
  document.getElementById('friends-count').textContent = accepted.length + ' friends';

  // Pending requests
  const pList = document.getElementById('pending-list');
  if (!pending.length) {
    pList.innerHTML = '<div class="empty-state" style="padding:1rem 0;"><div class="text-sm">No pending requests</div></div>';
  } else {
    pList.innerHTML = pending.map(f=>`
      <div class="user-card">
        <div class="avatar">${initials(f.name,f.email)}</div>
        <div class="user-info">
          <div class="user-name">${escHtml(f.name||f.email)}</div>
          <div class="user-meta">Lv.${f.level||1} · Sent you a request</div>
        </div>
        <button class="btn btn-primary btn-sm" onclick="respond(${f.request_id},'accept')">Accept</button>
        <button class="btn btn-secondary btn-sm" onclick="respond(${f.request_id},'reject')">Decline</button>
      </div>`).join('');
  }

  // Friends list
  const fList = document.getElementById('friends-list');
  if (!accepted.length) {
    fList.innerHTML = '<div class="empty-state"><div class="icon">👥</div><div>No friends yet.</div><div class="text-xs mt-1">Search and send requests above!</div></div>';
  } else {
    fList.innerHTML = accepted.map(f=>`
      <div class="user-card">
        <div class="avatar">${initials(f.name,f.email)}</div>
        <div class="user-info">
          <div class="user-name">${escHtml(f.name||f.email)}</div>
          <div class="user-meta">🔥${f.current_streak_workout||0} workout · 🍽 ${f.current_streak_meal||0} meal streak</div>
        </div>
        <span class="level-chip">Lv.${f.level||1}</span>
        <a href="/chat-page?friend=${f.id}" class="btn btn-secondary btn-sm">💬</a>
      </div>`).join('');
  }
}

async function searchUsers() {
  clearTimeout(searchTimer);
  const q = document.getElementById('search-input').value.trim();
  if (q.length < 2) { document.getElementById('search-results').innerHTML=''; return; }
  searchTimer = setTimeout(async ()=>{
    const data = await api('GET',`/api/users/search?q=${encodeURIComponent(q)}`);
    const el = document.getElementById('search-results');
    if (!data.length) { el.innerHTML='<div class="text-xs text-muted">No users found.</div>'; return; }
    el.innerHTML = data.map(u=>{
      let btn = '';
      if (u.friendship_status === 'accepted') btn = '<span class="badge badge-green">Friends</span>';
      else if (u.friendship_status === 'pending') btn = '<span class="badge badge-orange">Pending</span>';
      else btn = `<button class="btn btn-primary btn-sm" onclick="sendRequest(${u.id},this)">+ Add</button>`;
      return `<div class="user-card">
        <div class="avatar">${initials(u.name,u.email)}</div>
        <div class="user-info"><div class="user-name">${escHtml(u.name||u.email)}</div><div class="user-meta">Lv.${u.level||1}</div></div>
        ${btn}</div>`;
    }).join('');
  }, 300);
}

async function sendRequest(fid, btn) {
  try {
    await api('POST','/api/friends/request',{friend_id:fid});
    btn.replaceWith(Object.assign(document.createElement('span'),{className:'badge badge-orange',textContent:'Pending'}));
    showToast('Friend request sent!');
  } catch(e){ showToast(e.message,'error'); }
}

async function respond(rid, action) {
  await api('PUT','/api/friends/respond',{request_id:rid,action});
  showToast(action==='accept'?'Friend added! 🤝':'Request declined.');
  await loadFriends();
}

async function loadCompetitive() {
  const events = await api('GET','/api/competitive_events');
  const el = document.getElementById('comp-list');
  const unnotified = events.filter(e=>!e.notified);
  if (unnotified.length) { document.getElementById('comp-badge').style.display=''; }
  if (!events.length) {
    el.innerHTML = '<div class="empty-state" style="padding:1rem 0;"><div class="text-sm">No competitive events yet. Complete more workouts to surpass your friends!</div></div>';
    return;
  }
  el.innerHTML = events.map(e=>{
    const typeLabel = e.event_type.replace(/_/g,' ');
    return `<div class="user-card" style="${e.notified?'opacity:.6':''}">
      <div style="font-size:1.5rem;">🏆</div>
      <div class="user-info">
        <div class="user-name">You beat <strong>${escHtml(e.name||e.email)}</strong> in ${typeLabel}!</div>
        <div class="user-meta">Value: ${e.value} · ${timeAgo(e.created_at)}</div>
      </div>
      ${!e.notified?`<button class="btn btn-primary btn-sm" onclick="notifyFriend(${e.id})">Notify 😎</button>`:'<span class="badge badge-green">Notified</span>'}
    </div>`;
  }).join('');
}

async function notifyFriend(eid) {
  await api('POST',`/api/competitive_events/${eid}/notify`,{});
  showToast('Challenge notification sent! 😎');
  await loadCompetitive();
}


async function loadSuggestions() {
  try {
    const suggestions = await api('GET', '/api/friends/suggestions');
    const el = document.getElementById('suggestions-list');
    if (!suggestions.length) {
      el.innerHTML = '<div class="empty-state" style="padding:0.75rem 0;"><div class="text-sm">No suggestions right now.</div></div>';
      return;
    }
    el.innerHTML = suggestions.map(u => `
      <div class="user-card" id="sugg-${u.id}">
        <div class="avatar" style="background:var(--accent-dim);color:var(--accent);">${initials(u.name, u.email)}</div>
        <div class="user-info">
          <div class="user-name">${escHtml(u.name || u.email)}</div>
          <div class="user-meta">Lv.${u.level||1} · 🔥${u.current_streak_workout||0} workout streak</div>
        </div>
        <button class="btn btn-primary btn-sm" onclick="addSuggestion(${u.id}, this)">+ Add</button>
      </div>`).join('');
  } catch(e) { console.error(e); }
}

async function addSuggestion(fid, btn) {
  try {
    await api('POST', '/api/friends/request', {friend_id: fid});
    btn.replaceWith(Object.assign(document.createElement('span'), {className:'badge badge-orange', textContent:'Pending'}));
    showToast('Friend request sent! 👋');
  } catch(e) { showToast(e.message, 'error'); }
}

loadSuggestions();
loadAll();
