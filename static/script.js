
document.addEventListener("DOMContentLoaded", () => {
  // Theme
  const root = document.documentElement;
  const themeToggle = document.getElementById("themeToggle");
  const savedTheme = localStorage.getItem("theme");
  const initialTheme = savedTheme || (window.matchMedia("(prefers-color-scheme: light)").matches ? "light" : "dark");
  root.setAttribute("data-theme", initialTheme);
  if (themeToggle) themeToggle.textContent = initialTheme === "light" ? "🌙" : "☀️";
  themeToggle?.addEventListener("click", () => {
    const next = root.getAttribute("data-theme") === "light" ? "dark" : "light";
    root.setAttribute("data-theme", next);
    localStorage.setItem("theme", next);
    themeToggle.textContent = next === "light" ? "🌙" : "☀️";
  });

  // Cart drawer
  const openCartBtn = document.getElementById("openCartBtn");
  const closeCartBtn = document.getElementById("closeCartBtn");
  const cartDrawer = document.getElementById("cartDrawer");
  const cartItemsEl = document.getElementById("cartItems");
  const cartSubtotalEl = document.getElementById("cartSubtotal");
  const cartFeesEl = document.getElementById("cartFees");
  const cartTotalEl = document.getElementById("cartTotal");
  const checkoutRestaurantId = document.getElementById("checkoutRestaurantId");
  const checkoutItemName = document.getElementById("checkoutItemName");
  const checkoutSubtotalValue = document.getElementById("checkoutSubtotalValue");
  let cart = [];

  function money(n){ return `$${Number(n).toFixed(2)}`; }

  function renderCart(){
    if (!cartItemsEl) return;
    if (!cart.length){
      cartItemsEl.innerHTML = `<p class="muted">Your cart is empty.</p>`;
      if (cartSubtotalEl) cartSubtotalEl.textContent = "$0.00";
      if (cartFeesEl) cartFeesEl.textContent = "$0.00";
      if (cartTotalEl) cartTotalEl.textContent = "$0.00";
      return;
    }
    let subtotal = 0, fees = 0;
    cartItemsEl.innerHTML = "";
    cart.forEach((item) => {
      subtotal += item.price;
      fees += item.delivery + item.service;
      const line = document.createElement("div");
      line.className = "cart-line";
      line.innerHTML = `<strong>${item.name}</strong><div class="muted">${item.restaurant}</div><div class="muted">${money(item.price)}</div>`;
      cartItemsEl.appendChild(line);
    });
    const total = subtotal + fees;
    cartSubtotalEl.textContent = money(subtotal);
    cartFeesEl.textContent = money(fees);
    cartTotalEl.textContent = money(total);
    if (checkoutRestaurantId) checkoutRestaurantId.value = String(cart[0].restaurantId);
    if (checkoutItemName) checkoutItemName.value = cart.map(c => c.name).join(", ");
    if (checkoutSubtotalValue) checkoutSubtotalValue.value = subtotal.toFixed(2);
  }

  openCartBtn?.addEventListener("click", () => cartDrawer?.classList.add("open"));
  closeCartBtn?.addEventListener("click", () => cartDrawer?.classList.remove("open"));

  document.querySelectorAll(".add-to-cart-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      const card = btn.closest(".restaurant-card");
      if (!card) return;
      const restaurant = card.dataset.name || "Restaurant";
      const restaurantId = Number(card.dataset.restaurantId || "0");
      const price = Number(card.dataset.price || "0");
      const delivery = Number(card.dataset.delivery || "0");
      const service = Number(card.dataset.service || "0");
      const firstPreview = card.querySelector(".item-preview span");
      const name = firstPreview ? firstPreview.textContent.trim() : `${restaurant} sample order`;
      cart.push({ restaurant, restaurantId, name, price, delivery, service });
      renderCart();
      cartDrawer?.classList.add("open");
    });
  });

  renderCart();

  // Chat widget
  const launcher = document.getElementById("chatLauncher");
  const widget = document.getElementById("chatWidget");
  const closeWidget = document.getElementById("closeChatWidget");
  const chatForm = document.getElementById("chatForm");
  const chatInput = document.getElementById("chatInput");
  const chatMessages = document.getElementById("chatMessages");
  const chatFileInput = document.getElementById("chatFileInput");
  const attachmentPreview = document.getElementById("attachmentPreview");
  const clearAttachmentsBtn = document.getElementById("clearAttachmentsBtn");
  const screenShareBtn = document.getElementById("screenShareBtn");
  const takeShotBtn = document.getElementById("takeShotBtn");
  const sharePreviewWrap = document.getElementById("sharePreviewWrap");
  const sharePreview = document.getElementById("sharePreview");
  const shareCanvas = document.getElementById("shareCanvas");
  let currentStream = null;

  function addMessage(text, role="bot"){
    if (!chatMessages) return;
    const div = document.createElement("div");
    div.className = `message ${role}`;
    div.textContent = text;
    chatMessages.appendChild(div);
    chatMessages.scrollTop = chatMessages.scrollHeight;
  }

  launcher?.addEventListener("click", () => widget?.classList.toggle("hidden"));
  closeWidget?.addEventListener("click", () => widget?.classList.add("hidden"));

  chatFileInput?.addEventListener("change", (e) => {
    const files = Array.from(e.target.files || []);
    files.forEach(file => {
      const box = document.createElement("div");
      box.className = "attach-item";
      const meta = document.createElement("div");
      meta.innerHTML = `<strong>${file.name}</strong><div class="muted tiny">${file.type || "file"} • ${(file.size/1024).toFixed(1)} KB</div>`;
      box.appendChild(meta);

      const url = URL.createObjectURL(file);
      if (file.type.startsWith("image/")) {
        const img = document.createElement("img");
        img.src = url;
        img.alt = file.name;
        box.appendChild(img);
      } else if (file.type.startsWith("video/")) {
        const video = document.createElement("video");
        video.src = url;
        video.controls = true;
        box.appendChild(video);
      } else if (file.type.startsWith("audio/")) {
        const audio = document.createElement("audio");
        audio.src = url;
        audio.controls = true;
        box.appendChild(audio);
      }
      attachmentPreview?.appendChild(box);
    });
    if (files.length) addMessage(`Attached ${files.length} file(s) locally for preview.`, "bot");
  });

  clearAttachmentsBtn?.addEventListener("click", () => {
    if (attachmentPreview) attachmentPreview.innerHTML = "";
    if (chatFileInput) chatFileInput.value = "";
    addMessage("Local attachments cleared.", "bot");
  });

  async function startScreenShare(){
    if (!navigator.mediaDevices?.getDisplayMedia) {
      addMessage("Screen sharing is not supported in this browser.", "bot");
      return;
    }
    try {
      currentStream = await navigator.mediaDevices.getDisplayMedia({ video: true, audio: true });
      sharePreview.srcObject = currentStream;
      sharePreviewWrap?.classList.remove("hidden");
      addMessage("Screen share started.", "bot");
      const track = currentStream.getVideoTracks()[0];
      track?.addEventListener("ended", () => {
        sharePreview.srcObject = null;
        sharePreviewWrap?.classList.add("hidden");
        currentStream = null;
        addMessage("Screen share stopped.", "bot");
      });
    } catch (err) {
      addMessage("Screen share was cancelled or blocked.", "bot");
    }
  }

  screenShareBtn?.addEventListener("click", startScreenShare);

  takeShotBtn?.addEventListener("click", () => {
    if (!currentStream || !sharePreview || !shareCanvas) {
      addMessage("Start screen sharing before taking a screenshot.", "bot");
      return;
    }
    const videoWidth = sharePreview.videoWidth || 1280;
    const videoHeight = sharePreview.videoHeight || 720;
    shareCanvas.width = videoWidth;
    shareCanvas.height = videoHeight;
    const ctx = shareCanvas.getContext("2d");
    ctx.drawImage(sharePreview, 0, 0, videoWidth, videoHeight);
    const dataUrl = shareCanvas.toDataURL("image/png");

    const box = document.createElement("div");
    box.className = "attach-item";
    box.innerHTML = `<strong>shared-screen-screenshot.png</strong><div class="muted tiny">Captured from active screen share</div>`;
    const img = document.createElement("img");
    img.src = dataUrl;
    box.appendChild(img);
    attachmentPreview?.appendChild(box);

    const a = document.createElement("a");
    a.href = dataUrl;
    a.download = "shared-screen-screenshot.png";
    a.click();

    addMessage("Screenshot captured from the shared screen preview.", "bot");
  });

  chatForm?.addEventListener("submit", async (e) => {
    e.preventDefault();
    const message = (chatInput?.value || "").trim();
    if (!message) return;
    addMessage(message, "user");
    chatInput.value = "";

    try {
      const res = await fetch("/api/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message })
      });
      const data = await res.json();
      addMessage(data.reply || "No reply returned.", "bot");
    } catch (err) {
      addMessage("Network error. The assistant could not respond.", "bot");
    }
  });
});
