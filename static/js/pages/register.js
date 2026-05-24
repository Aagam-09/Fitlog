/* FitLog — register.js */

function toggleGoalFields() {
    const g = document.getElementById('goal').value;
    document.getElementById('loss-fields').classList.toggle('show', g === 'loss');
    document.getElementById('gain-fields').classList.toggle('show', g === 'gain');
  }

  async function doRegister() {
    const err = document.getElementById('errMsg');
    err.style.display = 'none';

    const email = document.getElementById('email').value.trim();
    const password = document.getElementById('password').value;
    const name = document.getElementById('name').value.trim();
    const age = document.getElementById('age').value;
    const gender = document.getElementById('gender').value;
    const weight = document.getElementById('weight').value;
    const height = document.getElementById('height').value;

    if (!email || !password || !name || !age || !gender || !weight || !height) {
      err.textContent = 'Please fill in all required fields.'; err.style.display = 'block'; return;
    }
    if (password.length < 6) {
      err.textContent = 'Password must be at least 6 characters.'; err.style.display = 'block'; return;
    }

    const goal = document.getElementById('goal').value;
    const equipment = Array.from(document.querySelectorAll('.checkbox-item input:checked')).map(i => i.value);

    const payload = {
      email, password, name,
      age: parseInt(age), gender, weight: parseFloat(weight), height: parseFloat(height),
      activity_level: document.getElementById('activity_level').value,
      goal,
      target_weight: document.getElementById('target_weight').value || document.getElementById('gain_target').value || null,
      weekly_rate: goal === 'loss' ? document.getElementById('weekly_rate').value : null,
      location: document.getElementById('location').value,
      equipment: equipment.length ? equipment : ['none'],
      duration: parseInt(document.getElementById('duration').value),
      restrictions: document.getElementById('restrictions').value,
    };

    try {
      const r = await fetch('/api/register', {
        method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(payload)
      });
      const data = await r.json();
      if (!r.ok) throw new Error(data.error);
      window.location.href = data.redirect;
    } catch(e) {
      err.textContent = e.message; err.style.display = 'block';
    }
  }
