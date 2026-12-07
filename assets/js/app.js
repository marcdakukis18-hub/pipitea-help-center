/* PiPi Tea Help Center - search + contact form.
   No dependencies. Search runs in the browser over search-index.json. */
(function () {
  "use strict";

  var ROOT = document.documentElement.getAttribute("data-root") || "";
  // The support address is a site setting: edit assets/js/config.js (see README).
  var SUPPORT_EMAIL = String((window.HELP_CENTER && window.HELP_CENTER.supportEmail) || "").trim();
  var indexPromise = null;

  function loadIndex() {
    if (!indexPromise) {
      indexPromise = fetch(ROOT + "search-index.json")
        .then(function (r) { if (!r.ok) throw new Error("index"); return r.json(); })
        .catch(function () { indexPromise = null; return []; });
    }
    return indexPromise;
  }

  function norm(s) {
    return String(s || "").toLowerCase().replace(/[’']/g, "").replace(/[^a-z0-9]+/g, " ").trim();
  }

  function terms(q) {
    return norm(q).split(" ").filter(function (t) { return t.length > 1; }).map(function (t) {
      return t.length > 3 && t.charAt(t.length - 1) === "s" ? t.slice(0, -1) : t;
    });
  }

  function search(index, q) {
    var ts = terms(q);
    if (!ts.length) return [];
    var phrase = norm(q);
    var out = [];
    index.forEach(function (d) {
      var title = norm(d.t), cat = norm(d.c), text = norm(d.x);
      var score = 0;
      for (var i = 0; i < ts.length; i++) {
        var t = ts[i], s = 0;
        if (title.indexOf(t) > -1) s += 5;
        if (cat.indexOf(t) > -1) s += 2;
        if (text.indexOf(t) > -1) s += 1;
        if (!s) return;               // every word must appear somewhere
        score += s;
      }
      if (title.indexOf(phrase) > -1) score += 8;
      if (title.indexOf(ts[0]) === 0) score += 2;
      out.push({ d: d, score: score });
    });
    out.sort(function (a, b) { return b.score - a.score || a.d.t.localeCompare(b.d.t); });
    return out.slice(0, 8).map(function (o) { return o.d; });
  }

  function initSearch(form) {
    var input = form.querySelector(".search-input");
    var list = form.querySelector(".search-results");
    var status = form.querySelector(".search-status");
    var active = -1, items = [], timer = null;

    function close() {
      list.hidden = true;
      input.setAttribute("aria-expanded", "false");
      input.removeAttribute("aria-activedescendant");
      active = -1;
    }

    function setActive(n) {
      var links = list.querySelectorAll("a[role=option]");
      if (!links.length) return;
      active = (n + links.length) % links.length;
      links.forEach(function (a, i) { a.setAttribute("aria-selected", i === active ? "true" : "false"); });
      input.setAttribute("aria-activedescendant", links[active].id);
      links[active].scrollIntoView({ block: "nearest" });
    }

    function render(q) {
      list.textContent = "";
      active = -1;
      if (!terms(q).length) { close(); if (status) status.textContent = ""; return; }
      loadIndex().then(function (index) {
        if (input.value !== q) return;              // stale
        items = search(index, q);
        if (!items.length) {
          var li = document.createElement("li");
          li.className = "search-empty";
          li.appendChild(document.createTextNode("No answers found for “" + q.trim() + "”. Try fewer words, or "));
          var a = document.createElement("a");
          a.href = ROOT + "index.html#contact";
          a.textContent = "contact our team";
          li.appendChild(a);
          li.appendChild(document.createTextNode("."));
          list.appendChild(li);
          if (status) status.textContent = "No results";
        } else {
          items.forEach(function (d, i) {
            var li = document.createElement("li");
            li.setAttribute("role", "presentation");
            var a = document.createElement("a");
            a.href = ROOT + d.u;
            a.id = (form.id || "s") + "-opt-" + i;
            a.setAttribute("role", "option");
            a.setAttribute("aria-selected", "false");
            var t = document.createElement("span");
            t.className = "r-title"; t.textContent = d.t;
            var c = document.createElement("span");
            c.className = "r-cat"; c.textContent = d.c;
            a.appendChild(t); a.appendChild(c);
            li.appendChild(a);
            list.appendChild(li);
          });
          if (status) status.textContent = items.length + (items.length === 1 ? " result" : " results");
        }
        list.hidden = false;
        input.setAttribute("aria-expanded", "true");
      });
    }

    input.addEventListener("focus", loadIndex);
    input.addEventListener("input", function () {
      clearTimeout(timer);
      var q = input.value;
      timer = setTimeout(function () { render(q); }, 120);
    });
    input.addEventListener("keydown", function (e) {
      if (e.key === "ArrowDown") { e.preventDefault(); if (list.hidden) render(input.value); else setActive(active + 1); }
      else if (e.key === "ArrowUp") { e.preventDefault(); if (!list.hidden) setActive(active - 1); }
      else if (e.key === "Escape") { close(); }
    });
    form.addEventListener("submit", function (e) {
      e.preventDefault();
      var q = input.value;
      if (!terms(q).length) { input.focus(); return; }
      if (!list.hidden && active > -1) {
        var sel = list.querySelectorAll("a[role=option]")[active];
        if (sel) { window.location.href = sel.href; return; }
      }
      loadIndex().then(function (index) {
        var r = search(index, q);
        if (r.length) window.location.href = ROOT + r[0].u;
        else render(q);
      });
    });
    document.addEventListener("click", function (e) { if (!form.contains(e.target)) close(); });
    form.addEventListener("focusout", function () {
      setTimeout(function () { if (!form.contains(document.activeElement)) close(); }, 0);
    });
  }

  function initMailForm(form) {
    var statusEl = form.querySelector(".form-status");
    form.addEventListener("submit", function (e) {
      e.preventDefault();
      if (!form.reportValidity()) return;
      var f = form.elements;
      var name = f.name.value.trim(), email = f.email.value.trim();
      var order = f.order.value.trim(), topic = f.topic.value, msg = f.message.value.trim();
      var subject = "Help center: " + topic + (order ? " (order " + order + ")" : "");
      var lines = [msg, "", "---", "Name: " + name, "Email: " + email];
      if (order) lines.push("Order number: " + order);
      lines.push("Topic: " + topic);
      var href = "mailto:" + SUPPORT_EMAIL + "?subject=" + encodeURIComponent(subject) +
                 "&body=" + encodeURIComponent(lines.join("\r\n"));
      if (statusEl) {
        statusEl.hidden = false;
        statusEl.textContent = "Your email app should open with this message ready to send. If it doesn’t, email " + SUPPORT_EMAIL + " directly.";
      }
      window.location.href = href;
    });
  }

  // Email-only pieces stay hidden until a support address is set in config.js.
  function initEmailSlots() {
    document.querySelectorAll("[data-support-email]").forEach(function (el) {
      if (!SUPPORT_EMAIL) return;
      if (el.tagName === "A") el.href = "mailto:" + SUPPORT_EMAIL;
      var t = el.querySelector("[data-email-text]");
      if (t) t.textContent = SUPPORT_EMAIL;
      el.hidden = false;
    });
    document.querySelectorAll("[data-mailto-form]").forEach(function (f) { f.hidden = !SUPPORT_EMAIL; });
    document.querySelectorAll("[data-contact-fallback]").forEach(function (f) { f.hidden = !!SUPPORT_EMAIL; });
    document.querySelectorAll(".reach").forEach(function (r) { r.classList.toggle("reach--simple", !SUPPORT_EMAIL); });
  }

  initEmailSlots();
  document.querySelectorAll("[data-search]").forEach(initSearch);
  document.querySelectorAll("[data-mailto-form]").forEach(initMailForm);
})();
