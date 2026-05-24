/* FitLog — challenges.js */

async function loadChallenges() {
  const data = await api('GET','/api/challenges');
  const el = document.getElementById('challenges-list');
  if (!data.length) {
    el.innerHTML='<div class="empty-state"><div class="icon">🏅</div><div>No challenges yet.</div><div class="text-xs mt-1">Create one or invite friends!</div></div>'; return;
  }
  el.innerHTML = data.map(c=>{
    const isJoined = !!c.joined;
    const pct = c.goal_value>0 ? Math.min(100,Math.round((c.my_progress||0)/c.goal_value*100)) : 0;
    const today = new Date().toISOString().slice(0,10);
    const active = c.start_date<=today && c.end_date>=today;
    const ended = c.end_date<today;
    return `<div class="challenge-card">
      <div class="flex-between">
        <div>
          <div class="ch-name">${escHtml(c.name)}</div>
          <div class="ch-meta">${c.description?escHtml(c.description)+'<br>':''} 
            📅 ${fmtDate(c.start_date)} – ${fmtDate(c.end_date)} · 
            ${c.participant_count} participant${c.participant_count!==1?'s':''} ·
            Goal: ${c.goal_value} ${c.goal_type}s · By ${escHtml(c.creator_name||'?')}
          </div>
        </div>
        <div style="text-align:right;">
          <span class="badge ${ended?'badge-red':active?'badge-green':'badge-orange'}">${ended?'Ended':active?'Active':'Upcoming'}</span>
        </div>
      </div>
      ${isJoined?`<div class="ch-progress">
        <div class="flex-between mb-1"><span class="text-xs text-muted">Your progress: ${c.my_progress||0}/${c.goal_value}</span><span class="text-xs text-muted">${pct}%</span></div>
        <div class="progress-wrap"><div class="progress-bar" style="width:${pct}%"></div></div>
      </div>`:''}
      <div style="display:flex;gap:.6rem;margin-top:.75rem;">
        ${!isJoined?`<button class="btn btn-primary btn-sm" onclick="joinChallenge(${c.id})">Join</button>`:'<span class="badge badge-green">Joined ✓</span>'}
        <button class="btn btn-secondary btn-sm" onclick="showLeaderboard(${c.id},'${escHtml(c.name)}')">🏆 Leaderboard</button>
      </div>
    </div>`;
  }).join('');
}

async function joinChallenge(id) {
  try {
    await api('POST',`/api/challenges/${id}/join`);
    showToast('Joined challenge! 🏅');
    await loadChallenges();
  } catch(e){ showToast(e.message,'error'); }
}

async function showLeaderboard(id, name) {
  document.getElementById('lb-panel').style.display='block';
  document.getElementById('lb-name').textContent = name;
  document.getElementById('lb-content').innerHTML='<div class="loading-state"><div class="spinner"></div></div>';
  const data = await api('GET',`/api/challenges/${id}/leaderboard`);
  document.getElementById('lb-content').innerHTML = data.map((r,i)=>`
    <div class="lb-item">
      <div class="lb-rank ${i===0?'gold':i===1?'silver':i===2?'bronze':''}">${i+1}</div>
      <div class="avatar" style="width:30px;height:30px;font-size:.75rem;">${initials(r.name,r.email)}</div>
      <div style="flex:1;font-size:.88rem;">${escHtml(r.name||r.email)}</div>
      <div class="font-syne fw-700 text-accent" style="font-size:.9rem;">${r.progress}</div>
    </div>`).join('') || '<div class="text-sm text-muted">No participants yet.</div>';
}

function showCreateModal() {
  const today = new Date().toISOString().slice(0,10);
  const nextWeek = new Date(Date.now()+7*86400000).toISOString().slice(0,10);
  document.getElementById('c-start').value = today;
  document.getElementById('c-end').value = nextWeek;
  document.getElementById('create-modal').classList.add('show');
}
function closeModal() { document.getElementById('create-modal').classList.remove('show'); }

async function createChallenge() {
  const name = document.getElementById('c-name').value.trim();
  if (!name) { showToast('Name required','error'); return; }
  try {
    await api('POST','/api/challenges',{
      name, description:document.getElementById('c-desc').value,
      start_date:document.getElementById('c-start').value,
      end_date:document.getElementById('c-end').value,
      goal_type:document.getElementById('c-goal-type').value,
      goal_value:parseInt(document.getElementById('c-goal-val').value)||10,
      is_public:document.getElementById('c-public').checked?1:0,
    });
    closeModal(); showToast('Challenge created! 🏅');
    await loadChallenges();
  } catch(e){ showToast(e.message,'error'); }
}

document.getElementById('create-modal').addEventListener('click', e=>{ if(e.target===e.currentTarget)closeModal(); });
loadChallenges();
