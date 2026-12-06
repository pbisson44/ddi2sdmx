/* ddi2sdmx documentation: language switcher and animated terminal.
   Runs on every page, including after instant navigation (document$). */

(function () {
  "use strict";

  /* The English and French sites have the same page tree, so the switcher
     sends the reader to the same page in the other language. */
  function linkLanguages() {
    var links = document.querySelectorAll(".md-select__link[hreflang]");
    if (links.length < 2) return;
    var bases = {};
    links.forEach(function (a) {
      // Remember each site's root before the first rewrite of the link.
      if (!a.dataset.base) a.dataset.base = new URL(a.href, location.href).pathname;
      bases[a.getAttribute("hreflang")] = a.dataset.base;
    });
    var path = location.pathname;
    var rest = null;
    // Longest base first: "/ddi2sdmx/fr/" before "/ddi2sdmx/".
    Object.keys(bases)
      .sort(function (a, b) { return bases[b].length - bases[a].length; })
      .some(function (lang) {
        if (path.indexOf(bases[lang]) === 0) {
          rest = path.slice(bases[lang].length);
          return true;
        }
        return false;
      });
    if (rest === null) return;
    links.forEach(function (a) {
      a.href = bases[a.getAttribute("hreflang")] + rest;
    });
  }

  /* A terminal that types its input lines and then shows the output.
     Without JavaScript, or with reduced motion, every line simply shows. */
  var reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  function sleep(ms) {
    return new Promise(function (resolve) { setTimeout(resolve, ms); });
  }

  function prepare(body) {
    var lines = Array.prototype.slice.call(body.querySelectorAll("[data-ty]"));
    var texts = lines.map(function (l) { return l.textContent; });
    lines.forEach(function (l) { l.hidden = true; });
    return { lines: lines, texts: texts };
  }

  async function play(body, script) {
    var lines = script.lines;
    var texts = script.texts;
    for (var i = 0; i < lines.length; i++) {
      var line = lines[i];
      line.hidden = false;
      if (line.getAttribute("data-ty") === "input") {
        line.textContent = "";
        line.classList.add("cursor");
        await sleep(350);
        for (var c = 0; c < texts[i].length; c++) {
          line.textContent += texts[i][c];
          await sleep(28 + Math.random() * 40);
        }
        await sleep(300);
        line.classList.remove("cursor");
      } else {
        await sleep(Number(line.getAttribute("data-ty-delay") || 90));
      }
    }
    var last = document.createElement("span");
    last.setAttribute("data-ty", "input");
    last.className = "cursor";
    body.appendChild(last);
  }

  function animateTerminals() {
    if (reduced || !("IntersectionObserver" in window)) return;
    document.querySelectorAll(".terminal__body").forEach(function (body) {
      if (body.dataset.played) return;
      body.dataset.played = "1";
      var script = prepare(body);
      var seen = new IntersectionObserver(function (entries) {
        if (entries[0].isIntersecting) {
          seen.disconnect();
          play(body, script);
        }
      }, { threshold: 0.15 });
      seen.observe(body);
    });
  }

  function init() {
    linkLanguages();
    animateTerminals();
  }

  /* Instant navigation swaps the page without reloading this script, so
     the switcher's links are also fixed at the moment they are used. */
  ["pointerdown", "focusin", "keydown"].forEach(function (type) {
    document.addEventListener(type, function (event) {
      if (event.target.closest && event.target.closest(".md-select")) {
        linkLanguages();
      }
    }, true);
  });

  if (window.document$ && typeof window.document$.subscribe === "function") {
    window.document$.subscribe(init);
  } else if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
