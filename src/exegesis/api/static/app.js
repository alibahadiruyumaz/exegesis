"use strict";

// Everything that comes from the server is shown through el(), the one place that writes text.
const REASON_TEXT = {
  low_retrieval: "Kaynaklarda bu soruyla yeterince ilgili madde bulunamadı.",
  no_source: "Kaynaklarda bu sorunun cevabı yok, bu yüzden cevap verilmedi.",
  unverified: "Bir cevap üretildi ama madde atıfları doğrulanamadı, bu yüzden gösterilmiyor.",
};
const STATUS_TEXT = {
  400: "İstek okunamadı.",
  413: "İstek çok büyük.",
  422: "Soru 1-1000 karakter olmalı ve görünür karakter içermelidir.",
  500: "Beklenmeyen bir hata oluştu.",
  503: "Servis şu an kullanılamıyor. Biraz sonra tekrar deneyin.",
};
const GENERIC_TEXT = "Sunucuya ulaşılamadı veya beklenmeyen bir yanıt alındı.";
const MAX_RETRY_SECONDS = 3600;

const form = document.getElementById("ask-form");
const input = document.getElementById("question");
const button = document.getElementById("send");
const output = document.getElementById("result");

function el(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.classList.add(className);
  if (text !== undefined) node.textContent = String(text);
  return node;
}

function show(nodes) {
  output.replaceChildren(...nodes.filter(Boolean));
}

function lookup(table, key) {
  return Object.hasOwn(table, key) ? table[key] : GENERIC_TEXT;
}

function reasonText(reason) {
  return typeof reason === "string" ? lookup(REASON_TEXT, reason) : GENERIC_TEXT;
}

function retryText(response) {
  const raw = response.headers.get("Retry-After");
  const seconds = raw !== null && /^\d{1,4}$/.test(raw) ? Number(raw) : -1;
  if (Number.isInteger(seconds) && seconds >= 0 && seconds <= MAX_RETRY_SECONDS) {
    return "Çok fazla istek. " + seconds + " saniye sonra tekrar deneyin.";
  }
  return "Çok fazla istek. Biraz sonra tekrar deneyin.";
}

function requestIdLine(label, id) {
  return typeof id === "string" && id !== "" ? el("p", "meta", label + id) : null;
}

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

function showError(response, body) {
  const text = response.status === 429 ? retryText(response) : lookup(STATUS_TEXT, response.status);
  const fromBody = body !== null && typeof body === "object" ? body.request_id : null;
  const id = typeof fromBody === "string" ? fromBody : response.headers.get("X-Request-ID");
  show([el("p", "error", text), requestIdLine("Hata kodu: ", id)]);
}

function citationNode(c) {
  const details = el("details", "citation");
  details.append(el("summary", null, c.kanun_no + " sayılı Kanun, madde " + c.madde_no));
  details.append(el("p", "label", "Getirilen metinden alıntı (ilk 300 karakter)"));
  details.append(el("p", "snippet", c.snippet));
  return details;
}

function showAnswer(body) {
  const nodes = [];
  if (body.refused) {
    nodes.push(el("p", "refusal", reasonText(body.reason)));
  } else {
    const list = el("div", "citations");
    list.append(...body.citations.map(citationNode));
    nodes.push(el("p", "answer", body.answer), el("h2", null, "Atıflar"), list);
  }
  nodes.push(el("p", "disclaimer", body.disclaimer));
  nodes.push(requestIdLine("İstek kimliği: ", body.request_id));
  show(nodes);
}

async function ask(question) {
  const response = await fetch("../ask", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ question }),
  });
  const isJson = (response.headers.get("Content-Type") || "").includes("application/json");
  const body = isJson ? await response.json().catch(() => null) : null;
  if (response.status === 200 && isAnswer(body)) {
    showAnswer(body);
  } else {
    showError(response, body);
  }
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  button.disabled = true;
  try {
    await ask(input.value);
  } catch {
    show([el("p", "error", GENERIC_TEXT)]);
  } finally {
    button.disabled = false;
  }
});
