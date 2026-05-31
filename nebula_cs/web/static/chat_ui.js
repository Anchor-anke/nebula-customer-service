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
          const hint = typingEl.querySelector(".typing-hint");
          if (hint) hint.textContent = hintText;
          return;
        }
        typingEl = document.createElement("div");
        typingEl.className = "msg-row bot";
        typingEl.innerHTML =
          '<div class="avatar">客</div><div class="bubble-wrap"><div class="bubble typing" aria-label="' +
          hintText +
          '"><span></span><span></span><span></span><span class="typing-hint">' +
          hintText +
          "</div></div>";
        log.appendChild(typingEl);
        scrollToBottom();
      }

      function hideTyping() {
        if (typingEl) {
          typingEl.remove();
          typingEl = null;
        }
      }

      async function sendMessage(text) {
        const trimmed = (text || "").trim();
        if (!trimmed && !pendingImage) return;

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
          hideTyping();
          appendMessage("bot", "网络或服务异常，请稍后重试。");
          console.error(err);
        } finally {
          sendBtn.disabled = false;
          input.focus();
        }
      }
