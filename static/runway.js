(() => {
  const box = document.querySelector("[data-runway]");
  if (!box) return;
  const still = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const looks = [...box.querySelectorAll("[data-look]")];
  // front row: tap to flip between the finished look and its sketch
  box.querySelectorAll("[data-flip]").forEach((b) => b.addEventListener("click", () => b.classList.toggle("flipped")));

  /* ---------- shop the look: a side panel (a bottom sheet on phones) ---------- */
  const sl = box.querySelector("[data-sl]");
  const body = sl && sl.querySelector("[data-sl-body]");
  const panel = sl && sl.querySelector(".sl-panel");
  const total = box.querySelectorAll("template[id^='sl-']").length;
  let cur = 0, back = null;
  const inCart = (id) => { try { return (JSON.parse(localStorage.getItem("pbr_cart")) || []).some((x) => x.id === id); } catch { return false; } };
  function paintAdd() {
    body.querySelectorAll("[data-add-cart]").forEach((b) => {
      const on = inCart(JSON.parse(b.dataset.addCart).id);
      b.classList.toggle("in-cart", on);
      const l = b.querySelector("[data-cart-label]"); if (l) l.textContent = on ? "Added ♡ View your cart" : "Add to cart";
    });
  }
  function show(n, swap) {
    const t = document.getElementById("sl-" + n);
    if (!t) return;
    cur = n;
    body.replaceChildren(t.content.cloneNode(true));
    sl.querySelector("[data-sl-count]").textContent = n + " / " + total;
    paintAdd();
    if (swap) { body.classList.remove("sl-swap"); void body.offsetWidth; body.classList.add("sl-swap"); }
  }
  function open(n, from) {
    back = from || document.activeElement;
    show(n);
    sl.hidden = false;
    document.documentElement.classList.add("sl-lock");
    requestAnimationFrame(() => { sl.classList.add("open"); panel.focus({ preventScroll: true }); });
  }
  function close() {
    sl.classList.remove("open");
    document.documentElement.classList.remove("sl-lock");
    setTimeout(() => { sl.hidden = true; }, still ? 0 : 380);
    if (back && back.focus) back.focus({ preventScroll: true });
  }
  if (sl) {
    box.addEventListener("click", (e) => {
      const b = e.target.closest("[data-shop]");
      if (b) { e.preventDefault(); open(+b.dataset.shop, b); return; }
      if (e.target.closest("[data-sl-close]")) return close();
      const st = e.target.closest("[data-sl-step]");
      if (st) show(((cur - 1 + +st.dataset.slStep + total) % total) + 1, true);
    });
    // the cart script adds the item first; then the button says so
    document.addEventListener("click", (e) => { if (e.target.closest(".sl [data-add-cart]")) setTimeout(paintAdd, 0); });
    document.addEventListener("keydown", (e) => {
      if (sl.hidden) return;
      if (e.key === "Escape") close();
      else if (e.key === "ArrowRight") show((cur % total) + 1, true);
      else if (e.key === "ArrowLeft") show(((cur - 2 + total) % total) + 1, true);
      else if (e.key === "Tab") { // keep focus inside the panel
        const f = [...panel.querySelectorAll("a[href], button:not([disabled])")].filter((x) => x.offsetParent);
        if (!f.length) return;
        if (e.shiftKey && document.activeElement === f[0]) { e.preventDefault(); f[f.length - 1].focus(); }
        else if (!e.shiftKey && document.activeElement === f[f.length - 1]) { e.preventDefault(); f[0].focus(); }
      }
    });
    // swipe down on the phone sheet to close it
    let y0 = null;
    panel.addEventListener("touchstart", (e) => { y0 = panel.scrollTop <= 0 ? e.touches[0].clientY : null; }, { passive: true });
    panel.addEventListener("touchend", (e) => { if (y0 !== null && e.changedTouches[0].clientY - y0 > 90) close(); y0 = null; });
  }

  /* ---------- the rack: pieces sway when they come into view ---------- */
  const rack = box.querySelector(".rk");
  if (still || !("IntersectionObserver" in window)) { looks.forEach((l) => l.classList.add("in")); if (rack) rack.classList.add("in"); return; }
  box.classList.add("lb-live");
  const io = new IntersectionObserver((es) => es.forEach((e) => {
    if (e.isIntersecting) { e.target.classList.add("in"); io.unobserve(e.target); }
  }), { rootMargin: "0px 0px -25% 0px" });
  looks.forEach((l) => io.observe(l));
  if (rack) io.observe(rack);
})();
