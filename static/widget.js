(function () {
  "use strict";
  if (window.__NMREC_CHAT_WIDGET_LOADED__) return;
  window.__NMREC_CHAT_WIDGET_LOADED__ = true;

  const script = document.currentScript;
  const API_BASE = ((script && script.dataset.apiBase) || new URL(script ? script.src : window.location.href).origin).replace(/\/$/, "");
  const POSITION = (script && String(script.dataset.position || "right").toLowerCase()) === "left" ? "left" : "right";
  const BRAND = (script && script.dataset.brand) || "NMREC Bot";
  const WELCOME = (script && script.dataset.welcome) || "Ask me about admissions, courses, fees, departments, placements or college facilities.";

  const css = `
    #nmrec-chat-root{position:fixed;bottom:20px;${POSITION}:20px;z-index:2147483000;font-family:Inter,ui-sans-serif,system-ui,-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif;color:#172033;font-size:14px;line-height:1.4;}
    #nmrec-chat-root *{box-sizing:border-box;}
    #nmrec-chat-root button,#nmrec-chat-root input{font:inherit;}
    #nmrec-launcher{width:60px;height:60px;border:0;border-radius:50%;display:flex;align-items:center;justify-content:center;color:white;background:#2367f5;box-shadow:0 7px 22px rgba(25,65,150,.28);cursor:pointer;transition:transform .15s ease,box-shadow .15s ease;}
    #nmrec-launcher:hover{transform:translateY(-2px);box-shadow:0 10px 25px rgba(25,65,150,.34);}
    #nmrec-launcher svg{width:29px;height:29px;}
    #nmrec-panel{display:none;position:absolute;bottom:74px;${POSITION}:0;width:360px;height:min(560px,calc(100dvh - 120px));min-height:390px;background:#fff;border:1px solid #e5e9f1;border-radius:18px;box-shadow:0 14px 48px rgba(23,32,51,.22);overflow:hidden;flex-direction:column;}
    #nmrec-panel.nmrec-open{display:flex;}
    #nmrec-head{display:flex;align-items:center;gap:11px;padding:15px 15px;background:linear-gradient(135deg,#2468f4,#3478ff);color:#fff;min-height:76px;}
    #nmrec-brand-icon{width:38px;height:38px;border-radius:12px;display:grid;place-items:center;background:rgba(255,255,255,.18);flex:0 0 auto;}
    #nmrec-brand-icon svg{width:22px;height:22px;}
    #nmrec-title{font-weight:700;font-size:16px;letter-spacing:.1px;}
    #nmrec-subtitle{opacity:.92;font-size:12px;margin-top:3px;}
    #nmrec-head-actions{margin-left:auto;display:flex;gap:5px;}
    #nmrec-head-actions button{border:0;background:transparent;color:white;width:31px;height:31px;border-radius:9px;cursor:pointer;font-size:20px;}
    #nmrec-head-actions button:hover{background:rgba(255,255,255,.15);}
    #nmrec-messages{flex:1;min-height:0;overflow-y:auto;padding:14px 13px 10px;background:#f7f9fc;scroll-behavior:smooth;}
    .nmrec-row{display:flex;gap:7px;align-items:flex-end;margin:0 0 12px;}
    .nmrec-row.nmrec-user{justify-content:flex-end;}
    .nmrec-avatar{width:27px;height:27px;flex:0 0 27px;border-radius:50%;display:grid;place-items:center;background:#e1eaff;color:#1d5de6;font-size:11px;font-weight:800;}
    .nmrec-bubble{max-width:86%;padding:11px 13px;border-radius:14px;background:#fff;border:1px solid #e6eaf1;color:#253047;white-space:normal;overflow-wrap:anywhere;box-shadow:0 1px 2px rgba(22,30,50,.025);line-height:1.55;}
    .nmrec-user .nmrec-bubble{background:#e8f0ff;border-color:#d7e4ff;border-bottom-right-radius:5px;white-space:pre-wrap;}
    .nmrec-row:not(.nmrec-user) .nmrec-bubble{border-bottom-left-radius:5px;}
    .nmrec-answer-lead{margin:0 0 8px;font-size:14.5px;line-height:1.5;font-weight:750;color:#172033;}
    .nmrec-answer-paragraph{margin:0 0 8px;}
    .nmrec-answer-paragraph:last-child{margin-bottom:0;}
    .nmrec-answer-heading{margin:10px 0 5px;font-weight:750;color:#263b5a;}
    .nmrec-answer-list{margin:4px 0 8px;padding-left:20px;}
    .nmrec-answer-list li{padding-left:2px;margin:0 0 5px;}
    .nmrec-answer-list li:last-child{margin-bottom:0;}
    .nmrec-sources{font-size:11px;color:#63718a;margin:5px 0 0 34px;display:flex;gap:7px;flex-wrap:wrap;}
    .nmrec-sources a{color:#245ed6;text-decoration:none;border-bottom:1px solid #b7cdfc;}
    .nmrec-sources a:hover{border-bottom-color:#245ed6;}
    .nmrec-typing{display:inline-flex;gap:4px;align-items:center;min-width:44px;}
    .nmrec-typing span{width:5px;height:5px;border-radius:50%;background:#8b98ae;animation:nmrec-bounce 1s infinite ease-in-out;}
    .nmrec-typing span:nth-child(2){animation-delay:.12s}.nmrec-typing span:nth-child(3){animation-delay:.24s}
    @keyframes nmrec-bounce{0%,60%,100%{transform:translateY(0);opacity:.55}30%{transform:translateY(-3px);opacity:1}}
    #nmrec-suggestions{display:flex;gap:7px;flex-wrap:wrap;padding:0 13px 11px;background:#f7f9fc;}
    .nmrec-chip{border:1px solid #dbe4f4;background:#fff;border-radius:20px;padding:7px 10px;font-size:11px;color:#28549f;cursor:pointer;}
    .nmrec-chip:hover{background:#edf3ff;border-color:#adc7ff;}
    #nmrec-compose{padding:11px 12px 12px;border-top:1px solid #e9edf4;background:#fff;display:flex;gap:8px;align-items:flex-end;}
    #nmrec-message-input{width:100%;min-width:0;resize:none;border:1px solid #dce2ec;border-radius:12px;padding:11px 12px;outline:none;color:#172033;background:#fff;min-height:43px;max-height:100px;}
    #nmrec-message-input:focus{border-color:#7ba5ff;box-shadow:0 0 0 3px rgba(54,115,255,.11);}
    #nmrec-send{width:43px;height:43px;flex:0 0 43px;border:0;border-radius:12px;background:#286af5;color:white;cursor:pointer;display:grid;place-items:center;}
    #nmrec-send:disabled{opacity:.45;cursor:not-allowed;}
    #nmrec-send svg{width:19px;height:19px;}
    #nmrec-footnote{text-align:center;background:white;color:#929bad;font-size:10px;padding:0 8px 7px;}
    @media(max-width:480px){#nmrec-chat-root{bottom:13px;${POSITION}:13px;}#nmrec-panel{width:calc(100vw - 26px);height:min(72dvh,570px);min-height:360px;bottom:72px;}#nmrec-launcher{width:56px;height:56px;} }
    @media(prefers-reduced-motion:reduce){#nmrec-chat-root *{animation:none!important;scroll-behavior:auto!important;transition:none!important;}}
  `;
  const style = document.createElement("style");
  style.textContent = css;
  document.head.appendChild(style);

  const root = document.createElement("div");
  root.id = "nmrec-chat-root";
  root.innerHTML = `
    <section id="nmrec-panel" role="dialog" aria-label="${escapeHTML(BRAND)}" aria-modal="false">
      <header id="nmrec-head">
        <div id="nmrec-brand-icon" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M4 5.8A2.8 2.8 0 0 1 6.8 3h10.4A2.8 2.8 0 0 1 20 5.8v7.4a2.8 2.8 0 0 1-2.8 2.8H10l-4.5 3V16A2.8 2.8 0 0 1 4 13.2z"/><path d="M8 8h8M8 11.5h5"/></svg></div>
        <div><div id="nmrec-title">${escapeHTML(BRAND)}</div><div id="nmrec-subtitle">College information assistant</div></div>
        <div id="nmrec-head-actions"><button type="button" id="nmrec-clear" aria-label="Clear conversation" title="Clear conversation">↺</button><button type="button" id="nmrec-close" aria-label="Close chat" title="Close">⌄</button></div>
      </header>
      <div id="nmrec-messages" aria-live="polite"></div>
      <div id="nmrec-suggestions">
        <button class="nmrec-chip" type="button">Admissions & counselling code</button>
        <button class="nmrec-chip" type="button">Courses and departments</button>
        <button class="nmrec-chip" type="button">Fees details</button>
      </div>
      <form id="nmrec-compose"><input id="nmrec-message-input" autocomplete="off" maxlength="1200" aria-label="Type your question" placeholder="Ask a question…"><button id="nmrec-send" type="submit" aria-label="Send question"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="m22 2-7 20-4-9-9-4Z"/><path d="M22 2 11 13"/></svg></button></form>
      <div id="nmrec-footnote">Answers are based on the NMREC website</div>
    </section>
    <button id="nmrec-launcher" type="button" aria-label="Open NMREC chat" aria-expanded="false"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M4 5.8A2.8 2.8 0 0 1 6.8 3h10.4A2.8 2.8 0 0 1 20 5.8v7.4a2.8 2.8 0 0 1-2.8 2.8H10l-4.5 3V16A2.8 2.8 0 0 1 4 13.2z"/><path d="M8 8h8M8 11.5h5"/></svg></button>
  `;
  document.body.appendChild(root);

  const panel = root.querySelector("#nmrec-panel");
  const launcher = root.querySelector("#nmrec-launcher");
  const messagesEl = root.querySelector("#nmrec-messages");
  const input = root.querySelector("#nmrec-message-input");
  const send = root.querySelector("#nmrec-send");
  const suggestions = root.querySelector("#nmrec-suggestions");
  const history = [];
  let busy = false;

  function escapeHTML(s) {
    return String(s).replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
  }

  function normalizeAnswerText(value) {
    let text = String(value || "").replace(/\r\n?/g, "\n").replace(/```[a-z]*\n?/gi, "");
    text = text.replace(/\*\*(.*?)\*\*/g, "$1").replace(/__(.*?)__/g, "$1");
    const lines = text.split("\n").map(line => line.replace(/[\t ]+/g, " ").trim());
    const cleaned = [];
    for (let line of lines) {
      if (!line) {
        if (cleaned.length && cleaned[cleaned.length - 1] !== "") cleaned.push("");
        continue;
      }
      // Ensure complete sentence punctuation without altering headings or URLs.
      const match = line.match(/^(\s*(?:[-•*]|\d+[.)])\s+)?(.*)$/);
      const prefix = match ? (match[1] || "") : "";
      let body = match ? match[2] : line;
      if (body && !/[:.!?;…]$/.test(body) && !/https?:\/\//i.test(body)) body += ".";
      line = prefix + body;
      cleaned.push(line);
    }
    while (cleaned[0] === "") cleaned.shift();
    while (cleaned[cleaned.length - 1] === "") cleaned.pop();
    return cleaned.join("\n").replace(/\n{3,}/g, "\n\n");
  }

  function renderStructuredAnswer(container, rawText) {
    const text = normalizeAnswerText(rawText);
    if (!text) {
      container.textContent = "I couldn't find a clear answer in the indexed NMREC website content.";
      return;
    }
    const lines = text.split("\n");
    const blocks = [];
    for (let i = 0; i < lines.length;) {
      if (!lines[i]) { i++; continue; }
      const first = lines[i];
      const isBullet = /^\s*[-•*]\s+/.test(first);
      const isNumbered = /^\s*\d+[.)]\s+/.test(first);
      if (isBullet || isNumbered) {
        const items = [];
        const ordered = isNumbered;
        while (i < lines.length && lines[i] && (ordered ? /^\s*\d+[.)]\s+/.test(lines[i]) : /^\s*[-•*]\s+/.test(lines[i]))) {
          items.push(lines[i].replace(/^\s*(?:[-•*]|\d+[.)])\s+/, ""));
          i++;
        }
        blocks.push({type: ordered ? "ol" : "ul", items});
        continue;
      }
      if (/^.{1,80}:$/.test(first) && !/^https?:/i.test(first)) {
        blocks.push({type: "heading", text: first.slice(0, -1)});
        i++;
        continue;
      }
      const paragraph = [];
      while (i < lines.length && lines[i] && !/^\s*[-•*]\s+/.test(lines[i]) && !/^\s*\d+[.)]\s+/.test(lines[i]) && !/^.{1,80}:$/.test(lines[i])) {
        paragraph.push(lines[i]);
        i++;
      }
      blocks.push({type: "paragraph", text: paragraph.join(" ")});
    }
    let leadUsed = false;
    for (const block of blocks) {
      if (block.type === "paragraph") {
        const el = document.createElement("p");
        if (!leadUsed) {
          el.className = "nmrec-answer-lead";
          leadUsed = true;
        } else {
          el.className = "nmrec-answer-paragraph";
        }
        el.textContent = block.text;
        container.appendChild(el);
      } else if (block.type === "heading") {
        const el = document.createElement("div");
        el.className = "nmrec-answer-heading";
        el.textContent = block.text;
        container.appendChild(el);
      } else {
        const list = document.createElement(block.type);
        list.className = "nmrec-answer-list";
        block.items.forEach(item => {
          const li = document.createElement("li");
          li.textContent = item;
          list.appendChild(li);
        });
        container.appendChild(list);
      }
    }
  }

  function openChat() {
    panel.classList.add("nmrec-open");
    launcher.setAttribute("aria-expanded", "true");
    launcher.style.display = "none";
    if (!messagesEl.childElementCount) addMessage("assistant", WELCOME);
    setTimeout(() => input.focus(), 50);
  }
  function closeChat() {
    panel.classList.remove("nmrec-open");
    launcher.style.display = "flex";
    launcher.setAttribute("aria-expanded", "false");
  }
  function addMessage(role, text, sources) {
    const row = document.createElement("div");
    row.className = "nmrec-row" + (role === "user" ? " nmrec-user" : "");
    if (role !== "user") {
      const avatar = document.createElement("div");
      avatar.className = "nmrec-avatar";
      avatar.textContent = "N";
      row.appendChild(avatar);
    }
    const bubble = document.createElement("div");
    bubble.className = "nmrec-bubble";
    if (role === "user") {
      bubble.textContent = text;
    } else {
      renderStructuredAnswer(bubble, text);
    }
    row.appendChild(bubble);
    messagesEl.appendChild(row);
    if (Array.isArray(sources) && sources.length && role !== "user") {
      const sourceRow = document.createElement("div");
      sourceRow.className = "nmrec-sources";
      sources.slice(0, 3).forEach((source, i) => {
        try {
          const u = new URL(source.url);
          if (u.protocol !== "https:" || !["www.nmrec.edu.in", "nmrec.edu.in"].includes(u.hostname)) return;
          if (i) { const sep = document.createElement("span"); sep.textContent = "·"; sourceRow.appendChild(sep); }
          const a = document.createElement("a");
          a.href = u.href; a.target = "_blank"; a.rel = "noopener noreferrer";
          a.textContent = source.title || "Official source";
          sourceRow.appendChild(a);
        } catch (_) { /* Ignore malformed source URL. */ }
      });
      if (sourceRow.childElementCount) messagesEl.appendChild(sourceRow);
    }
    messagesEl.scrollTop = messagesEl.scrollHeight;
  }
  function showTyping() {
    const row = document.createElement("div");
    row.className = "nmrec-row";
    row.id = "nmrec-typing-row";
    const avatar = document.createElement("div"); avatar.className = "nmrec-avatar"; avatar.textContent = "N";
    const bubble = document.createElement("div"); bubble.className = "nmrec-bubble";
    bubble.innerHTML = '<span class="nmrec-typing" aria-label="Finding an answer"><span></span><span></span><span></span></span>';
    row.appendChild(avatar); row.appendChild(bubble); messagesEl.appendChild(row);
    messagesEl.scrollTop = messagesEl.scrollHeight;
  }
  function removeTyping() { const el = messagesEl.querySelector("#nmrec-typing-row"); if (el) el.remove(); }
  async function ask(question) {
    const q = String(question || "").trim();
    if (!q || busy) return;
    busy = true; send.disabled = true; input.value = "";
    addMessage("user", q);
    showTyping();
    try {
      const payload = { message: q, history: history.slice(-8) };
      const response = await fetch(API_BASE + "/api/chat", {
        method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload)
      });
      const data = await response.json().catch(() => ({}));
      removeTyping();
      if (!response.ok) throw new Error(data.error || "The chat service is temporarily unavailable.");
      addMessage("assistant", data.answer || "I couldn't find an answer in the indexed website content.", data.sources || []);
      history.push({role:"user",content:q},{role:"assistant",content:data.answer || ""});
    } catch (error) {
      removeTyping();
      addMessage("assistant", error.message || "Sorry, I couldn't connect just now. Please try again.");
    } finally {
      busy = false; send.disabled = false; input.focus();
    }
  }
  launcher.addEventListener("click", openChat);
  root.querySelector("#nmrec-close").addEventListener("click", closeChat);
  root.querySelector("#nmrec-clear").addEventListener("click", () => {
    history.length = 0; messagesEl.innerHTML = ""; addMessage("assistant", WELCOME); input.focus();
  });
  root.querySelector("#nmrec-compose").addEventListener("submit", e => { e.preventDefault(); ask(input.value); });
  input.addEventListener("keydown", e => {
    if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); ask(input.value); }
  });
  suggestions.querySelectorAll("button").forEach(button => button.addEventListener("click", () => {
    const label = button.textContent;
    const questions = {
      "Admissions & counselling code": "How do I find admissions information and what are the counselling codes?",
      "Courses and departments": "Which courses and departments are listed on the NMREC website?",
      "Fees details": "Where can I find the latest course fees details?"
    };
    ask(questions[label] || label);
  }));
})();
