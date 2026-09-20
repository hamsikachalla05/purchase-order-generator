const money = (n) => `Rs. ${Number(n).toFixed(2)}`;

const state = {
  products: [],
  cart: {},
};

const els = {
  shelf: document.getElementById("shelf"),
  cart: document.getElementById("cart"),
  count: document.getElementById("cart-count"),
  total: document.getElementById("cart-total"),
  checkout: document.getElementById("checkout"),
  stats: document.getElementById("stats"),
  archive: document.getElementById("archive"),
  modal: document.getElementById("modal"),
  modalTitle: document.getElementById("modal-title"),
  modalCopy: document.getElementById("modal-copy"),
  modalPdf: document.getElementById("modal-pdf"),
  confetti: document.getElementById("confetti"),
};

document.querySelectorAll(".tab").forEach((tab) => {
  tab.addEventListener("click", () => {
    document.querySelectorAll(".tab").forEach((t) => t.classList.remove("is-on"));
    tab.classList.add("is-on");
    const view = tab.dataset.view;
    document.getElementById("shop-view").classList.toggle("is-on", view === "shop");
    document.getElementById("archive-view").classList.toggle("is-on", view === "archive");
    refreshStats();
    if (view === "archive") loadArchive();
  });
});

document.getElementById("modal-close").addEventListener("click", () => {
  els.modal.hidden = true;
});

els.checkout.addEventListener("click", stampOrder);

async function boot() {
  state.products = await fetch("/api/products").then(ok);
  renderShelf();
  renderCart();
  try {
    await refreshStats();
  } catch (err) {
    els.stats.innerHTML = `<span class="pill">${err.message}</span>`;
  }
}

async function refreshStats() {
  const stats = await fetch("/api/stats").then(ok);
  renderStats(stats);
}

function renderStats(stats) {
  const latest = stats.latest ? `#${stats.latest.id} · ${money(stats.latest.total)}` : "none yet";
  els.stats.innerHTML = `<span class="pill">${stats.order_count} orders · latest ${latest}</span>`;
}

function renderShelf() {
  els.shelf.innerHTML = state.products
    .map(
      (p, i) => `
      <article class="card">
        <div class="icon-well" style="background:${p.tint}">${p.emoji}</div>
        <span class="tag">${p.tag}</span>
        <h3>${p.name}</h3>
        <p>${p.blurb}</p>
        <div class="card-foot">
          <span class="price">${money(p.price)}</span>
          <button class="add" data-name="${p.name}" type="button">Add</button>
        </div>
      </article>`
    )
    .join("");

  els.shelf.querySelectorAll(".add").forEach((btn) => {
    btn.addEventListener("click", () => addToCart(btn.dataset.name));
  });
}

function addToCart(name) {
  state.cart[name] = (state.cart[name] || 0) + 1;
  renderCart();
}

function changeQty(name, delta) {
  const next = (state.cart[name] || 0) + delta;
  if (next <= 0) delete state.cart[name];
  else state.cart[name] = next;
  renderCart();
}

function renderCart() {
  const lines = Object.entries(state.cart);
  if (!lines.length) {
    els.cart.innerHTML = `<li class="empty">No items yet. Add products from the catalog.</li>`;
    els.count.textContent = "0 items";
    els.total.textContent = money(0);
    els.checkout.disabled = true;
    return;
  }

  const byName = Object.fromEntries(state.products.map((p) => [p.name, p]));
  let total = 0;
  let count = 0;
  els.cart.innerHTML = lines
    .map(([name, qty]) => {
      const product = byName[name];
      const line = product.price * qty;
      total += line;
      count += qty;
      return `<li>
        <div><strong>${product.emoji} ${name}</strong><div class="muted">${money(line)}</div></div>
        <div class="qty">
          <button type="button" data-act="-" data-name="${name}">−</button>
          <span>${qty}</span>
          <button type="button" data-act="+" data-name="${name}">+</button>
        </div>
      </li>`;
    })
    .join("");

  els.cart.querySelectorAll("button").forEach((btn) => {
    btn.addEventListener("click", () => changeQty(btn.dataset.name, btn.dataset.act === "+" ? 1 : -1));
  });

  els.count.textContent = `${count} item${count === 1 ? "" : "s"}`;
  els.total.textContent = money(total);
  els.checkout.disabled = false;
}

async function stampOrder() {
  const items = Object.entries(state.cart).map(([product, quantity]) => ({ product, quantity }));
  els.checkout.disabled = true;
  els.checkout.textContent = "Saving…";
  try {
    const order = await fetch("/api/orders", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ items }),
    }).then(ok);
    state.cart = {};
    renderCart();
    burst();
    els.modalTitle.textContent = `Order #${order.id} saved`;
    els.modalCopy.textContent = `Total ${money(order.total)} · ${order.date_time}`;
    els.modalPdf.href = `/api/orders/${order.id}/pdf`;
    els.modal.hidden = false;
    await refreshStats();
  } catch (err) {
    alert(err.message || "Could not create this order.");
  } finally {
    els.checkout.disabled = false;
    els.checkout.textContent = "Lock it in";
    renderCart();
  }
}

async function loadArchive() {
  els.archive.innerHTML = `<p class="pill">Loading orders…</p>`;
  try {
    const orders = await fetch("/api/orders").then(ok);
    if (!orders.length) {
      els.archive.innerHTML = `<article class="order-card"><h3>No orders yet</h3><p class="muted">Create a purchase order from the catalog and it will show up here.</p></article>`;
      return;
    }
    els.archive.innerHTML = orders
      .map(
        (o) => `<article class="order-card" data-id="${o.id}">
        <div class="order-head">
          <div>
            <h3>Order #${o.id}</h3>
            <p class="muted">${o.date_time}</p>
          </div>
          <strong>${money(o.total)}</strong>
          <div class="order-actions">
            <button class="ghost peek" type="button">View items</button>
            <a class="stamp-btn" href="/api/orders/${o.id}/pdf">PDF</a>
          </div>
        </div>
        <div class="details" hidden></div>
      </article>`
      )
      .join("");

    els.archive.querySelectorAll(".peek").forEach((btn) => {
      btn.addEventListener("click", () => peek(btn.closest(".order-card")));
    });
  } catch (err) {
    els.archive.innerHTML = `<article class="order-card"><h3>Could not load orders</h3><p class="muted">${err.message}</p></article>`;
  }
}

async function peek(card) {
  const box = card.querySelector(".details");
  if (!box.hidden && box.innerHTML) {
    box.hidden = true;
    return;
  }
  try {
    const data = await fetch(`/api/orders/${card.dataset.id}`).then(ok);
    const rows = data.items
      .map((i) => `<tr><td>${i.product}</td><td>${i.quantity}</td><td>${money(i.total)}</td></tr>`)
      .join("");
    box.innerHTML = `<table>
      <thead><tr><th>Product</th><th>Qty</th><th>Total</th></tr></thead>
      <tbody>${rows || "<tr><td colspan='3'>No line items</td></tr>"}</tbody>
    </table>`;
    box.hidden = false;
  } catch (err) {
    box.innerHTML = `<p class="muted">${err.message}</p>`;
    box.hidden = false;
  }
}

function burst() {
  const colors = ["#d6ff3f", "#5b8cff", "#ff5c7a", "#f3f0e8"];
  els.confetti.innerHTML = "";
  for (let i = 0; i < 28; i += 1) {
    const bit = document.createElement("span");
    bit.style.left = `${Math.random() * 100}%`;
    bit.style.background = colors[i % colors.length];
    bit.style.animationDelay = `${Math.random() * 0.2}s`;
    els.confetti.appendChild(bit);
  }
}

async function ok(res) {
  if (!res.ok) {
    let detail = `Request failed (${res.status})`;
    try {
      const body = await res.json();
      detail = body.detail || detail;
    } catch (_) {
      /* ignore */
    }
    throw new Error(detail);
  }
  return res.json();
}

boot().catch((err) => {
  els.stats.innerHTML = `<span class="pill">Could not load catalog: ${err.message}</span>`;
});
