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

  // 7. AI Cost Calculator (/tools/#cost-calc)
  var calcRoot = document.getElementById("cost-calc");
  if (calcRoot && window.__ACYG_CALC__) {
    var calcData = window.__ACYG_CALC__;
    var calcState = { level: "daily", pref: "cheap" };
    var cTitle = document.getElementById("calc-title");
    var cReason = document.getElementById("calc-reason");
    var cOfficial = document.getElementById("calc-official");
    var cActual = document.getElementById("calc-actual");
    var cSave = document.getElementById("calc-save");
    var cBuy = document.getElementById("calc-buy");
    var cDetail = document.getElementById("calc-detail");

    function renderCalc() {
      var pick = calcData[calcState.level + ":" + calcState.pref] || calcData[calcState.level + ":cheap"] || calcData["daily:cheap"];
      if (!pick) return;
      if (cTitle) cTitle.textContent = pick.title;
      if (cReason) cReason.textContent = pick.reason;
      if (cOfficial) cOfficial.textContent = pick.officialCny;
      if (cActual) cActual.textContent = pick.actualCny;
      if (cSave) cSave.textContent = pick.saveText;
      if (cBuy) cBuy.setAttribute("href", pick.buyUrl);
      if (cDetail) cDetail.setAttribute("href", pick.detailUrl);
    }

    calcRoot.querySelectorAll("[data-calc-level]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        calcState.level = btn.getAttribute("data-calc-level");
        calcRoot.querySelectorAll("[data-calc-level]").forEach(function (b) {
          b.classList.toggle("selected", b === btn);
        });
        renderCalc();
      });
    });

    calcRoot.querySelectorAll("[data-calc-pref]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        calcState.pref = btn.getAttribute("data-calc-pref");
        calcRoot.querySelectorAll("[data-calc-pref]").forEach(function (b) {
          b.classList.toggle("selected", b === btn);
        });
        renderCalc();
      });
    });

    renderCalc();
  }

  // 8. AI Error & Downgrade Interactive Diagnostic (/tools/#error-diag)
  var diagRoot = document.getElementById("error-diag");
  if (diagRoot && window.__ACYG_DIAG__) {
    var diagData = window.__ACYG_DIAG__;
    var dTitle = document.getElementById("diag-title");
    var dCause = document.getElementById("diag-cause");
    var dSteps = document.getElementById("diag-steps");
    var dGuide = document.getElementById("diag-guide");
    var dBuy = document.getElementById("diag-buy");

    function renderDiag(key) {
      var item = diagData[key] || diagData["card_declined"];
      if (!item) return;
      if (dTitle) dTitle.textContent = item.title;
      if (dCause) dCause.textContent = item.cause;
      if (dSteps) {
        dSteps.innerHTML = "";
        (item.steps || []).forEach(function (s) {
          var li = document.createElement("li");
          li.textContent = s;
          dSteps.appendChild(li);
        });
      }
      if (dGuide) dGuide.setAttribute("href", item.guideUrl);
      if (dBuy) {
        dBuy.setAttribute("href", item.buyUrl);
        dBuy.textContent = item.buyLabel;
      }
    }

    var diagBtns = diagRoot.querySelectorAll("[data-diag-key]");
    diagBtns.forEach(function (btn) {
      btn.addEventListener("click", function () {
        var key = btn.getAttribute("data-diag-key");
        diagBtns.forEach(function (b) {
          b.classList.toggle("selected", b === btn);
        });
        renderDiag(key);
      });
    });
    renderDiag("card_declined");
  }

  // 9. One-Click Share Link Copy on Guide Pages
  document.querySelectorAll("[data-copy-link]").forEach(function (btn) {
    btn.addEventListener("click", function () {
      var url = window.location.href;
      var orig = btn.getAttribute("data-copy-orig") || btn.textContent;
      btn.setAttribute("data-copy-orig", orig);
      var doneText = btn.getAttribute("data-copy-done") || "已复制链接";
      function markDone() {
        btn.textContent = doneText;
        setTimeout(function () {
          btn.textContent = orig;
        }, 2200);
      }
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(url).then(markDone, function () {
          window.prompt("复制链接：", url);
        });
      } else {
        window.prompt("复制链接：", url);
      }
    });
  });
})();
