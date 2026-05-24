/* FitLog — chat.js */

let activeFriendId = null;
let pollTimer = null;
let myId = null;
let lastMessageCount = 0;

async function init() {
  const p = await api('GET','/api/profile');
  myId = p.id;

  const friends = await api('GET','/api/friends');
  const accepted = friends.filter(f=>f.status==='accepted');
  const sb = document.getElementById('friends-sidebar');

  if (!accepted.length) {
    sb.innerHTML='<div style="padding:1rem;font-size:.85rem;color:var(--muted);">Add friends to start chatting!</div>';
    return;
  }

  sb.innerHTML = accepted.map(f=>`
    <div class="friend-item" id="fi-${f.id}" onclick="openChat(${f.id},'${escHtml(f.name||f.email)}')">
      <div class="avatar" style="width:34px;height:34px;font-size:.78rem;">${initials(f.name,f.email)}</div>
      <div><div class="friend-name">${escHtml(f.name||f.email)}</div><div class="friend-preview">Lv.${f.level||1}</div></div>
    </div>`).join('');

  // Check URL param
  const params = new URLSearchParams(window.location.search);
  const fid = params.get('friend');
  if (fid) {
    const f = accepted.find(x=>x.id==fid);
    if (f) openChat(f.id, f.name||f.email);
  }
}

async function openChat(fid, fname) {
  activeFriendId = fid;
  document.querySelectorAll('.friend-item').forEach(el=>el.classList.remove('active'));
  document.getElementById(`fi-${fid}`)?.classList.add('active');

  const main = document.getElementById('chat-main');
  main.innerHTML = `
    <div class="chat-header">
      <div class="avatar" style="width:36px;height:36px;font-size:.82rem;">${initials(fname,'')}</div>
      <div class="chat-header-name">${escHtml(fname)}</div>
    </div>
    <div class="chat-messages" id="msg-list"></div>
    <div class="chat-input-wrap">
      <input class="form-control" id="msg-input" placeholder="Type a message…" onkeydown="if(event.key==='Enter')sendMsg()"/>
      <button class="btn btn-primary" onclick="sendMsg()">Send</button>
    </div>`;

  await loadMessages(fid);
  clearInterval(pollTimer);
  pollTimer = setInterval(()=>loadMessages(fid,true), 4000);
}

async function loadMessages(fid, quiet=false) {
  try {
    const msgs = await api('GET',`/api/messages/${fid}`);
    if (quiet && msgs.length===lastMessageCount) return;
    lastMessageCount = msgs.length;
    const el = document.getElementById('msg-list');
    if (!el) return;
    const wasAtBottom = el.scrollTop + el.clientHeight >= el.scrollHeight - 20;
    if (!msgs.length) { el.innerHTML='<div class="text-sm text-muted" style="text-align:center;">No messages yet. Say hi! 👋</div>'; return; }
    el.innerHTML = msgs.map(m=>{
      const mine = m.sender_id===myId;
      return `<div class="msg ${mine?'mine':'theirs'}">
        <div class="msg-bubble">${escHtml(m.content)}</div>
        <div class="msg-time">${timeAgo(m.timestamp)}</div>
      </div>`;
    }).join('');
    if (wasAtBottom || !quiet) el.scrollTop = el.scrollHeight;
  } catch(e) {}
}

async function sendMsg() {
  const input = document.getElementById('msg-input');
  const content = input?.value?.trim();
  if (!content || !activeFriendId) return;
  input.value='';
  await api('POST','/api/messages/send',{receiver_id:activeFriendId,content});
  await loadMessages(activeFriendId);
}

window.addEventListener('beforeunload',()=>clearInterval(pollTimer));
init();
