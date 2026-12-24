(function () {
  "use strict";

  var reducedMotion = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  var finePointer = window.matchMedia && window.matchMedia("(hover: hover) and (pointer: fine)").matches;

  // 1. Liquid Glass Segmented Control + Catalog Filter
  var segControl = document.querySelector(".seg-control");
  var segBlob = document.querySelector(".seg-blob");
  var filterTabs = document.querySelectorAll("[data-filter-cat]");
  var searchInput = document.getElementById("catalog-search");
  var productCards = document.querySelectorAll("[data-product-card]");
  var emptyNotice = document.getElementById("catalog-empty");
  var activeCat = "all";

  function moveSegBlob(targetBtn, animate) {
    if (!segBlob || !targetBtn) return;
    segBlob.style.left = targetBtn.offsetLeft + "px";
    segBlob.style.width = targetBtn.offsetWidth + "px";
    if (animate && !reducedMotion) {
      segBlob.classList.remove("stretch");
      void segBlob.offsetWidth;
      segBlob.classList.add("stretch");
    }
  }

  function applyCatalogFilter() {
    if (!productCards.length) return;
    var q = (searchInput ? searchInput.value : "").trim().toLowerCase();
    var visible = 0;

    productCards.forEach(function (card) {
      var cat = card.getAttribute("data-cat") || "";
      var haystack = (card.getAttribute("data-search") || "").toLowerCase();
      var matchCat = activeCat === "all" || cat === activeCat;
      var matchQuery = !q || haystack.indexOf(q) !== -1;
      var show = matchCat && matchQuery;
      card.style.display = show ? "" : "none";
      if (show) visible += 1;
    });

    if (emptyNotice) {
      emptyNotice.style.display = visible === 0 ? "" : "none";
    }
  }

  filterTabs.forEach(function (tab) {
    tab.addEventListener("click", function () {
      activeCat = tab.getAttribute("data-filter-cat") || "all";
      filterTabs.forEach(function (t) {
        var isOn = t === tab;
        t.classList.toggle("active", isOn);
        t.setAttribute("aria-pressed", isOn ? "true" : "false");
      });
      moveSegBlob(tab, true);
      applyCatalogFilter();
    });
  });

  if (segControl && filterTabs.length) {
    var initTab = document.querySelector("[data-filter-cat].active") || filterTabs[0];
    requestAnimationFrame(function () {
      moveSegBlob(initTab, false);
    });
    window.addEventListener("resize", function () {
      var cur = document.querySelector("[data-filter-cat].active") || filterTabs[0];
      moveSegBlob(cur, false);
    });
  }

  if (searchInput) {
    searchInput.addEventListener("input", applyCatalogFilter);
  }

  // 2. Subtle 3D Tilt + Cursor Specular Glare on Product Cards (desktop fine pointer only)
  if (finePointer && !reducedMotion) {
    productCards.forEach(function (card) {
      card.addEventListener("mousemove", function (e) {
        var rect = card.getBoundingClientRect();
        var x = (e.clientX - rect.left) / rect.width;
        var y = (e.clientY - rect.top) / rect.height;
        var rx = (0.5 - y) * 6;
        var ry = (x - 0.5) * 6;
        card.style.transform =
          "perspective(900px) rotateX(" + rx.toFixed(2) + "deg) rotateY(" + ry.toFixed(2) + "deg) translateY(-4px)";
        card.style.setProperty("--gx", (x * 100).toFixed(1) + "%");
        card.style.setProperty("--gy", (y * 100).toFixed(1) + "%");
      });

      card.addEventListener("mouseleave", function () {
        card.style.transform = "";
      });
    });
  }

  // 4. 3-Second Plan Recommender with Spring Pop
  var quizRoot = document.getElementById("plan-recommender");
  if (quizRoot && window.__ACYG_RECO__) {
    var data = window.__ACYG_RECO__;
    var state = { need: "daily", account: "free" };

    var resultBox = quizRoot.querySelector(".quiz-result");
    var titleEl = document.getElementById("reco-title");
    var reasonEl = document.getElementById("reco-reason");
    var priceEl = document.getElementById("reco-price");
    var buyEl = document.getElementById("reco-buy");
    var detailEl = document.getElementById("reco-detail");

    function renderReco(animate) {
      var key = state.need + ":" + state.account;
      var pick = data[key] || data[state.need + ":any"] || data["daily:free"];
      if (!pick) return;
      if (titleEl) titleEl.textContent = pick.title;
      if (reasonEl) reasonEl.textContent = pick.reason;
      if (priceEl) priceEl.textContent = pick.priceText;
      if (buyEl) buyEl.setAttribute("href", pick.buyUrl);
      if (detailEl) detailEl.setAttribute("href", pick.detailUrl);
      if (animate && resultBox && !reducedMotion) {
        resultBox.classList.remove("pop");
        void resultBox.offsetWidth;
        resultBox.classList.add("pop");
      }
    }

    quizRoot.querySelectorAll("[data-quiz-need]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        state.need = btn.getAttribute("data-quiz-need");
        quizRoot.querySelectorAll("[data-quiz-need]").forEach(function (b) {
          b.classList.toggle("selected", b === btn);
        });
        renderReco(true);
      });
    });

    quizRoot.querySelectorAll("[data-quiz-account]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        state.account = btn.getAttribute("data-quiz-account");
        quizRoot.querySelectorAll("[data-quiz-account]").forEach(function (b) {
          b.classList.toggle("selected", b === btn);
        });
        renderReco(true);
      });
    });

    renderReco(false);
  }

  // 5. Floating Liquid Glass Quick Dock (Order Tracking / Support / Channel)
  var floatDock = document.getElementById("float-dock");
  var floatTrigger = document.getElementById("float-trigger");
  if (floatDock && floatTrigger) {
    floatTrigger.addEventListener("click", function (e) {
      e.stopPropagation();
      var isOpen = floatDock.classList.toggle("open");
      floatTrigger.setAttribute("aria-expanded", isOpen ? "true" : "false");
    });
    document.addEventListener("click", function (e) {
      if (!floatDock.contains(e.target)) {
        floatDock.classList.remove("open");
        floatTrigger.setAttribute("aria-expanded", "false");
      }
    });
    document.addEventListener("keydown", function (e) {
      if (e.key === "Escape") {
        floatDock.classList.remove("open");
        floatTrigger.setAttribute("aria-expanded", "false");
      }
    });
  }

  // 6. Guides Hub Filter (/guides/)
  var guideTabs = document.querySelectorAll("[data-guide-filter]");
  var guideCards = document.querySelectorAll("[data-guide-card]");
  if (guideTabs.length && guideCards.length) {
    guideTabs.forEach(function (tab) {
      tab.addEventListener("click", function () {
        var group = tab.getAttribute("data-guide-filter") || "all";
        guideTabs.forEach(function (t) {
          var on = t === tab;
          t.classList.toggle("active", on);
          t.setAttribute("aria-pressed", on ? "true" : "false");
        });
        guideCards.forEach(function (c) {
          var g = c.getAttribute("data-guide-group") || "";
          c.style.display = group === "all" || g === group ? "" : "none";
        });
      });
    });
  }
})();
