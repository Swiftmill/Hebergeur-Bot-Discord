const API_BASE = "http://localhost:8000";
let currentBotId = null;

function getToken() {
  return localStorage.getItem("access_token");
}

function setToken(token) {
  localStorage.setItem("access_token", token);
}

function logout() {
  localStorage.removeItem("access_token");
  window.location.href = "index.html";
}

function ensureAuthenticated() {
  if (!getToken()) {
    window.location.href = "index.html";
  }
}

function authHeaders() {
  const token = getToken();
  return token ? { Authorization: `Bearer ${token}` } : {};
}

async function apiGet(url) {
  const res = await fetch(`${API_BASE}${url}`, {
    headers: { "Content-Type": "application/json", ...authHeaders() },
  });
  if (res.status === 401) logout();
  if (!res.ok) throw new Error(await res.text());
  return res.json();
}

async function apiPost(url, data) {
  const res = await fetch(`${API_BASE}${url}`, {
    method: "POST",
    headers: { "Content-Type": "application/json", ...authHeaders() },
    body: JSON.stringify(data),
  });
  if (res.status === 401) logout();
  if (!res.ok) throw new Error(await res.text());
  return res.json();
}

async function apiPut(url, data) {
  const res = await fetch(`${API_BASE}${url}`, {
    method: "PUT",
    headers: { "Content-Type": "application/json", ...authHeaders() },
    body: JSON.stringify(data),
  });
  if (res.status === 401) logout();
  if (!res.ok) throw new Error(await res.text());
  return res.json();
}

async function apiDelete(url) {
  const res = await fetch(`${API_BASE}${url}`, {
    method: "DELETE",
    headers: { "Content-Type": "application/json", ...authHeaders() },
  });
  if (res.status === 401) logout();
  if (!res.ok) throw new Error(await res.text());
  return res.json();
}

// Auth page logic
const toggleLink = document.getElementById("toggle-link");
if (toggleLink) {
  let mode = "login";
  const formTitle = document.getElementById("form-title");
  const emailLabel = document.getElementById("email-label");
  const emailInput = document.getElementById("email");
  const submitBtn = document.getElementById("submit-btn");
  const form = document.getElementById("auth-form");

  toggleLink.addEventListener("click", (e) => {
    e.preventDefault();
    mode = mode === "login" ? "register" : "login";
    if (mode === "register") {
      formTitle.textContent = "Inscription";
      emailLabel.style.display = "block";
      emailInput.style.display = "block";
      submitBtn.textContent = "S'inscrire";
      toggleLink.textContent = "Déjà un compte ? Se connecter";
    } else {
      formTitle.textContent = "Connexion";
      emailLabel.style.display = "none";
      emailInput.style.display = "none";
      submitBtn.textContent = "Se connecter";
      toggleLink.textContent = "Pas de compte ? S'inscrire";
    }
  });

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const username = document.getElementById("username").value;
    const password = document.getElementById("password").value;
    if (mode === "register") {
      const email = emailInput.value;
      await apiPost("/api/auth/register", { username, password, email });
    }
    const tokenData = await apiPost("/api/auth/login", { username, password });
    setToken(tokenData.access_token);
    window.location.href = "dashboard.html";
  });
}

async function loadBots() {
  const container = document.getElementById("bot-list");
  if (!container) return;
  container.innerHTML = "Chargement...";
  try {
    const bots = await apiGet("/api/bots");
    if (bots.length === 0) {
      container.innerHTML = "Aucun bot pour le moment.";
      return;
    }
    container.innerHTML = "";
    bots.forEach((bot) => {
      const card = document.createElement("div");
      card.className = "card";
      card.innerHTML = `
        <div class="top">
          <h3>${bot.name}</h3>
          <span class="badge">${bot.language}</span>
        </div>
        <p>Entrypoint: ${bot.entrypoint}</p>
        <p>Dossier: ${bot.working_dir}</p>
        <p>Status: <span class="${bot.process?.status === 'running' ? 'status-running' : 'status-stopped'}">${bot.process ? bot.process.status : 'stopped'}</span></p>
        <div class="actions">
          <button onclick="startBot(${bot.id})">Start</button>
          <button onclick="stopBot(${bot.id})" class="secondary">Stop</button>
          <button onclick="restartBot(${bot.id})">Restart</button>
          <button onclick="window.location.href='bot_detail.html?id=${bot.id}'">Voir</button>
        </div>
      `;
      container.appendChild(card);
    });
  } catch (err) {
    container.innerHTML = "Erreur: " + err.message;
  }
}

function getQueryParam(key) {
  const params = new URLSearchParams(window.location.search);
  return params.get(key);
}

async function initBotDetail() {
  const form = document.getElementById("bot-form");
  if (!form) return;
  currentBotId = getQueryParam("id");
  if (currentBotId) {
    document.getElementById("page-title").textContent = "Détail du bot";
    document.getElementById("bot-actions").style.display = "flex";
    document.getElementById("log-section").style.display = "block";
    const bot = await apiGet(`/api/bots/${currentBotId}`);
    document.getElementById("name").value = bot.name;
    document.getElementById("language").value = bot.language;
    document.getElementById("entrypoint").value = bot.entrypoint;
    document.getElementById("working_dir").value = bot.working_dir;
    loadLogs();
  } else {
    document.getElementById("bot-actions").style.display = "none";
    document.getElementById("log-section").style.display = "none";
  }

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const payload = {
      name: document.getElementById("name").value,
      language: document.getElementById("language").value,
      entrypoint: document.getElementById("entrypoint").value,
      working_dir: document.getElementById("working_dir").value,
    };
    const token = document.getElementById("token").value;
    if (token) payload.token = token;
    try {
      if (currentBotId) {
        await apiPut(`/api/bots/${currentBotId}`, payload);
      } else {
        await apiPost(`/api/bots`, payload);
      }
      window.location.href = "dashboard.html";
    } catch (err) {
      alert("Erreur: " + err.message);
    }
  });
}

async function startBot(botId = null) {
  const id = botId || currentBotId;
  if (!id) return;
  await apiPost(`/api/bots/${id}/start`, {});
  if (!botId) loadLogs();
  else loadBots();
}

async function stopBot(botId = null) {
  const id = botId || currentBotId;
  if (!id) return;
  await apiPost(`/api/bots/${id}/stop`, {});
  if (!botId) loadLogs();
  else loadBots();
}

async function restartBot(botId = null) {
  const id = botId || currentBotId;
  if (!id) return;
  await apiPost(`/api/bots/${id}/restart`, {});
  if (!botId) loadLogs();
  else loadBots();
}

async function loadLogs() {
  if (!currentBotId) return;
  const logBox = document.getElementById("log-box");
  logBox.value = "Chargement des logs...";
  try {
    const data = await apiGet(`/api/bots/${currentBotId}/logs?lines=200`);
    logBox.value = data.log || "";
  } catch (err) {
    logBox.value = "Erreur: " + err.message;
  }
}
