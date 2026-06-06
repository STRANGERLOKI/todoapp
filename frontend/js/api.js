/* ═══════════════════════════════════════════════════════
   api.js — HTTP client + shared utilities
═══════════════════════════════════════════════════════ */

const API = "http://localhost:5000/api";

// ── HTTP Helpers ──────────────────────────────────────

async function apiFetch(path, opts = {}) {
  const token = localStorage.getItem("token");
  const headers = { "Content-Type": "application/json" };
  if (token) headers["Authorization"] = `Bearer ${token}`;

  const res = await fetch(`${API}${path}`, {
    headers,
    ...opts,
  });
  const data = await res.json().catch(() => ({}));
  return { ok: res.ok, status: res.status, data };
}

const api = {
  get:    (path)         => apiFetch(path, { method: "GET" }),
  post:   (path, body)   => apiFetch(path, { method: "POST",   body: JSON.stringify(body) }),
  put:    (path, body)   => apiFetch(path, { method: "PUT",    body: JSON.stringify(body) }),
  patch:  (path, body)   => apiFetch(path, { method: "PATCH",  body: JSON.stringify(body || {}) }),
  delete: (path)         => apiFetch(path, { method: "DELETE" }),
};

// ── Auth helpers ──────────────────────────────────────

function getUser() {
  try { return JSON.parse(localStorage.getItem("user") || "null"); }
  catch { return null; }
}
function saveAuth(token, user) {
  localStorage.setItem("token", token);
  localStorage.setItem("user", JSON.stringify(user));
}
function logout() {
  localStorage.removeItem("token");
  localStorage.removeItem("user");
  window.location.href = "../index.html";
}
function requireAuth() {
  if (!localStorage.getItem("token")) {
    window.location.href = "../index.html";
  }
}

// ── Toast ─────────────────────────────────────────────

let toastContainer;
function ensureToastContainer() {
  if (!toastContainer) {
    toastContainer = document.createElement("div");
    toastContainer.className = "toast-container";
    document.body.appendChild(toastContainer);
  }
}
function showToast(msg, type = "info", duration = 3000) {
  ensureToastContainer();
  const t = document.createElement("div");
  t.className = `toast toast-${type}`;
  t.textContent = msg;
  toastContainer.appendChild(t);
  setTimeout(() => { t.style.opacity = "0"; t.style.transform = "translateY(8px) scale(0.9)"; t.style.transition = "all 0.3s"; setTimeout(() => t.remove(), 300); }, duration);
}

// ── Date formatting ───────────────────────────────────

function fmtDate(iso) {
  if (!iso) return "";
  const d = new Date(iso);
  return d.toLocaleDateString("en-IN", { day: "numeric", month: "short", year: "numeric" });
}
function fmtDateTime(iso) {
  if (!iso) return "";
  const d = new Date(iso);
  return d.toLocaleString("en-IN", { day: "numeric", month: "short", year: "numeric", hour: "2-digit", minute: "2-digit" });
}
function timeAgo(iso) {
  if (!iso) return "";
  const diff = (Date.now() - new Date(iso)) / 1000;
  if (diff < 60) return "just now";
  if (diff < 3600) return `${Math.floor(diff/60)}m ago`;
  if (diff < 86400) return `${Math.floor(diff/3600)}h ago`;
  return fmtDate(iso);
}

// ── DOM helpers ───────────────────────────────────────

function el(tag, className, inner = "") {
  const e = document.createElement(tag);
  if (className) e.className = className;
  if (inner) e.innerHTML = inner;
  return e;
}
function qs(selector, parent = document) { return parent.querySelector(selector); }
function qsa(selector, parent = document) { return [...parent.querySelectorAll(selector)]; }

// ── Close context menus on outside click ──────────────
document.addEventListener("click", () => {
  document.querySelectorAll(".context-menu").forEach(m => m.remove());
});

// ── Context menu builder ──────────────────────────────
function showContextMenu(e, items) {
  e.stopPropagation();
  document.querySelectorAll(".context-menu").forEach(m => m.remove());

  const menu = document.createElement("div");
  menu.className = "context-menu";

  items.forEach(item => {
    if (item === "divider") {
      menu.appendChild(el("div", "ctx-divider"));
      return;
    }
    const row = el("div", `ctx-item${item.danger ? " danger" : ""}`);
    row.innerHTML = `<span class="icon">${item.icon}</span><span>${item.label}</span>`;
    row.style.cursor = "pointer";
    row.addEventListener("click", (ev) => { ev.stopPropagation(); menu.remove(); item.action(); });
    menu.appendChild(row);
  });

  document.body.appendChild(menu);

  // Position
  const { innerWidth: vw, innerHeight: vh } = window;
  let x = e.clientX, y = e.clientY;
  menu.style.left = x + "px";
  menu.style.top  = y + "px";

  // Adjust if overflow
  requestAnimationFrame(() => {
    const r = menu.getBoundingClientRect();
    if (r.right  > vw) menu.style.left = (x - r.width)  + "px";
    if (r.bottom > vh) menu.style.top  = (y - r.height)  + "px";
  });
}

// ── Avatar initials ───────────────────────────────────
function initials(name = "") {
  return name.split(" ").slice(0, 2).map(w => w[0]?.toUpperCase() || "").join("");
}

// ── Preview text from card body ───────────────────────
function cardPreview(body, length = 120) {
  if (!body) return "";
  return body.replace(/\n+/g, " ").trim().slice(0, length) + (body.length > length ? "…" : "");
}
