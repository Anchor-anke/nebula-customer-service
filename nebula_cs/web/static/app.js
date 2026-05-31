(function () {
  let sessionId = null;
  let typingEl = null;
  let activeStreamAbort = null;
  let pendingImage = null;

  const MAX_IMAGE_BYTES = 4 * 1024 * 1024;
  const log = document.getElementById("log");
  const welcome = document.getElementById("welcome");
  const input = document.getElementById("input");
  const sendBtn = document.getElementById("send");
  const imageInput = document.getElementById("image-input");
  const imagePreview = document.getElementById("image-preview");
  const previewImg = document.getElementById("preview-img");
  const clearImageBtn = document.getElementById("clear-image");
  const dropStrip = document.getElementById("drop-strip");
  const dropOverlay = document.getElementById("drop-overlay");
  const chatWrap = document.getElementById("chat-wrap");

  function hideWelcome() {
    if (welcome && welcome.parentNode) welcome.remove();
  }

  function formatTime() {
    return new Date().toLocaleTimeString("zh-CN", { hour: "2-digit", minute: "2-digit" });
  }

  function autoResizeTextarea() {
    if (!input) return;
    input.style.height = "auto";
    input.style.height = Math.min(input.scrollHeight, 120) + "px";
  }

  async function ensureSession() {
    if (sessionId) return sessionId;
    const r = await fetch("/api/sessions", { method: "POST" });
    const j = await r.json();
    sessionId = j.session_id;
    return sessionId;
  }

  function scrollToBottom() {
    if (log) log.scrollTop = log.scrollHeight;
  }

  function appendMessage(role, text, imageDataUrl) {
    hideWelcome();
    const row = document.createElement("div");
    row.className = "msg-row " + (role === "user" ? "user" : "bot");
    const avatar = document.createElement("div");
    avatar.className = "avatar";
    avatar.textContent = role === "user" ? "我" : "客";
    const wrap = document.createElement("div");
    wrap.className = "bubble-wrap";
    const bubble = document.createElement("div");
    bubble.className = "bubble";
    if (imageDataUrl) {
      const img = document.createElement("img");
      img.className = "msg-image";
      img.src = imageDataUrl;
      img.alt = "图片";
      bubble.appendChild(img);
    }
    if (text) {
      const span = document.createElement("span");
      span.textContent = text;
      bubble.appendChild(span);
    }
    const time = document.createElement("div");
    time.className = "msg-time";
    time.textContent = formatTime();
    wrap.appendChild(bubble);
    wrap.appendChild(time);
    row.appendChild(avatar);
    row.appendChild(wrap);
    log.appendChild(row);
    scrollToBottom();
    return row;
  }

  function showTyping(label) {
    hideWelcome();
    const hintText = label || "正在输入…";
    if (typingEl) {
      const hint = typingEl.querySelector(".typing-status");
      if (hint) hint.textContent = hintText;
      return;
    }
    typingEl = document.createElement("div");
    typingEl.className = "msg-row bot";
    typingEl.innerHTML =
      '<div class="avatar">客</div><div class="bubble-wrap typing-row">' +
      '<div class="bubble typing" aria-hidden="true">' +
      '<span class="dot"></span><span class="dot"></span><span class="dot"></span></div>' +
      '<span class="typing-status">' +
      hintText +
      "</span></div>";
    log.appendChild(typingEl);
    scrollToBottom();
  }

  function hideTyping() {
    if (typingEl) {
      typingEl.remove();
      typingEl = null;
    }
  }

  function clearPendingImage() {
    pendingImage = null;
    if (imagePreview) imagePreview.classList.remove("visible");
    if (imageInput) imageInput.value = "";
  }

  function showImagePreview(dataUrl) {
    if (previewImg) previewImg.src = dataUrl;
    if (imagePreview) imagePreview.classList.add("visible");
  }

  function loadImageFile(file) {
    if (!file || !file.type.startsWith("image/")) {
      alert("请拖入图片文件（JPG / PNG / WebP / GIF）");
      return;
    }
    if (file.size > MAX_IMAGE_BYTES) {
      alert("图片请小于 4MB");
      return;
    }
    const reader = new FileReader();
    reader.onload = () => {
      const dataUrl = String(reader.result || "");
      const comma = dataUrl.indexOf(",");
      pendingImage = {
        base64: comma >= 0 ? dataUrl.slice(comma + 1) : "",
        mime: file.type || "image/jpeg",
        dataUrl,
      };
      showImagePreview(dataUrl);
    };
    reader.readAsDataURL(file);
  }

  function setDragActive(active) {
    if (dropOverlay) dropOverlay.classList.toggle("visible", active);
    if (dropStrip) dropStrip.classList.toggle("drag-over", active);
    if (chatWrap) chatWrap.classList.toggle("drag-over", active);
  }

  function bindDropTarget(el) {
    if (!el) return;
    el.addEventListener("dragenter", (e) => {
      e.preventDefault();
      setDragActive(true);
    });
    el.addEventListener("dragover", (e) => {
      e.preventDefault();
      if (e.dataTransfer) e.dataTransfer.dropEffect = "copy";
      setDragActive(true);
    });
    el.addEventListener("dragleave", (e) => {
      if (e.currentTarget === el && !el.contains(e.relatedTarget)) {
        setDragActive(false);
      }
    });
    el.addEventListener("drop", (e) => {
      e.preventDefault();
      setDragActive(false);
      const file = e.dataTransfer && e.dataTransfer.files && e.dataTransfer.files[0];
      if (file) loadImageFile(file);
    });
  }

  async function sendMessage(text) {
    const trimmed = (text || "").trim();
    if (!trimmed && !pendingImage) return;

    if (activeStreamAbort) {
      activeStreamAbort.abort();
      activeStreamAbort = null;
    }
    const streamAbort = new AbortController();
    activeStreamAbort = streamAbort;

    sendBtn.disabled = true;
    const hadImage = !!pendingImage;
    const imgForUi = pendingImage ? pendingImage.dataUrl : null;
    appendMessage("user", trimmed || (hadImage ? "（图片）" : ""), imgForUi);
    const payload = {
      content: trimmed,
      image_base64: pendingImage ? pendingImage.base64 : null,
      image_mime: pendingImage ? pendingImage.mime : null,
    };
    clearPendingImage();
    input.value = "";
    autoResizeTextarea();
    showTyping(hadImage ? "正在看图…" : "正在查看信息…");

    try {
      const sid = await ensureSession();
      const resp = await fetch(`/api/sessions/${sid}/messages/stream`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
        signal: streamAbort.signal,
      });

      if (!resp.ok) throw new Error("请求失败");

      const reader = resp.body.getReader();
      const dec = new TextDecoder();
      let buf = "";
      let firstChunk = true;

      while (true) {
        const { value, done } = await reader.read();
        if (done) break;
        buf += dec.decode(value, { stream: true });
        const parts = buf.split("\n\n");
        buf = parts.pop() || "";

        for (const p of parts) {
          if (!p.startsWith("data:")) continue;
          const line = p.replace(/^data:\s*/, "").trim();
          if (!line) continue;
          const obj = JSON.parse(line);

          if (obj.error) {
            hideTyping();
            appendMessage("bot", String(obj.error));
            continue;
          }
          if (obj.phase === "thinking") {
            showTyping(obj.vision ? "正在看图…" : "正在查看信息…");
            continue;
          }
          if (obj.phase === "typing") {
            showTyping(obj.vision ? "正在看图…" : "正在输入…");
            continue;
          }
          if (obj.done) {
            hideTyping();
            continue;
          }
          if (typeof obj.text === "string") {
            if (firstChunk) {
              hideTyping();
              firstChunk = false;
            }
            appendMessage("bot", obj.text);
          }
        }
      }
      hideTyping();
    } catch (err) {
      if (err.name !== "AbortError") {
        hideTyping();
        appendMessage("bot", "网络或服务异常，请稍后重试。");
        console.error(err);
      }
    } finally {
      if (activeStreamAbort === streamAbort) {
        activeStreamAbort = null;
      }
      sendBtn.disabled = false;
      input.focus();
    }
  }

  bindDropTarget(chatWrap);
  bindDropTarget(dropStrip);

  if (dropStrip && imageInput) {
    dropStrip.addEventListener("click", () => imageInput.click());
    dropStrip.addEventListener("keydown", (e) => {
      if (e.key === "Enter" || e.key === " ") {
        e.preventDefault();
        imageInput.click();
      }
    });
    imageInput.addEventListener("change", () => {
      const file = imageInput.files && imageInput.files[0];
      if (file) loadImageFile(file);
    });
  }
  if (clearImageBtn) clearImageBtn.addEventListener("click", clearPendingImage);

  document.addEventListener("dragend", () => setDragActive(false));

  sendBtn.addEventListener("click", () => sendMessage(input.value));

  input.addEventListener("keydown", (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      sendMessage(input.value);
    }
  });

  input.addEventListener("input", autoResizeTextarea);

  document.querySelectorAll(".chip").forEach((btn) => {
    btn.addEventListener("click", () => {
      const prompt = btn.getAttribute("data-prompt");
      if (prompt) {
        input.value = prompt;
        autoResizeTextarea();
        sendMessage(prompt);
      }
    });
  });
  autoResizeTextarea();
})();
