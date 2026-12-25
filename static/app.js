const itemsGrid = document.getElementById("itemsGrid");
const emptyState = document.getElementById("emptyState");
const searchInput = document.getElementById("searchInput");
const typeFilter = document.getElementById("typeFilter");
const categoryFilter = document.getElementById("categoryFilter");
const statusFilter = document.getElementById("statusFilter");

const postModal = document.getElementById("postModal");
const detailModal = document.getElementById("detailModal");
const postForm = document.getElementById("postForm");
const formError = document.getElementById("formError");
const detailError = document.getElementById("detailError");
const actionPin = document.getElementById("actionPin");

let currentItemId = null;

// Theme setup
const themeToggle = document.getElementById("themeToggle");
function applyTheme(theme) {
  document.body.classList.toggle("dark", theme === "dark");
  themeToggle.textContent = theme === "dark" ? "☀️ Light" : "🌙 Dark";
  localStorage.setItem("campuslost_theme", theme);
}
applyTheme(localStorage.getItem("campuslost_theme") || "light");
themeToggle.addEventListener("click", () => {
  applyTheme(document.body.classList.contains("dark") ? "light" : "dark");
});

// Default today's date in Post Form
document.getElementById("dateField").value = new Date().toISOString().split("T")[0];

// Modal helpers
document.getElementById("openPostBtn").addEventListener("click", () => {
  formError.classList.add("hidden");
  postModal.classList.remove("hidden");
});
document.querySelectorAll("[data-close]").forEach((btn) => {
  btn.addEventListener("click", () => {
    document.getElementById(btn.dataset.close).classList.add("hidden");
  });
});

function escapeHtml(str) {
  const div = document.createElement("div");
  div.textContent = str ?? "";
  return div.innerHTML;
}

async function fetchStats() {
  const res = await fetch("/api/stats");
  const data = await res.json();
  document.getElementById("statTotal").textContent = data.total;
  document.getElementById("statLost").textContent = data.lost_open;
  document.getElementById("statFound").textContent = data.found_open;
  document.getElementById("statClaimed").textContent = data.claimed;
}

async function fetchItems() {
  const params = new URLSearchParams();
  if (searchInput.value.trim()) params.set("q", searchInput.value.trim());
  if (typeFilter.value) params.set("type", typeFilter.value);
  if (categoryFilter.value) params.set("category", categoryFilter.value);
  if (statusFilter.value) params.set("status", statusFilter.value);

  const res = await fetch(`/api/items?${params.toString()}`);
  const items = await res.json();
  renderItems(items);
}

function renderItems(items) {
  itemsGrid.innerHTML = "";
  if (!items.length) {
    emptyState.classList.remove("hidden");
    return;
  }
  emptyState.classList.add("hidden");

  for (const item of items) {
    const card = document.createElement("article");
    card.className = "item-card";
    const typeClass = item.item_type === "lost" ? "badge-lost" : "badge-found";
    const statusBadge = item.status === "claimed"
      ? `<span class="badge badge-claimed">Claimed</span>`
      : "";
    const thumb = item.image_url
      ? `<img src="${escapeHtml(item.image_url)}" alt="${escapeHtml(item.title)}" />`
      : `<span>📦 ${escapeHtml(item.category)}</span>`;

    card.innerHTML = `
      <div class="card-thumb">${thumb}</div>
      <div class="card-body">
        <div class="badges">
          <span class="badge ${typeClass}">${escapeHtml(item.item_type)}</span>
          <span class="badge badge-cat">${escapeHtml(item.category)}</span>
          ${statusBadge}
        </div>
        <h3>${escapeHtml(item.title)}</h3>
        <div class="item-meta">📍 ${escapeHtml(item.location)} &bull; ${escapeHtml(item.date_reported)}</div>
        <p class="item-desc">${escapeHtml(item.description)}</p>
      </div>
    `;
    card.addEventListener("click", () => openDetail(item));
    itemsGrid.appendChild(card);
  }
}

function openDetail(item) {
  currentItemId = item.id;
  actionPin.value = "";
  detailError.classList.add("hidden");
  document.getElementById("detailTitle").textContent = item.title;

  const imgHtml = item.image_url
    ? `<img class="detail-img" src="${escapeHtml(item.image_url)}" alt="${escapeHtml(item.title)}" />`
    : "";
  const typeClass = item.item_type === "lost" ? "badge-lost" : "badge-found";
  const statusClass = item.status === "claimed" ? "badge-claimed" : "badge-cat";

  document.getElementById("detailContent").innerHTML = `
    ${imgHtml}
    <div class="badges" style="margin-bottom:10px">
      <span class="badge ${typeClass}">${escapeHtml(item.item_type)}</span>
      <span class="badge badge-cat">${escapeHtml(item.category)}</span>
      <span class="badge ${statusClass}">${escapeHtml(item.status)}</span>
    </div>
    <p class="detail-row"><strong>Location:</strong> ${escapeHtml(item.location)}</p>
    <p class="detail-row"><strong>Date:</strong> ${escapeHtml(item.date_reported)}</p>
    <p class="detail-row"><strong>Description:</strong> ${escapeHtml(item.description)}</p>
    <p class="detail-row"><strong>Contact:</strong> ${escapeHtml(item.contact_info)}</p>
  `;

  document.getElementById("claimBtn").disabled = item.status === "claimed";
  detailModal.classList.remove("hidden");
}

postForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  formError.classList.add("hidden");
  const submitBtn = document.getElementById("submitPostBtn");
  submitBtn.disabled = true;

  try {
    const formData = new FormData(postForm);
    const res = await fetch("/api/items", {
      method: "POST",
      body: formData,
    });
    const data = await res.json();
    if (!res.ok) {
      formError.textContent = data.detail || "Could not post item.";
      formError.classList.remove("hidden");
      return;
    }
    postForm.reset();
    document.getElementById("dateField").value = new Date().toISOString().split("T")[0];
    postModal.classList.add("hidden");
    await Promise.all([fetchStats(), fetchItems()]);
  } catch (err) {
    formError.textContent = "Network error. Please try again.";
    formError.classList.remove("hidden");
  } finally {
    submitBtn.disabled = false;
  }
});

document.getElementById("claimBtn").addEventListener("click", async () => {
  detailError.classList.add("hidden");
  const pin = actionPin.value.trim();
  if (!pin) {
    detailError.textContent = "Enter the 4-digit PIN used when posting.";
    detailError.classList.remove("hidden");
    return;
  }
  const res = await fetch(`/api/items/${currentItemId}/claim`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ pin }),
  });
  const data = await res.json();
  if (!res.ok) {
    detailError.textContent = data.detail || "Failed to update item.";
    detailError.classList.remove("hidden");
    return;
  }
  detailModal.classList.add("hidden");
  await Promise.all([fetchStats(), fetchItems()]);
});

document.getElementById("deleteBtn").addEventListener("click", async () => {
  detailError.classList.add("hidden");
  const pin = actionPin.value.trim();
  if (!pin) {
    detailError.textContent = "Enter the 4-digit PIN used when posting.";
    detailError.classList.remove("hidden");
    return;
  }
  const res = await fetch(`/api/items/${currentItemId}?pin=${encodeURIComponent(pin)}`, {
    method: "DELETE",
  });
  const data = await res.json();
  if (!res.ok) {
    detailError.textContent = data.detail || "Failed to delete item.";
    detailError.classList.remove("hidden");
    return;
  }
  detailModal.classList.add("hidden");
  await Promise.all([fetchStats(), fetchItems()]);
});

// Live search & filter bindings
let debounceTimer;
searchInput.addEventListener("input", () => {
  clearTimeout(debounceTimer);
  debounceTimer = setTimeout(fetchItems, 200);
});
typeFilter.addEventListener("change", fetchItems);
categoryFilter.addEventListener("change", fetchItems);
statusFilter.addEventListener("change", fetchItems);

// Initial load
fetchStats();
fetchItems();
