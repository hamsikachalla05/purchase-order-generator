const $ = (selector) => document.querySelector(selector);
const main = $("#main"),
  palette = $("#palette"),
  preview = $("#preview"),
  drawer = $("#drawer");
const esc = (value) =>
  String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
const icon = (name) => `<svg aria-hidden="true"><use href="/static/assets/icons.svg#${name}"/></svg>`;
const format = new Intl.NumberFormat("en-IN", { style: "currency", currency: "INR" });
const money = (n) => format.format(n);
const day = (o) =>
  new Date(o.date_time.replace(" ", "T")).toLocaleDateString("en-IN", {
    day: "numeric",
    month: "short",
    year: "numeric",
  });
const po = (id) => "PO-" + id;
const pages = {
  home: ["dashboard", "Procurement Command"],
  builder: ["shopping_cart", "Order Builder"],
  archive: ["inventory_2", "Order Archive"],
  analytics: ["analytics", "Procurement Analytics"],
  products: ["category", "Product Catalogue"],
};
const link = (path, label, cls = "") => `<a class="${cls}" href="#${path}">${label}</a>`;
const empty = (text) => `<div class="empty">${icon("search_off")}${text}</div>`;
const heading = (title, copy, action = "") =>
  `<div class="between wrap"><div><h1>${title}</h1><p>${copy}</p></div>${action}</div>`;
const issue = link("builder", icon("add") + "Issue PO", "button primary");
const pdf = (id) =>
  `<button data-pdf="${id}" class="primary">${icon("download")}Download PO PDF</button>`;
let orders = [],
  products = [],
  cart = new Map(),
  saved,
  busy = false,
  showPreview = false;
let route,
  version = 0,
  timer,
  selectedTag = "",
  productQuery = "",
  archiveQuery = "";
const count = () => [...cart.values()].reduce((a, b) => a + b, 0);
function toast(message) {
  clearTimeout(timer);
  $("#toast").textContent = message;
  timer = setTimeout(() => ($("#toast").textContent = ""), 4200);
}

// The existing MySQL repository shares a cursor. Keep requests in this tab serial.
let queue = Promise.resolve();
function api(path, options = {}) {
  const request = queue.then(async () => {
    const response = await fetch("/api/" + path, { ...options, signal: AbortSignal.timeout(20000) });
    if (!response.ok)
      throw Error(
        response.status === 404 ? "Record unavailable." : "Request failed. Please try again.",
      );
    if (!path.endsWith("/pdf")) return response.json();
    const blob = await response.blob();
    if (blob.type !== "application/pdf" || !blob.size) throw Error("PDF unavailable.");
    return URL.createObjectURL(blob);
  });
  queue = request.catch(() => {});
  return request;
}
function shell() {
  const nav = Object.entries(pages)
    .map(
      ([path, [glyph, title]]) =>
        `<a href="#${path}" title="${title}" aria-label="${title}" ${route === path ? 'aria-current="page"' : ""}>${icon(glyph)}<span>${title}</span>${path === "builder" && count() ? `<b>${count()}</b>` : ""}</a>`,
    )
    .join("");
  $("#rail").innerHTML = link("home", "IN", "logo") + nav;
  drawer.innerHTML = `<button data-close>${icon("close")} Close</button><nav>${nav}</nav>`;
  $("#bar").innerHTML = `<button id="menu" aria-label="Menu">${icon("menu")}</button>
    <strong>INK <small>Purchase Orders</small></strong>
    <button id="commands" aria-label="Open command palette">${icon("search")}<span>Search POs, products…</span><kbd>${/Mac/.test(navigator.platform) ? "⌘" : "Ctrl+"}K</kbd></button>
    ${route === "builder" ? `<button id="jump">${icon("shopping_bag")}Cart (${count()})</button>` : issue}`;
}
function commands() {
  const q = $("#query").value.trim().toLowerCase();
  const choices = [
    ...Object.entries(pages).map(([key, [glyph, title]]) => [key, glyph, title]),
    ...products.map((p) => ["builder/" + encodeURIComponent(p.name), "category", p.name]),
    ...orders.map((o) => [
      "order/" + o.id,
      "receipt_long",
      po(o.id) + " · " + day(o) + " · " + money(o.total),
    ]),
  ];
  $("#results").innerHTML =
    choices
      .filter((c) => c[2].toLowerCase().includes(q))
      .map(([path, glyph, text]) => link(path, icon(glyph) + esc(text)))
      .join("") || empty("No results");
}
function openCommands() {
  if (document.querySelector("dialog[open]")) return;
  $("#query").value = "";
  commands();
  palette.showModal();
}
document.addEventListener("keydown", (e) => {
  if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
    e.preventDefault();
    if (palette.open) palette.close();
    else openCommands();
  }
  if (!palette.open) return;
  const links = [...palette.querySelectorAll("a")];
  if (e.key === "Enter" && e.target === $("#query")) links[0]?.click();
  if (links.length && ["ArrowUp", "ArrowDown"].includes(e.key)) {
    e.preventDefault();
    const i = links.indexOf(e.target);
    links[e.key === "ArrowDown" ? (i + 1) % links.length : (i <= 0 ? links.length : i) - 1].focus();
  }
});
$("#query").oninput = commands;
function table(headers, body) {
  let index = 0;
  const labelled = body.replaceAll(
    "<td>",
    () => `<td data-title="${headers[index++ % headers.length]}">`,
  );
  return `<div class="scroll"><table><thead><tr>${headers.map((h) => `<th scope="col">${h}</th>`).join("")}</tr></thead><tbody>${labelled}</tbody></table></div>`;
}
function lines(items) {
  return items.length
    ? table(
        ["Product", "Qty", "Unit price", "Line total"],
        items
          .map(
            (i) =>
              `<tr><td>${esc(i.product)}</td><td>${i.quantity}</td><td>${money(i.price)}</td><td>${money(i.total)}</td></tr>`,
          )
          .join(""),
      )
    : empty("No line items recorded");
}
function archive(rows, recent = false) {
  if (!rows.length)
    return empty(orders.length ? "No matching purchase orders" : "No purchase orders yet");
  return table(
    ["PO number", "Date", "Amount", "Actions"],
    rows
      .map(
        (o) => `<tr>
    <td>${link("order/" + o.id, po(o.id))}</td><td>${day(o)}</td><td>${money(o.total)}</td>
    <td><div class="row">${
      recent
        ? link("order/" + o.id, "View " + icon("arrow_forward"))
        : `
      <button data-expand="${o.id}" aria-expanded="false" aria-label="Show items for ${po(o.id)}">${icon("arrow_forward")}</button>
      <button data-pdf="${o.id}" aria-label="Download ${po(o.id)}">${icon("download")}</button>`
    }</div></td>
    </tr>`,
      )
      .join(""),
  );
}
function metric(title, value, glyph) {
  return `<article class="panel metric"><div class="between">${title}${icon(glyph)}</div><strong>${value}</strong></article>`;
}
function chart(rows) {
  if (!rows.length) return empty("No recorded spending");
  const months = new Map();
  for (const o of rows) {
    const key = o.date_time.slice(0, 7);
    months.set(key, (months.get(key) || 0) + o.total);
  }
  const keys = [...months.keys()].sort().slice(-9);
  const max = Math.max(...months.values());
  return `<div class="chart">${keys
    .map((k) => {
      const label = new Date(k + "-01T00:00").toLocaleDateString("en-IN", {
        month: "short",
        year: "2-digit",
      });
      const caption = label + " · " + money(months.get(k));
      return `<div tabindex="0" aria-label="${caption}" data-label="${caption}"><i style="height:${(months.get(k) / (max || 1)) * 100}%"></i><small>${label}</small></div>`;
    })
    .join("")}</div>`;
}
function dashboard(analytics = false, period = "") {
  const rows = orders.filter((o) => o.date_time.startsWith(period));
  const sum = rows.reduce((s, o) => s + Math.round(o.total * 100), 0) / 100;
  const months = [...new Set(orders.map((o) => o.date_time.slice(0, 7)))].sort().reverse();
  const filter = `<select id="period" aria-label="Period"><option value="">All time</option>${months.map((m) => `<option ${period === m ? "selected" : ""}>${esc(m)}</option>`).join("")}</select>`;
  main.innerHTML =
    heading(
      pages[route][1],
      analytics
        ? "Spending trends and most ordered products"
        : "Purchase orders and recorded expenditure in INR",
      analytics ? filter : '<button id="refresh">' + icon("refresh") + "Refresh</button>",
    ) +
    `<section class="metrics">${metric("Total Purchase Orders", rows.length, "receipt_long")}${metric("Total Expenditure", money(sum), "payments")}${metric("Average PO Value", rows.length ? money(sum / rows.length) : "—", "trending_up")}${metric("Catalogue Products", products.length, "category")}</section>
    <section class="split"><article class="panel"><h2>Monthly Spend Trajectory</h2><p>Up to nine months with recorded orders</p>${chart(rows)}</article>
    <article class="panel stack"><h2>Latest Purchase Order</h2>${rows.length ? `<strong class="large">${money(rows[0].total)}</strong><p>${day(rows[0])}</p>${link("order/" + rows[0].id, po(rows[0].id) + icon("arrow_forward"), "button")}` : empty("No orders yet")}</article></section>
    ${analytics ? '<section class="panel"><h2>Most Ordered Products</h2><div id="rank" role="status">Loading line items…</div></section>' : `<section class="actions">${link("builder", icon("add") + "Build New Purchase Order") + link("products", icon("category") + "Browse Catalogue") + link("analytics", icon("analytics") + "Procurement Analytics")}</section>`}
    <section class="panel flush"><div class="between pad"><h2>Recent Purchase Orders</h2>${link("archive", "View all " + icon("arrow_forward"))}</div>${archive(rows.slice(0, 5), true)}</section>`;
  if (analytics) rank(rows, $("#rank"));
}
async function rank(rows, target) {
  const totals = new Map();
  try {
    for (const row of rows) {
      if (!target.isConnected) return;
      const { items } = await api("orders/" + row.id);
      for (const item of items)
        totals.set(item.product, (totals.get(item.product) || 0) + item.quantity);
    }
    target.innerHTML =
      [...totals]
        .sort((a, b) => b[1] - a[1])
        .slice(0, 8)
        .map(([name, n]) => `<div class="between line">${esc(name)}<strong>${n} units</strong></div>`)
        .join("") || empty("No items recorded");
  } catch {
    target.innerHTML = 'Could not load line items. <button id="refresh">Retry</button>';
  }
}

function search(label, value) {
  return `<label class="search">${icon("search")}<input type="search" id="filter" aria-label="${label}" placeholder="${label}" value="${esc(value)}"></label>`;
}
function filteredOrders() {
  const q = archiveQuery.trim().toLowerCase();
  $("#list").innerHTML = archive(
    orders.filter((o) =>
      [po(o.id), o.date_time, day(o), money(o.total), o.total].join(" ").toLowerCase().includes(q),
    ),
  );
}
function catalogue() {
  const building = route === "builder";
  main.innerHTML =
    heading(
      pages[route][1],
      building
        ? "Choose products and review your purchase order."
        : "Browse products, tags and current unit prices.",
    ) +
    `<div class="${building ? "builder" : ""}"><section class="stack">${search("Search products…", productQuery)}
    <div id="tags" class="row wrap"></div><div id="list" class="${building ? "grid" : "panel flush"}"></div></section>
    ${building ? '<aside id="cart" class="panel flush" tabindex="-1"></aside>' : ""}</div>`;
  filterProducts();
  if (building) renderCart();
}
function filterProducts() {
  $("#tags").innerHTML = ["", ...new Set(products.map((p) => p.tag))]
    .map(
      (tag) =>
        `<button data-tag="${esc(tag)}" aria-pressed="${selectedTag === tag}">${esc(tag || "All (" + products.length + ")")}</button>`,
    )
    .join("");
  const found = products.filter(
    (p) =>
      (!selectedTag || p.tag === selectedTag) &&
      [p.name, p.tag, p.blurb].join(" ").toLowerCase().includes(productQuery.toLowerCase().trim()),
  );
  const add = (p) =>
    `<button class="primary" data-add="${products.indexOf(p)}" aria-label="Add ${esc(p.name)}">${icon("add")}Add</button>`;
  $("#list").innerHTML = !found.length
    ? empty(products.length ? "No matching products" : "No products available")
    : route === "products"
      ? table(
          ["Product name", "Tag", "Unit price", "Action"],
          found
            .map(
              (p) =>
                `<tr><td>${esc(p.name)}</td><td>${esc(p.tag)}</td><td>${money(p.price)}</td><td>${add(p)}</td></tr>`,
            )
            .join(""),
        )
      : found
          .map(
            (
              p,
            ) => `<article class="panel product"><small>${esc(p.tag)}</small><h3>${esc(p.name)}</h3><p>${esc(p.blurb)}</p>
    <footer class="between"><strong>${money(p.price)}</strong>${add(p)}</footer></article>`,
          )
          .join("");
}
function renderCart() {
  const items = [...cart].map(([i, quantity]) => {
    const { name, price } = products[i];
    return { i, product: name, price, quantity, total: price * quantity };
  });
  const controls = items
    .map(
      ({ i, product, quantity, total, price }) => `<div class="line">
    <div class="between"><h3>${esc(product)}</h3><strong>${money(total)}</strong></div>
    <div class="between wrap"><p>${money(price)} each</p><div class="row qty">
    <button data-minus="${i}" aria-label="Decrease ${esc(product)}">${icon("remove")}</button>
    <input type="number" required min="1" max="999" data-qty="${i}" aria-label="Quantity for ${esc(product)}" value="${quantity}">
    <button data-plus="${i}" aria-label="Increase ${esc(product)}" ${quantity >= 999 ? "disabled" : ""}>${icon("add")}</button>
    <button data-remove="${i}" aria-label="Remove ${esc(product)}">${icon("delete")}</button></div></div></div>`,
    )
    .join("");
  $("#cart").innerHTML =
    `<div class="tabs"><button data-tab="cart" aria-pressed="${!showPreview}">${icon("shopping_bag")}Order Cart (${count()})</button><button data-tab="preview" aria-pressed="${showPreview}">${icon("description")}Live PO Preview</button></div>
    <div class="pad stack">${!items.length ? `<div class="empty">${icon("remove_shopping_cart")}Your order cart is empty.<p>Add items from the catalogue.</p></div>` : showPreview ? lines(items) : controls}
    <div class="between line"><span>Estimated total</span><strong class="large">${money(items.reduce((sum, i) => sum + i.total, 0))}</strong></div>
    <button id="submit" class="primary" ${!items.length || busy ? "disabled" : ""}>${busy ? "Issuing…" : "Issue PO " + icon("arrow_forward")}</button></div>`;
}
function update(i, n) {
  if (busy) return;
  if (!Number.isInteger(n) || n < 0 || n > 999) return toast("Enter a quantity from 1 to 999.");
  if (n) cart.set(i, n);
  else cart.delete(i);
  showPreview = false;
  shell();
  if (route === "builder") renderCart();
  toast(products[i].name + (n ? " · " + n + " in cart" : " removed"));
}
async function submit() {
  if (!cart.size || busy) return;
  const invalid = $("#cart input:invalid");
  if (invalid) return invalid.reportValidity();
  const items = [...cart].map(([i, quantity]) => ({ product: products[i].name, quantity }));
  busy = true;
  renderCart();
  $("#cart").inert = true;
  try {
    saved = await api("orders", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ items }),
    });
    orders.unshift(saved);
    cart.clear();
    productQuery = selectedTag = archiveQuery = "";
    showPreview = false;
    location.hash = "confirmation/" + saved.id;
  } catch {
    toast("Order unconfirmed. Check the archive before trying again.");
  } finally {
    busy = false;
    if ($("#cart")) {
      $("#cart").inert = false;
      renderCart();
    }
  }
}
async function documentUrl(id) {
  return api("orders/" + id + "/pdf");
}
function pdfFrame(url) {
  return `<iframe src="${url}#toolbar=0&view=FitH" title="Purchase order PDF"></iframe>`;
}
let frameUrl;
async function details(id, confirmed, token) {
  const o = confirmed ? saved : orders.find((row) => row.id === id);
  if (!o) throw Error("Order unavailable");
  const { items } = confirmed ? o : await api("orders/" + id);
  if (version !== token) return;
  const summary = `<div class="between"><p>Order Number</p><strong>${po(id)}</strong></div><div class="between"><p>Issue Date</p>${day(o)}</div>
  <div class="between line"><p>Grand Total</p><strong class="large">${money(o.total)}</strong></div>`;
  if (confirmed) {
    main.innerHTML = `<div class="confirmation"><section class="panel stack"><div class="success">${icon("check_circle")}</div>
      <h1>Purchase Order Issued</h1><p>Your order has been saved in INK.</p>${summary}${pdf(id)}
      ${link("order/" + id, "Open Order Details", "button")}${link("builder", icon("arrow_back") + "Return to Catalogue")}</section>
      <section class="panel stack"><h2>PDF Document Preview</h2><div id="document">Loading PDF…</div></section></div>`;
    const box = $("#document");
    try {
      const url = await documentUrl(id);
      if (!box.isConnected) return URL.revokeObjectURL(url);
      frameUrl = url;
      box.innerHTML = pdfFrame(url);
    } catch {
      box.textContent = "Preview unavailable. Try the PDF download.";
    }
  } else {
    main.innerHTML =
      link("archive", icon("arrow_back") + "Back to Order Archive") +
      heading(
        po(id),
        esc(o.date_time),
        `<div class="row wrap"><button data-preview="${id}">${icon("visibility")}Preview PDF</button>${pdf(id)}</div>`,
      ) +
      `<section class="panel flush"><h2 class="pad">Line Items</h2>${lines(items)}<div class="between pad"><h3>Grand Total</h3><strong class="large">${money(o.total)}</strong></div></section>`;
  }
}
async function render() {
  const token = ++version;
  $("#toast").textContent = "";
  const [page, arg] = location.hash.slice(1).split("/");
  route =
    page === "order" || page === "confirmation"
      ? "archive"
      : Object.hasOwn(pages, page)
        ? page
        : "home";
  if (frameUrl) URL.revokeObjectURL(frameUrl);
  shell();
  document.title = pages[route][1] + " · INK";
  main.innerHTML = '<p role="status">Loading…</p>';
  main.focus();
  window.scrollTo(0, 0);
  try {
    if (!products.length) products = await api("products");
    const isReceipt = page === "confirmation" && saved?.id === Number(arg);
    if (!isReceipt && route !== "builder" && route !== "products") orders = await api("orders");
    else if (!isReceipt && !orders.length) {
      api("orders")
        .then((rows) => {
          if (token === version) orders = rows;
        })
        .catch(() => toast("Order search unavailable."));
    }
    if (token !== version) return;
    if (page === "order" || page === "confirmation") {
      await details(Number(arg), isReceipt, token);
    } else if (route === "archive") {
      main.innerHTML =
        heading("Order Archive", "Search, expand or download saved purchase orders.") +
        search("Search by PO, date or amount…", archiveQuery) +
        '<section class="panel flush" id="list"></section>';
      filteredOrders();
    } else if (route === "builder" || route === "products") {
      if (arg) {
        productQuery = decodeURIComponent(arg);
        selectedTag = "";
      }
      catalogue();
    } else dashboard(route === "analytics");
  } catch {
    if (token === version)
      main.innerHTML =
        '<section class="panel stack" role="alert">Unable to load this page. Check the connection or order number.<button id="refresh">Retry</button></section>';
  }
}
window.onhashchange = render;
document.addEventListener("input", ({ target: t }) => {
  if (t.dataset.qty !== undefined && !busy) {
    const i = Number(t.dataset.qty);
    if (!t.validity.valid || !t.value) {
      toast("Enter a quantity from 1 to 999.");
      return;
    }
    $("#toast").textContent = "";
    cart.set(i, t.valueAsNumber);
    t.closest(".line").querySelector("strong").textContent = money(products[i].price * t.valueAsNumber);
    t.nextElementSibling.disabled = t.valueAsNumber === 999;
    $("#cart .large").textContent = money(
      [...cart].reduce((sum, [key, n]) => sum + products[key].price * n, 0),
    );
    $("[data-tab=cart]").innerHTML = icon("shopping_bag") + "Order Cart (" + count() + ")";
    $("#jump").innerHTML = icon("shopping_bag") + "Cart (" + count() + ")";
    document.querySelectorAll("nav b").forEach((b) => (b.textContent = count()));
    return;
  }
  if (t.id !== "filter") return;
  if (route === "archive") {
    archiveQuery = t.value;
    filteredOrders();
  } else {
    productQuery = t.value;
    filterProducts();
  }
});
document.addEventListener("change", ({ target: t }) => {
  if (t.id === "period") {
    dashboard(true, t.value);
    $("#period").focus();
  }
});
document.addEventListener("click", async (e) => {
  const a = e.target.closest("a");
  if (a) {
    a.closest("dialog")?.close();
    if (a.classList.contains("skip")) {
      e.preventDefault();
      main.focus();
      return;
    }
    if (a.hash === location.hash) {
      e.preventDefault();
      render();
    }
    return;
  }
  const b = e.target.closest("button");
  if (!b) return;
  const d = b.dataset;
  if ("close" in d) return b.closest("dialog").close();
  if (b.id === "menu") return drawer.showModal();
  if (b.id === "commands") return openCommands();
  if (b.id === "refresh") return render();
  if (b.id === "jump") {
    $("#cart").focus();
    $("#cart").scrollIntoView({ block: "start" });
    return;
  }
  if (b.id === "submit") return submit();
  if ("tag" in d) {
    selectedTag = d.tag;
    filterProducts();
    [...document.querySelectorAll("[data-tag]")].find((x) => x.dataset.tag === selectedTag)?.focus();
  }
  if (d.tab) {
    showPreview = d.tab === "preview";
    renderCart();
    $(`[data-tab="${d.tab}"]`).focus();
  }
  if (d.add) {
    const i = Number(d.add);
    update(i, (cart.get(i) || 0) + 1);
    if (route === "products") location.hash = "builder";
  }
  for (const key of ["minus", "plus", "remove"]) {
    if (!(key in d)) continue;
    const i = Number(d[key]);
    update(i, key === "remove" ? 0 : cart.get(i) + (key === "plus" ? 1 : -1));
    ($(`[data-${key}="${i}"]:enabled`) || $("#cart")).focus({ preventScroll: true });
  }
  if (d.expand) {
    const tr = b.closest("tr");
    const open = b.getAttribute("aria-expanded") === "true";
    b.setAttribute("aria-expanded", String(!open));
    if (open) return tr.nextElementSibling.remove();
    const cell = tr.parentNode.insertRow(tr.sectionRowIndex + 1).insertCell();
    cell.colSpan = 4;
    cell.textContent = "Loading items…";
    try {
      cell.innerHTML = lines((await api("orders/" + d.expand)).items);
    } catch {
      cell.textContent = "Items unavailable. Collapse and reopen to retry.";
    }
  }
  if (d.pdf || d.preview) {
    b.disabled = true;
    try {
      const url = await documentUrl(d.pdf || d.preview);
      if (d.pdf) {
        const file = document.createElement("a");
        file.href = url;
        file.download = "Order_" + d.pdf + ".pdf";
        file.click();
        setTimeout(() => URL.revokeObjectURL(url), 60000);
      } else {
        preview.innerHTML = `<div class="between"><h2>${po(d.preview)}</h2><button data-close>Close</button></div>${pdfFrame(url)}`;
        preview.onclose = () => {
          preview.innerHTML = "";
          URL.revokeObjectURL(url);
          b.focus();
        };
        preview.showModal();
      }
    } catch {
      toast("PDF unavailable. Please try again.");
    } finally {
      b.disabled = false;
    }
  }
});
render();
