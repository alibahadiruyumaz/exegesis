"use strict";

// Everything that comes from the server is shown through el(), the one place that writes text.
const REASONS = {
  low_retrieval: {
    title: "Bu üç kanunda sorunuzun dayanağı bulunamadı.",
    text: "Soruyla yeterince ilgili madde yok, bu yüzden cevap verilmedi. Soruyu iş, tüketici ya da kişisel veri hukuku içinde yeniden sorun.",
  },
  no_source: {
    title: "Bu üç kanunda sorunuzun dayanağı bulunamadı.",
    text: "Bulunan maddeler bu soruyu cevaplamıyor, bu yüzden cevap verilmedi. Soruyu daha açık yazıp yeniden sorun.",
  },
  unverified: {
    title: "Cevabın atıfları doğrulanamadı.",
    text: "Bir cevap üretildi ama madde atıfları kaynakla eşleşmedi, bu yüzden gösterilmiyor. Soruyu daha açık yazıp yeniden sorun.",
  },
};
const STATUS = {
  400: { title: "İstek okunamadı.", text: "Sayfayı yenileyip soruyu yeniden sorun." },
  413: { title: "İstek çok büyük.", text: "Soruyu kısaltıp yeniden sorun." },
  422: { title: "Bu soru gönderilemedi.", text: "Soru 1-1000 karakter olmalı ve görünür karakter içermelidir." },
  429: { title: "Dakikada en çok 10 soru sorulabilir.", text: "Sorunuz duruyor. Süre dolunca yeniden gönderebilirsiniz." },
  500: { title: "Beklenmeyen bir hata oluştu.", text: "Sorunuz duruyor, yeniden deneyebilirsiniz." },
  503: { title: "Şu anda cevap üretilemiyor.", text: "Sunucu meşgul ya da arama yanıt vermiyor. Sorunuz duruyor, birkaç dakika sonra yeniden deneyin." },
  504: { title: "Cevap 30 saniyede tamamlanamadı.", text: "Sorunuz duruyor. Yeniden deneyin ya da soruyu kısaltın." },
};
const UNKNOWN = { title: "Sunucuya ulaşılamadı.", text: "Beklenmeyen bir yanıt alındı ya da bağlantı kesildi. Sorunuz duruyor, yeniden deneyebilirsiniz." };
const MAX_RETRY_SECONDS = 3600;
// The server gives up after 30 seconds. The page waits a little longer, so the server's answer wins.
const FETCH_TIMEOUT_MS = 35000;
const PAST_LIMIT = 10;

const byId = (id) => document.getElementById(id);
const page = byId("page");
const form = byId("ask-form");
const input = byId("question");
const send = byId("send");
const output = byId("result");
const again = byId("again");
const past = byId("past");
const pastList = byId("past-list");
const tabs = Array.from(document.querySelectorAll(".tab"), readTab);

let busy = false;
let countdown = 0;
let asked = [];

function el(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = String(text);
  return node;
}

function button(className, text, onClick) {
  const node = el("button", className, text);
  node.type = "button";
  node.addEventListener("click", onClick);
  return node;
}

function readTab(node) {
  const part = (selector) => node.querySelector(selector);
  return {
    node, law: Number(node.dataset.law), name: node.dataset.name,
    row: part(".row"), example: part(".example"), which: part(".which"), number: part(".number"),
    quotes: part(".quotes"), copy: part(".copy"), cited: [], shown: 0,
  };
}

function lookup(table, key) {
  return Object.hasOwn(table, key) ? table[key] : UNKNOWN;
}

/* What the server may send */

function isCitation(c) {
  return c !== null && typeof c === "object" && Number.isInteger(c.kanun_no)
    && typeof c.madde_no === "string" && typeof c.snippet === "string";
}

function isAnswer(body) {
  return body !== null && typeof body === "object" && typeof body.answer === "string"
    && typeof body.refused === "boolean" && Array.isArray(body.citations)
    && body.citations.every(isCitation)
    && typeof body.disclaimer === "string" && body.disclaimer !== "";
}

function retrySeconds(response) {
  const raw = response.headers.get("Retry-After");
  const seconds = raw !== null && /^\d{1,4}$/.test(raw) ? Number(raw) : -1;
  return seconds >= 0 && seconds <= MAX_RETRY_SECONDS ? seconds : 0;
}

// "41", "5/A", "Ek 1", "Geçici 6": the word goes to the label, the number to the tag.
function readArticle(text) {
  const match = /^(?:(Ek|Geçici) )?(\d{1,3}(?:\/[A-ZÇĞİÖŞÜ])?)$/.exec(text);
  return match
    ? { kind: match[1] ? match[1] + " madde" : "Madde", number: match[2] }
    : { kind: "Madde " + text, number: "" };
}

/* Showing */

function show(state, nodes) {
  clearInterval(countdown);
  page.dataset.state = state;
  output.replaceChildren(...nodes);
  again.hidden = state === "idle";
  send.replaceChildren(el("span", null, state === "asking" ? "Aranıyor" : "Sor"));
  for (const tab of tabs) tab.row.disabled = state === "asking" || state === "answered";
}

function block(...nodes) {
  const node = el("div", "arrive");
  node.append(...nodes.filter(Boolean));
  return node;
}

function foot(note, label, id) {
  const row = el("p", "foot");
  if (note) row.append(el("span", null, note));
  if (typeof id === "string" && id !== "") row.append(el("span", null, label + id));
  return row.childElementCount > 0 ? row : null;
}

function showMessage(state, message, footer) {
  show(state, [block(el("p", "title", message.title), el("p", "advice", message.text), footer)]);
}

function showError(status, id, seconds = 0) {
  showMessage("failed", lookup(STATUS, status), foot("", "Hata kodu: ", id));
  output.firstElementChild.append(retryButton(seconds));
}

function retryButton(seconds) {
  const node = button("retry", "Yeniden dene", () => form.requestSubmit());
  let left = seconds;
  const tick = () => {
    node.disabled = left > 0;
    node.replaceChildren(left > 0 ? left + " saniye bekleyin" : "Yeniden dene");
    if (left === 0) clearInterval(countdown);
    left -= 1;
  };
  if (seconds > 0) {
    tick();
    countdown = setInterval(tick, 1000);
  }
  return node;
}

function showResult(body) {
  const footer = foot(body.disclaimer, "İstek kimliği: ", body.request_id);
  if (body.refused) {
    showMessage("refused", typeof body.reason === "string" ? lookup(REASONS, body.reason) : UNKNOWN, footer);
    return;
  }
  const size = body.answer.length > 320 ? " long" : body.answer.length > 95 ? " mid" : "";
  for (const tab of tabs) fillTab(tab, body.citations.filter((c) => c.kanun_no === tab.law));
  const opened = tabs.filter((tab) => tab.cited.length > 0);
  const basis = opened.map((tab) => cite(tab, tab.cited.map((c) => c.madde_no).join(" ve "))).join("; ");
  show("answered", [block(el("p", "answer" + size, body.answer), el("span", "sr", "Dayanak: " + basis), footer)]);
  for (const tab of opened) tab.node.classList.add("open");
}

/* The opened tab */

function cite(tab, article) {
  return tab.law + " sayılı " + tab.name + ", madde " + article;
}

function fillTab(tab, cited) {
  tab.cited = cited;
  if (cited.length === 0) return;
  tab.quotes.replaceChildren(...cited.map((c) => {
    const quote = el("div", "quote");
    quote.append(el("span", "label", "Getirilen metinden alıntı (ilk 300 karakter)"));
    quote.append(el("p", c.snippet.length < 170 ? "snippet brief" : "snippet", c.snippet));
    return quote;
  }));
  tab.which.replaceChildren(el("span"));
  if (cited.length > 1) {
    const list = el("div", "switch");
    list.append(el("span", "thumb"), ...cited.map((c, index) => {
      const node = button(null, readArticle(c.madde_no).number || c.madde_no, () => pick(tab, index));
      node.ariaLabel = "Madde " + c.madde_no;
      return node;
    }));
    tab.which.append(list);
  }
  pick(tab, 0);
}

function pick(tab, index) {
  const article = readArticle(tab.cited[index].madde_no);
  tab.shown = index;
  tab.which.firstElementChild.replaceWith(el("span", null, article.kind));
  Array.from(tab.quotes.children).forEach((quote, i) => { quote.hidden = i !== index; });
  tab.which.querySelectorAll("button").forEach((node, i) => { node.ariaPressed = String(i === index); });
  setNumber(tab.number, article.number);
  placeThumb(tab);
}

function placeThumb(tab) {
  const pressed = tab.which.querySelector("[aria-pressed=true]");
  if (!pressed) return;
  pressed.parentElement.style.setProperty("--x", pressed.offsetLeft + "px");
  pressed.parentElement.style.setProperty("--w", pressed.offsetWidth + "px");
}

// Digits are reels: when the number keeps its length they roll to the new value.
function setNumber(node, text) {
  const signs = Array.from(text);
  const rolls = /^\d+$/.test(text);
  node.role = "img";
  node.ariaLabel = text;
  node.classList.toggle("wide", text.length > 2);
  if (!rolls || node.querySelectorAll(".digit").length !== signs.length || node.querySelector(".still")) {
    node.replaceChildren(...signs.map((sign) => rolls ? reel() : el("span", "still", sign)));
  }
  if (rolls) signs.forEach((sign, i) => node.children[i].style.setProperty("--n", sign));
}

function reel() {
  const digit = el("span", "digit");
  const strip = el("span");
  strip.append(...Array.from("0123456789", (n) => el("i", null, n)));
  digit.append(strip);
  return digit;
}

/* Earlier questions: kept in memory only and shown again without asking the server */

function remember(question, body) {
  asked = [{ question, body }, ...asked.filter((item) => item.question !== question)].slice(0, PAST_LIMIT);
  pastList.replaceChildren(...asked.map((item) => {
    const entry = el("li");
    const node = button(null, undefined, () => recall(item));
    node.append(el("b", null, item.body.refused ? "yok" : item.body.citations[0]?.kanun_no ?? "yok"), el("span", null, item.question));
    entry.append(node);
    return entry;
  }));
  past.hidden = false;
}

function recall(item) {
  pastList.hidePopover();
  if (busy) return;
  input.value = item.question;
  closeTabs();
  showResult(item.body);
}

function closeTabs() {
  for (const tab of tabs) tab.node.classList.remove("open");
}

/* Asking */

async function ask(question) {
  const response = await fetch("../ask", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ question }),
    signal: AbortSignal.timeout(FETCH_TIMEOUT_MS),
  });
  const isJson = (response.headers.get("Content-Type") || "").includes("application/json");
  const body = isJson ? await response.json().catch(() => null) : null;
  if (response.status === 200 && isAnswer(body)) {
    remember(question, body);
    showResult(body);
    return;
  }
  const fromBody = body !== null && typeof body === "object" ? body.request_id : null;
  const id = typeof fromBody === "string" ? fromBody : response.headers.get("X-Request-ID");
  showError(response.status, id, response.status === 429 ? retrySeconds(response) : 0);
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const question = input.value.trim();
  if (busy || question === "") return;
  busy = true;
  input.readOnly = true;
  // On a phone the keyboard would cover the answer.
  if (matchMedia("(pointer: coarse)").matches) input.blur();
  closeTabs();
  show("asking", [block(el("p", "waiting", "Üç kanunda dayanak aranıyor. En çok 30 saniye sürer."))]);
  send.ariaDisabled = "true";
  try {
    await ask(question);
  } catch (error) {
    showError(error.name === "TimeoutError" ? 504 : 0, null);
  } finally {
    busy = false;
    input.readOnly = false;
    send.ariaDisabled = "false";
  }
});

input.addEventListener("keydown", (event) => {
  if (event.key !== "Enter" || event.shiftKey || event.isComposing) return;
  event.preventDefault();
  form.requestSubmit();
});

document.addEventListener("keydown", (event) => {
  if (event.key !== "/" || event.ctrlKey || event.metaKey || event.altKey || document.activeElement === input) return;
  event.preventDefault();
  input.focus();
});

again.addEventListener("click", () => {
  if (busy) return;
  closeTabs();
  input.value = "";
  show("idle", []);
  input.focus();
});

for (const tab of tabs) {
  tab.row.addEventListener("click", () => {
    input.value = tab.example.innerText;
    input.focus();
  });
  // The clipboard exists only on https and on this computer's own address.
  tab.copy.hidden = !navigator.clipboard;
  tab.copy.addEventListener("click", async () => {
    let done = "Kopyalandı";
    try {
      await navigator.clipboard.writeText(cite(tab, tab.cited[tab.shown].madde_no));
    } catch {
      done = "Kopyalanamadı";
    }
    tab.copy.replaceChildren(done);
    setTimeout(() => tab.copy.replaceChildren("Künyeyi kopyala"), 1800);
  });
}

new ResizeObserver(() => tabs.forEach(placeThumb)).observe(page);
