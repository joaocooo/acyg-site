(function () {
  "use strict";

  var reducedMotion = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  // 0. Mobile Navigation Drawer Toggle
  var mobileMenuBtn = document.getElementById("mobile-menu-btn");
  var mobileDrawer = document.getElementById("mobile-nav-drawer");
  if (mobileMenuBtn && mobileDrawer) {
    function setDrawer(open) {
      mobileDrawer.hidden = !open;
      mobileMenuBtn.setAttribute("aria-expanded", open ? "true" : "false");
    }
    mobileMenuBtn.addEventListener("click", function (e) {
      e.stopPropagation();
      setDrawer(mobileDrawer.hidden);
    });
    mobileDrawer.addEventListener("click", function (e) {
      if (e.target && e.target.closest && e.target.closest("a[href]")) {
        setDrawer(false);
      }
    });
    document.addEventListener("click", function (e) {
      if (!mobileDrawer.hidden && !mobileDrawer.contains(e.target) && !mobileMenuBtn.contains(e.target)) {
        setDrawer(false);
      }
    });
    document.addEventListener("keydown", function (e) {
      if (e.key === "Escape" && !mobileDrawer.hidden) {
        setDrawer(false);
        mobileMenuBtn.focus();
      }
    });
  }

  // 1. Liquid Glass Segmented Control Helper + Catalog Filter
  function moveSegBlob(segBlob, targetBtn, animate) {
    if (!segBlob || !targetBtn) return;
    segBlob.style.left = targetBtn.offsetLeft + "px";
    segBlob.style.width = targetBtn.offsetWidth + "px";
    if (animate && !reducedMotion) {
      segBlob.classList.remove("stretch");
      void segBlob.offsetWidth;
      segBlob.classList.add("stretch");
    }
  }

  function bindSegControl(controlEl, tabSelector, onSelect) {
    if (!controlEl) return;
    var segBlob = controlEl.querySelector(".seg-blob");
    var tabs = controlEl.querySelectorAll(tabSelector);
    if (!tabs.length) return;

    function activateTab(tab, animate) {
      tabs.forEach(function (t) {
        var isOn = t === tab;
        t.classList.toggle("active", isOn);
        t.setAttribute("aria-selected", isOn ? "true" : "false");
        t.setAttribute("tabindex", isOn ? "0" : "-1");
      });
      moveSegBlob(segBlob, tab, animate);
      if (onSelect) onSelect(tab);
    }

    tabs.forEach(function (tab, idx) {
      var isInit = tab.classList.contains("active");
      tab.setAttribute("tabindex", isInit ? "0" : "-1");
      tab.addEventListener("click", function () {
        activateTab(tab, true);
      });
      tab.addEventListener("keydown", function (e) {
        var nextIdx = -1;
        if (e.key === "ArrowRight") nextIdx = (idx + 1) % tabs.length;
        else if (e.key === "ArrowLeft") nextIdx = (idx - 1 + tabs.length) % tabs.length;
        else if (e.key === "Home") nextIdx = 0;
        else if (e.key === "End") nextIdx = tabs.length - 1;
        if (nextIdx !== -1) {
          e.preventDefault();
          tabs[nextIdx].focus();
          activateTab(tabs[nextIdx], true);
        }
      });
    });

    var initTab = controlEl.querySelector(tabSelector + ".active") || tabs[0];
    requestAnimationFrame(function () {
      moveSegBlob(segBlob, initTab, false);
    });
    window.addEventListener("resize", function () {
      var cur = controlEl.querySelector(tabSelector + ".active") || tabs[0];
      moveSegBlob(segBlob, cur, false);
    });
  }

  var firstCatTab = document.querySelector("[data-filter-cat]");
  var catalogSeg = firstCatTab ? firstCatTab.closest(".seg-control") : null;
  var searchInput = document.getElementById("catalog-search");
  var instockBtn = document.getElementById("catalog-instock-only");
  var countEl = document.getElementById("catalog-count");
  var helperCard = document.getElementById("catalog-helper");
  var resetBtn = document.getElementById("catalog-reset-btn");
  var catalogGrid = document.getElementById("catalog-grid");
  var catalogTablePanel = document.getElementById("catalog-table-panel");
  var viewSwitchBtns = document.querySelectorAll("[data-catalog-view]");
  var productCards = document.querySelectorAll("[data-product-card]");
  var emptyNotice = document.getElementById("catalog-empty");
  var activeCat = "all";
  var inStockOnly = false;

  function applyCatalogFilter() {
    if (!productCards.length) return;
    var q = (searchInput ? searchInput.value : "").trim().toLowerCase();
    var visible = 0;

    productCards.forEach(function (card) {
      var cat = card.getAttribute("data-cat") || "";
      var stock = card.getAttribute("data-stock") || "in_stock";
      var haystack = (card.getAttribute("data-search") || "").toLowerCase();
      var matchCat = activeCat === "all" || cat === activeCat;
      var matchStock = !inStockOnly || stock !== "out_of_stock";
      var matchQuery = !q || haystack.indexOf(q) !== -1;
      var show = matchCat && matchStock && matchQuery;
      card.style.display = show ? "" : "none";
      if (show) visible += 1;
    });

    if (helperCard) {
      helperCard.style.display = activeCat === "all" && !inStockOnly && !q ? "" : "none";
    }
    if (countEl) {
      var tmpl = countEl.getAttribute("data-tmpl") || "共显示 {n} 款规格";
      countEl.textContent = tmpl.replace("{n}", String(visible));
    }
    if (emptyNotice) {
      emptyNotice.style.display = visible === 0 ? "" : "none";
    }
  }

  if (catalogSeg) {
    bindSegControl(catalogSeg, "[data-filter-cat]", function (tab) {
      activeCat = tab.getAttribute("data-filter-cat") || "all";
      applyCatalogFilter();
    });
  }

  if (instockBtn) {
    instockBtn.addEventListener("click", function () {
      inStockOnly = !inStockOnly;
      instockBtn.setAttribute("aria-pressed", inStockOnly ? "true" : "false");
      applyCatalogFilter();
    });
  }

  if (viewSwitchBtns.length && catalogGrid && catalogTablePanel) {
    viewSwitchBtns.forEach(function (btn) {
      btn.addEventListener("click", function () {
        var mode = btn.getAttribute("data-catalog-view") || "cards";
        var isTable = mode === "table";
        viewSwitchBtns.forEach(function (b) {
          var active = b === btn;
          b.classList.toggle("active", active);
          b.setAttribute("aria-pressed", active ? "true" : "false");
        });
        catalogGrid.hidden = isTable;
        catalogTablePanel.hidden = !isTable;
      });
    });
  }

  if (resetBtn) {
    resetBtn.addEventListener("click", function () {
      if (searchInput) searchInput.value = "";
      inStockOnly = false;
      if (instockBtn) instockBtn.setAttribute("aria-pressed", "false");
      if (catalogSeg) {
        var allTab = catalogSeg.querySelector('[data-filter-cat="all"]');
        if (allTab) allTab.click();
      }
      activeCat = "all";
      applyCatalogFilter();
    });
  }

  if (searchInput) {
    searchInput.addEventListener("input", applyCatalogFilter);
    searchInput.addEventListener("keydown", function (e) {
      if (e.key === "Escape" && searchInput.value) {
        searchInput.value = "";
        applyCatalogFilter();
      }
    });
  }

  // Apply URL params (?cat=...&q=...) on home catalog
  if (productCards.length && window.URLSearchParams) {
    var homeParams = new URLSearchParams(window.location.search);
    var pCat = (homeParams.get("cat") || "").trim().toLowerCase();
    var pQ = (homeParams.get("q") || "").trim();
    if (pCat && catalogSeg) {
      var targetTab = catalogSeg.querySelector('[data-filter-cat="' + pCat.replace(/"/g, "") + '"]');
      if (targetTab) targetTab.click();
    }
    if (pQ && searchInput) {
      searchInput.value = pQ;
      applyCatalogFilter();
    }
    if ((pCat || pQ) && !window.location.hash) {
      var catSec = document.getElementById("catalog");
      if (catSec) {
        requestAnimationFrame(function () {
          catSec.scrollIntoView({ behavior: reducedMotion ? "auto" : "smooth" });
        });
      }
    }
  }

  // 1b. AI Agent Directory Filter + Search (/agents/)
  var firstAgentTab = document.querySelector("[data-agent-filter]");
  var agentSeg = firstAgentTab ? firstAgentTab.closest(".seg-control") : null;
  var agentSearchInput = document.getElementById("agent-search");
  var agentCards = document.querySelectorAll("[data-agent-card]");
  var agentEmpty = document.getElementById("agent-empty");
  var activeAgentCat = "all";

  function applyAgentFilter() {
    if (!agentCards.length) return;
    var q = (agentSearchInput ? agentSearchInput.value : "").trim().toLowerCase();
    var visible = 0;

    agentCards.forEach(function (card) {
      var cat = card.getAttribute("data-agent-cat") || "";
      var haystack = (card.getAttribute("data-agent-search") || "").toLowerCase();
      var matchCat = activeAgentCat === "all" || cat === activeAgentCat;
      var matchQuery = !q || haystack.indexOf(q) !== -1;
      var show = matchCat && matchQuery;
      card.style.display = show ? "" : "none";
      if (show) visible += 1;
    });

    if (agentEmpty) {
      agentEmpty.style.display = visible === 0 ? "" : "none";
    }
  }

  if (agentSeg) {
    bindSegControl(agentSeg, "[data-agent-filter]", function (tab) {
      activeAgentCat = tab.getAttribute("data-agent-filter") || "all";
      applyAgentFilter();
    });
  }

  if (agentSearchInput) {
    agentSearchInput.addEventListener("input", applyAgentFilter);
    agentSearchInput.addEventListener("keydown", function (e) {
      if (e.key === "Escape" && agentSearchInput.value) {
        agentSearchInput.value = "";
        applyAgentFilter();
      }
    });
  }

  // Apply URL params (?cat=...&q=...) on /agents/
  if (agentCards.length && window.URLSearchParams) {
    var agParams = new URLSearchParams(window.location.search);
    var aCat = (agParams.get("cat") || "").trim().toLowerCase();
    var aQ = (agParams.get("q") || "").trim();
    if (aCat && agentSeg) {
      var aTab = agentSeg.querySelector('[data-agent-filter="' + aCat.replace(/"/g, "") + '"]');
      if (aTab) aTab.click();
    }
    if (aQ && agentSearchInput) {
      agentSearchInput.value = aQ;
      applyAgentFilter();
    }
  }

  // 2. 3-Second Plan Recommender with Smart Q2 State & Spring Pop
  var quizRoot = document.getElementById("plan-recommender");
  if (quizRoot && window.__ACYG_RECO__) {
    var data = window.__ACYG_RECO__;
    var state = { need: "daily", account: "free" };
    var fixedNeeds = { gemini: true, api: true, codex: true };

    var resultBox = quizRoot.querySelector(".quiz-result");
    var q2Group = document.getElementById("reco-q2-group");
    var q2Hint = document.getElementById("reco-q2-hint");
    var q2Btns = quizRoot.querySelectorAll("[data-quiz-account]");
    var titleEl = document.getElementById("reco-title");
    var reasonEl = document.getElementById("reco-reason");
    var priceEl = document.getElementById("reco-price");
    var buyEl = document.getElementById("reco-buy");
    var detailEl = document.getElementById("reco-detail");

    function syncQ2Availability() {
      var isFixed = !!fixedNeeds[state.need];
      if (q2Group) q2Group.classList.toggle("is-disabled", isFixed);
      if (q2Hint) q2Hint.hidden = !isFixed;
      q2Btns.forEach(function (b) {
        b.disabled = isFixed;
      });
    }

    function renderReco(animate) {
      syncQ2Availability();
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
          var on = b === btn;
          b.classList.toggle("selected", on);
          b.setAttribute("aria-pressed", on ? "true" : "false");
        });
        renderReco(true);
      });
    });

    q2Btns.forEach(function (btn) {
      btn.addEventListener("click", function () {
        if (btn.disabled) return;
        state.account = btn.getAttribute("data-quiz-account");
        q2Btns.forEach(function (b) {
          var on = b === btn;
          b.classList.toggle("selected", on);
          b.setAttribute("aria-pressed", on ? "true" : "false");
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
    function activateGuideTab(tab) {
      var group = tab.getAttribute("data-guide-filter") || "all";
      guideTabs.forEach(function (t) {
        var on = t === tab;
        t.classList.toggle("selected", on);
        t.classList.toggle("active", on);
        t.setAttribute("aria-selected", on ? "true" : "false");
        t.setAttribute("tabindex", on ? "0" : "-1");
      });
      guideCards.forEach(function (c) {
        var g = c.getAttribute("data-guide-group") || "";
        c.style.display = group === "all" || g === group ? "" : "none";
      });
    }
    guideTabs.forEach(function (tab, idx) {
      tab.setAttribute("tabindex", tab.classList.contains("selected") ? "0" : "-1");
      tab.addEventListener("click", function () {
        activateGuideTab(tab);
      });
      tab.addEventListener("keydown", function (e) {
        var nextIdx = -1;
        if (e.key === "ArrowRight") nextIdx = (idx + 1) % guideTabs.length;
        else if (e.key === "ArrowLeft") nextIdx = (idx - 1 + guideTabs.length) % guideTabs.length;
        else if (e.key === "Home") nextIdx = 0;
        else if (e.key === "End") nextIdx = guideTabs.length - 1;
        if (nextIdx !== -1) {
          e.preventDefault();
          guideTabs[nextIdx].focus();
          activateGuideTab(guideTabs[nextIdx]);
        }
      });
    });

    if (window.URLSearchParams) {
      var gCat = (new URLSearchParams(window.location.search).get("cat") || "").trim().toLowerCase();
      if (gCat) {
        var gTab = document.querySelector('[data-guide-filter="' + gCat.replace(/"/g, "") + '"]');
        if (gTab) activateGuideTab(gTab);
      }
    }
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
          var on = b === btn;
          b.classList.toggle("selected", on);
          b.setAttribute("aria-pressed", on ? "true" : "false");
        });
        renderCalc();
      });
    });

    calcRoot.querySelectorAll("[data-calc-pref]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        calcState.pref = btn.getAttribute("data-calc-pref");
        calcRoot.querySelectorAll("[data-calc-pref]").forEach(function (b) {
          var on = b === btn;
          b.classList.toggle("selected", on);
          b.setAttribute("aria-pressed", on ? "true" : "false");
        });
        renderCalc();
      });
    });

    if (window.URLSearchParams) {
      var cParams = new URLSearchParams(window.location.search);
      var initLvl = (cParams.get("level") || "").trim().toLowerCase();
      var initPref = (cParams.get("pref") || "").trim().toLowerCase();
      if (initLvl) {
        var lvlBtn = calcRoot.querySelector('[data-calc-level="' + initLvl.replace(/"/g, "") + '"]');
        if (lvlBtn) lvlBtn.click();
      }
      if (initPref) {
        var prefBtn = calcRoot.querySelector('[data-calc-pref="' + initPref.replace(/"/g, "") + '"]');
        if (prefBtn) prefBtn.click();
      }
    }

    var calcCopyBtn = document.getElementById("calc-copy-share");
    if (calcCopyBtn) {
      calcCopyBtn.addEventListener("click", function () {
        var shareUrl = window.location.origin + window.location.pathname + "?level=" + encodeURIComponent(calcState.level) + "&pref=" + encodeURIComponent(calcState.pref) + "#cost-calc";
        var orig = calcCopyBtn.getAttribute("data-orig") || calcCopyBtn.textContent;
        calcCopyBtn.setAttribute("data-orig", orig);
        var done = calcCopyBtn.getAttribute("data-done") || "已复制组合链接";
        function finishCopy() {
          trackEvent("copy_calc_share");
          calcCopyBtn.textContent = done;
          setTimeout(function () { calcCopyBtn.textContent = orig; }, 2200);
        }
        if (navigator.clipboard && navigator.clipboard.writeText) {
          navigator.clipboard.writeText(shareUrl).then(finishCopy, function () { window.prompt("复制分享链接：", shareUrl); });
        } else {
          window.prompt("复制分享链接：", shareUrl);
        }
      });
    }

    var calcPngBtn = document.getElementById("calc-export-png");
    if (calcPngBtn) {
      calcPngBtn.addEventListener("click", function () {
        var pick = calcData[calcState.level + ":" + calcState.pref] || calcData[calcState.level + ":cheap"] || calcData["daily:cheap"];
        if (!pick) return;
        var cv = document.createElement("canvas");
        cv.width = 960;
        cv.height = 540;
        var ctx = cv.getContext("2d");
        if (!ctx) return;

        var bg = ctx.createLinearGradient(0, 0, 960, 540);
        bg.addColorStop(0, "#eef2f9");
        bg.addColorStop(1, "#dfe8f6");
        ctx.fillStyle = bg;
        ctx.fillRect(0, 0, 960, 540);

        function roundRect(x, y, w, h, r) {
          ctx.beginPath();
          ctx.moveTo(x + r, y);
          ctx.arcTo(x + w, y, x + w, y + h, r);
          ctx.arcTo(x + w, y + h, x, y + h, r);
          ctx.arcTo(x, y + h, x, y, r);
          ctx.arcTo(x, y, x + w, y, r);
          ctx.closePath();
        }

        ctx.fillStyle = "#ffffff";
        roundRect(40, 36, 880, 468, 28);
        ctx.fill();
        ctx.strokeStyle = "rgba(15,23,42,0.08)";
        ctx.lineWidth = 2;
        ctx.stroke();

        ctx.fillStyle = "rgba(14,117,66,0.12)";
        roundRect(76, 68, 178, 34, 17);
        ctx.fill();
        ctx.fillStyle = "#0e7542";
        ctx.font = "600 16px -apple-system, BlinkMacSystemFont, PingFang SC, sans-serif";
        ctx.fillText("AI 订阅成本对比卡", 96, 91);

        ctx.fillStyle = "#141824";
        ctx.font = "700 32px -apple-system, BlinkMacSystemFont, PingFang SC, sans-serif";
        ctx.fillText(pick.title.slice(0, 30), 76, 152);

        var cards = [
          { lbl: "官方美金折算", val: pick.officialCny, bg: "#f4f6fb", fg: "#1d1d1f" },
          { lbl: "同步渠道参考", val: pick.actualCny, bg: "#f4f6fb", fg: "#005bb5" },
          { lbl: "差价优势", val: pick.saveText, bg: "rgba(14,117,66,0.1)", fg: "#0e7542" }
        ];
        cards.forEach(function (c, i) {
          var cx = 76 + i * 276;
          ctx.fillStyle = c.bg;
          roundRect(cx, 184, 256, 104, 18);
          ctx.fill();
          ctx.fillStyle = "#565863";
          ctx.font = "500 16px -apple-system, BlinkMacSystemFont, PingFang SC, sans-serif";
          ctx.fillText(c.lbl, cx + 22, 218);
          ctx.fillStyle = c.fg;
          ctx.font = "700 28px -apple-system, BlinkMacSystemFont, PingFang SC, sans-serif";
          ctx.fillText(c.val, cx + 22, 264);
        });

        ctx.fillStyle = "#334155";
        ctx.font = "400 20px -apple-system, BlinkMacSystemFont, PingFang SC, sans-serif";
        var chars = String(pick.reason || "").split("");
        var line = "";
        var ly = 340;
        for (var ci = 0; ci < chars.length; ci++) {
          var testLine = line + chars[ci];
          if (ctx.measureText(testLine).width > 800 && line) {
            ctx.fillText(line, 76, ly);
            line = chars[ci];
            ly += 32;
            if (ly > 420) break;
          } else {
            line = testLine;
          }
        }
        if (line && ly <= 425) ctx.fillText(line, 76, ly);

        ctx.strokeStyle = "rgba(15,23,42,0.08)";
        ctx.beginPath();
        ctx.moveTo(76, 444);
        ctx.lineTo(884, 444);
        ctx.stroke();

        ctx.fillStyle = "#64748b";
        ctx.font = "500 15px -apple-system, BlinkMacSystemFont, PingFang SC, sans-serif";
        ctx.fillText("免登录 AI 订阅算账 & 报错急救库", 76, 478);
        ctx.fillStyle = "#005bb5";
        ctx.font = "600 16px -apple-system, BlinkMacSystemFont, PingFang SC, sans-serif";
        ctx.fillText("acyg.cc/tools", 780, 478);

        var a = document.createElement("a");
        a.download = "acyg-ai-price-compare.png";
        a.href = cv.toDataURL("image/png");
        a.click();
        trackEvent("export_calc_png");
        var orig = calcPngBtn.getAttribute("data-orig") || calcPngBtn.textContent;
        calcPngBtn.setAttribute("data-orig", orig);
        calcPngBtn.textContent = calcPngBtn.getAttribute("data-done") || "已保存对比图 PNG";
        setTimeout(function () { calcPngBtn.textContent = orig; }, 2200);
      });
    }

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
          var on = b === btn;
          b.classList.toggle("selected", on);
          b.setAttribute("aria-pressed", on ? "true" : "false");
        });
        renderDiag(key);
      });
    });
    renderDiag("card_declined");
  }

  // 9. One-Click Share Link Copy on Guide Pages + Clarity Funnel Events
  function trackEvent(name) {
    if (typeof window.clarity === "function") {
      try {
        window.clarity("event", name);
      } catch (err) {}
    }
  }

  document.querySelectorAll("[data-copy-link]").forEach(function (btn) {
    btn.addEventListener("click", function () {
      var url = window.location.href;
      var orig = btn.getAttribute("data-copy-orig") || btn.textContent;
      btn.setAttribute("data-copy-orig", orig);
      var doneText = btn.getAttribute("data-copy-done") || "已复制链接";
      function markDone() {
        trackEvent("copy_guide_link");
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

  // 9b. One-Click Copy for arbitrary partner/submission snippets (/links/)
  document.querySelectorAll("[data-copy-text]").forEach(function (btn) {
    btn.addEventListener("click", function () {
      var text = btn.getAttribute("data-copy-text") || "";
      if (!text) return;
      var orig = btn.getAttribute("data-copy-orig") || btn.textContent;
      btn.setAttribute("data-copy-orig", orig);
      var doneText = btn.getAttribute("data-copy-done") || "已复制";
      function markDone() {
        trackEvent("copy_partner_snippet");
        btn.textContent = doneText;
        setTimeout(function () {
          btn.textContent = orig;
        }, 2000);
      }
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(text).then(markDone, function () {
          window.prompt("复制内容：", text);
        });
      } else {
        window.prompt("复制内容：", text);
      }
    });
  });

  // 10. Inbound Referral Channel Capture & Outbound vipai.pro Attribution
  var refSrc = "";
  try {
    if (window.URLSearchParams) {
      var refParams = new URLSearchParams(window.location.search);
      var rawRef = (refParams.get("utm_source") || refParams.get("ref") || "").trim().toLowerCase();
      if (/^[a-z0-9_-]{1,32}$/.test(rawRef) && rawRef !== "acyg") {
        refSrc = rawRef;
        window.sessionStorage.setItem("acyg_ref_src", refSrc);
      } else {
        var savedRef = (window.sessionStorage.getItem("acyg_ref_src") || "").trim().toLowerCase();
        if (/^[a-z0-9_-]{1,32}$/.test(savedRef) && savedRef !== "acyg") {
          refSrc = savedRef;
        }
      }
    }
  } catch (err) {}

  function decorateVipaiUrl(rawHref, src) {
    if (!src || !rawHref || rawHref.indexOf("https://www.vipai.pro/") !== 0) return rawHref;
    try {
      var parsed = new URL(rawHref);
      if (!parsed.searchParams.has("utm_content")) {
        parsed.searchParams.set("utm_content", "in_" + src);
        return parsed.toString();
      }
    } catch (err) {}
    return rawHref;
  }

  if (refSrc) {
    if (typeof window.clarity === "function") {
      try {
        window.clarity("set", "inbound_channel", refSrc);
      } catch (err) {}
    }
    document.querySelectorAll('a[href*="vipai.pro/"]').forEach(function (a) {
      var nextHref = decorateVipaiUrl(a.getAttribute("href") || "", refSrc);
      if (nextHref) a.setAttribute("href", nextHref);
    });
  }

  // 11. Error Directory Filter & Search (/errors/)
  var firstErrTab = document.querySelector("[data-error-filter]");
  var errSeg = firstErrTab ? firstErrTab.closest(".seg-control") : null;
  var errSearchInput = document.getElementById("error-search");
  var errCards = document.querySelectorAll("[data-error-card]");
  var errCountEl = document.getElementById("error-count");
  var errEmpty = document.getElementById("error-empty");
  var activeErrPlatform = "all";

  function applyErrorFilter() {
    if (!errCards.length) return;
    var q = (errSearchInput ? errSearchInput.value : "").trim().toLowerCase();
    var visible = 0;
    errCards.forEach(function (card) {
      var plat = card.getAttribute("data-error-platform") || "";
      var haystack = (card.getAttribute("data-error-search") || "").toLowerCase();
      var matchPlat = activeErrPlatform === "all" || plat === activeErrPlatform;
      var matchQ = !q || haystack.indexOf(q) !== -1;
      var show = matchPlat && matchQ;
      card.style.display = show ? "" : "none";
      if (show) visible += 1;
    });
    if (errCountEl) {
      var tmpl = errCountEl.getAttribute("data-tmpl") || "当前显示 {n} 条报错排障页";
      errCountEl.textContent = tmpl.replace("{n}", String(visible));
    }
    if (errEmpty) {
      errEmpty.style.display = visible === 0 ? "" : "none";
    }
  }

  if (errSeg) {
    bindSegControl(errSeg, "[data-error-filter]", function (tab) {
      activeErrPlatform = tab.getAttribute("data-error-filter") || "all";
      applyErrorFilter();
    });
  }
  if (errSearchInput) {
    errSearchInput.addEventListener("input", applyErrorFilter);
    errSearchInput.addEventListener("keydown", function (e) {
      if (e.key === "Escape" && errSearchInput.value) {
        errSearchInput.value = "";
        applyErrorFilter();
      }
    });
  }
  if (errCards.length && window.URLSearchParams) {
    var eParams = new URLSearchParams(window.location.search);
    var ePlat = (eParams.get("platform") || "").trim().toLowerCase();
    var eQ = (eParams.get("q") || "").trim();
    if (ePlat && errSeg) {
      var eTab = errSeg.querySelector('[data-error-filter="' + ePlat.replace(/"/g, "") + '"]');
      if (eTab) eTab.click();
    }
    if (eQ && errSearchInput) {
      errSearchInput.value = eQ;
      applyErrorFilter();
    }
  }

  // 12. Official AI Service Live Status Checker (/status/)
  var statusBoard = document.getElementById("status-board");
  if (statusBoard) {
    var stI18n = window.__ACYG_STATUS_I18N__ || {};
    var stRefreshBtn = document.getElementById("status-refresh-btn");
    var stLastEl = document.getElementById("status-last-check");

    function fetchJsonTimeout(url, ms) {
      var ctrl = typeof AbortController === "function" ? new AbortController() : null;
      var timer = ctrl ? setTimeout(function () { ctrl.abort(); }, ms) : null;
      return fetch(url, ctrl ? { signal: ctrl.signal, cache: "no-store" } : { cache: "no-store" })
        .then(function (r) {
          if (timer) clearTimeout(timer);
          if (!r.ok) throw new Error("HTTP " + r.status);
          return r.json();
        })
        .catch(function (err) {
          if (timer) clearTimeout(timer);
          throw err;
        });
    }

    function setStatusCard(provider, stateCls, badgeText, detailText, updatedText) {
      var card = statusBoard.querySelector('[data-status-provider="' + provider + '"]');
      if (!card) return;
      var badge = card.querySelector("[data-status-badge]");
      var detail = card.querySelector("[data-status-detail]");
      var upd = card.querySelector("[data-status-updated]");
      if (badge) {
        badge.className = "status-pill " + stateCls;
        badge.textContent = badgeText;
      }
      if (detail && detailText) detail.textContent = detailText;
      if (upd && updatedText) upd.textContent = updatedText;
    }

    function fmtIsoShort(isoStr) {
      if (!isoStr) return "";
      try {
        var d = new Date(isoStr);
        if (isNaN(d.getTime())) return String(isoStr).slice(0, 16);
        return d.toLocaleString();
      } catch (e) {
        return "";
      }
    }

    function runStatusProbes() {
      ["openai", "claude", "gemini"].forEach(function (p) {
        setStatusCard(p, "is-loading", stI18n.checking || "探测中…", "", "");
      });

      var pOpenAI = fetchJsonTimeout("https://status.openai.com/api/v2/status.json", 6500)
        .then(function (data) {
          var ind = (data && data.status && data.status.indicator) || "none";
          var desc = (data && data.status && data.status.description) || "Operational";
          var upd = fmtIsoShort(data && data.page && data.page.updated_at);
          if (ind === "none") {
            setStatusCard("openai", "is-ok", stI18n.operational || "运行正常", stI18n.openaiOk || desc, (stI18n.updatedAt || "官方更新：{time}").replace("{time}", upd || "刚刚"));
          } else if (ind === "minor") {
            setStatusCard("openai", "is-warn", stI18n.minor || "局部波动", desc, (stI18n.updatedAt || "官方更新：{time}").replace("{time}", upd || "刚刚"));
          } else {
            setStatusCard("openai", "is-err", stI18n.major || "服务异常", desc, (stI18n.updatedAt || "官方更新：{time}").replace("{time}", upd || "刚刚"));
          }
        })
        .catch(function () {
          setStatusCard("openai", "is-fallback", stI18n.fallback || "请直达核验", stI18n.fallbackMsg || "", "status.openai.com");
        });

      var pClaude = fetchJsonTimeout("https://status.claude.com/api/v2/status.json", 6500)
        .then(function (data) {
          var ind = (data && data.status && data.status.indicator) || "none";
          var desc = (data && data.status && data.status.description) || "Operational";
          var upd = fmtIsoShort(data && data.page && data.page.updated_at);
          if (ind === "none") {
            setStatusCard("claude", "is-ok", stI18n.operational || "运行正常", stI18n.claudeOk || desc, (stI18n.updatedAt || "官方更新：{time}").replace("{time}", upd || "刚刚"));
          } else if (ind === "minor") {
            setStatusCard("claude", "is-warn", stI18n.minor || "局部波动", desc, (stI18n.updatedAt || "官方更新：{time}").replace("{time}", upd || "刚刚"));
          } else {
            setStatusCard("claude", "is-err", stI18n.major || "服务异常", desc, (stI18n.updatedAt || "官方更新：{time}").replace("{time}", upd || "刚刚"));
          }
        })
        .catch(function () {
          setStatusCard("claude", "is-fallback", stI18n.fallback || "请直达核验", stI18n.fallbackMsg || "", "status.claude.com");
        });

      var pGemini = fetchJsonTimeout("https://www.google.com/appsstatus/dashboard/incidents.json", 6500)
        .then(function (list) {
          var arr = Array.isArray(list) ? list : [];
          var active = arr.filter(function (item) {
            if (item && item.end) return false;
            var blob = ((item.service_name || "") + " " + (item.external_desc || "")).toLowerCase();
            return blob.indexOf("gemini") !== -1;
          });
          if (!active.length) {
            setStatusCard("gemini", "is-ok", stI18n.operational || "运行正常", stI18n.geminiOk || "", "appsstatus / Gemini");
          } else {
            var msg = (stI18n.geminiActive || "{desc}").replace("{desc}", active[0].external_desc || active[0].service_name || "Active Incident");
            setStatusCard("gemini", "is-warn", stI18n.minor || "局部波动", msg, "appsstatus / Gemini");
          }
        })
        .catch(function () {
          setStatusCard("gemini", "is-fallback", stI18n.fallback || "请直达核验", stI18n.fallbackMsg || "", "google.com/appsstatus");
        });

      Promise.all([pOpenAI, pClaude, pGemini]).then(function () {
        if (stLastEl) {
          var nowStr = new Date().toLocaleTimeString();
          stLastEl.textContent = (stI18n.lastCheck || "最近探测时间：{time}").replace("{time}", nowStr);
        }
      });
    }

    if (stRefreshBtn) {
      stRefreshBtn.addEventListener("click", function () {
        trackEvent("refresh_ai_status");
        runStatusProbes();
      });
    }
    runStatusProbes();
  }

  // 13. Local Screenshot Redactor (/tools/#screenshot-redact)
  var redactCanvas = document.getElementById("redact-canvas");
  var redactInput = document.getElementById("redact-file-input");
  var redactStage = document.getElementById("redact-stage");
  if (redactCanvas && redactInput && redactStage) {
    var rCtx = redactCanvas.getContext("2d");
    var rPlaceholder = document.getElementById("redact-placeholder");
    var rUndoBtn = document.getElementById("redact-undo");
    var rClearBtn = document.getElementById("redact-clear");
    var rDlBtn = document.getElementById("redact-download");
    var rModeBtns = document.querySelectorAll("[data-redact-mode]");
    var rImg = null;
    var rBoxes = [];
    var rMode = "pixel";
    var rDrawing = false;
    var rStart = null;
    var rCur = null;

    rModeBtns.forEach(function (b) {
      b.addEventListener("click", function () {
        rMode = b.getAttribute("data-redact-mode") || "pixel";
        rModeBtns.forEach(function (x) {
          var on = x === b;
          x.classList.toggle("active", on);
          x.setAttribute("aria-pressed", on ? "true" : "false");
        });
      });
    });

    function syncRedactButtons() {
      if (rUndoBtn) rUndoBtn.disabled = !rBoxes.length;
      if (rClearBtn) rClearBtn.disabled = !rBoxes.length;
      if (rDlBtn) rDlBtn.disabled = !rImg;
    }

    function applyPixelBox(ctx, box) {
      var x = Math.max(0, Math.floor(Math.min(box.x1, box.x2)));
      var y = Math.max(0, Math.floor(Math.min(box.y1, box.y2)));
      var w = Math.max(4, Math.floor(Math.abs(box.x2 - box.x1)));
      var h = Math.max(4, Math.floor(Math.abs(box.y2 - box.y1)));
      if (x + w > redactCanvas.width) w = redactCanvas.width - x;
      if (y + h > redactCanvas.height) h = redactCanvas.height - y;
      if (w <= 2 || h <= 2) return;
      if (box.mode === "solid") {
        ctx.fillStyle = "#0f172a";
        ctx.fillRect(x, y, w, h);
        return;
      }
      var block = Math.max(10, Math.round(Math.min(redactCanvas.width, redactCanvas.height) / 55));
      var imgData = ctx.getImageData(x, y, w, h);
      var d = imgData.data;
      for (var by = 0; by < h; by += block) {
        for (var bx = 0; bx < w; bx += block) {
          var r = 0, g = 0, b = 0, cnt = 0;
          for (var py = by; py < Math.min(by + block, h); py++) {
            for (var px = bx; px < Math.min(bx + block, w); px++) {
              var idx = (py * w + px) * 4;
              r += d[idx]; g += d[idx + 1]; b += d[idx + 2]; cnt++;
            }
          }
          r = Math.round(r / cnt); g = Math.round(g / cnt); b = Math.round(b / cnt);
          for (var py2 = by; py2 < Math.min(by + block, h); py2++) {
            for (var px2 = bx; px2 < Math.min(bx + block, w); px2++) {
              var idx2 = (py2 * w + px2) * 4;
              d[idx2] = r; d[idx2 + 1] = g; d[idx2 + 2] = b;
            }
          }
        }
      }
      ctx.putImageData(imgData, x, y);
    }

    function redrawRedact(includeWatermark) {
      if (!rImg || !rCtx) return;
      rCtx.clearRect(0, 0, redactCanvas.width, redactCanvas.height);
      rCtx.drawImage(rImg, 0, 0, redactCanvas.width, redactCanvas.height);
      rBoxes.forEach(function (box) {
        applyPixelBox(rCtx, box);
      });
      if (rDrawing && rStart && rCur) {
        rCtx.save();
        rCtx.strokeStyle = "#005bb5";
        rCtx.lineWidth = Math.max(2, redactCanvas.width / 420);
        rCtx.setLineDash([6, 4]);
        rCtx.strokeRect(
          Math.min(rStart.x, rCur.x),
          Math.min(rStart.y, rCur.y),
          Math.abs(rCur.x - rStart.x),
          Math.abs(rCur.y - rStart.y)
        );
        rCtx.restore();
      }
      if (includeWatermark) {
        var fontSize = Math.max(12, Math.round(redactCanvas.width / 62));
        var wm = "已本地脱敏 · acyg.cc/tools";
        rCtx.save();
        rCtx.font = "600 " + fontSize + "px -apple-system, BlinkMacSystemFont, PingFang SC, sans-serif";
        var tw = rCtx.measureText(wm).width;
        var padX = Math.round(fontSize * 0.7);
        var padY = Math.round(fontSize * 0.45);
        var bx = redactCanvas.width - tw - padX * 2 - 14;
        var by = redactCanvas.height - fontSize - padY * 2 - 14;
        rCtx.fillStyle = "rgba(15, 23, 42, 0.56)";
        rCtx.fillRect(bx, by, tw + padX * 2, fontSize + padY * 2);
        rCtx.fillStyle = "rgba(255, 255, 255, 0.9)";
        rCtx.fillText(wm, bx + padX, by + fontSize + padY * 0.65);
        rCtx.restore();
      }
    }

    function loadRedactFile(file) {
      if (!file || !file.type || file.type.indexOf("image/") !== 0) return;
      var reader = new FileReader();
      reader.onload = function (ev) {
        var img = new Image();
        img.onload = function () {
          var maxSide = 1920;
          var scale = Math.min(1, maxSide / Math.max(img.width, img.height));
          redactCanvas.width = Math.round(img.width * scale);
          redactCanvas.height = Math.round(img.height * scale);
          rImg = img;
          rBoxes = [];
          redactCanvas.hidden = false;
          if (rPlaceholder) rPlaceholder.hidden = true;
          redrawRedact(false);
          syncRedactButtons();
        };
        img.src = String(ev.target && ev.target.result || "");
      };
      reader.readAsDataURL(file);
    }

    function canvasPos(e) {
      var rect = redactCanvas.getBoundingClientRect();
      return {
        x: (e.clientX - rect.left) * (redactCanvas.width / rect.width),
        y: (e.clientY - rect.top) * (redactCanvas.height / rect.height)
      };
    }

    redactInput.addEventListener("change", function () {
      if (redactInput.files && redactInput.files[0]) loadRedactFile(redactInput.files[0]);
    });
    redactStage.addEventListener("dragover", function (e) { e.preventDefault(); redactStage.classList.add("is-drag"); });
    redactStage.addEventListener("dragleave", function () { redactStage.classList.remove("is-drag"); });
    redactStage.addEventListener("drop", function (e) {
      e.preventDefault();
      redactStage.classList.remove("is-drag");
      if (e.dataTransfer && e.dataTransfer.files && e.dataTransfer.files[0]) {
        loadRedactFile(e.dataTransfer.files[0]);
      }
    });
    document.addEventListener("paste", function (e) {
      var items = e.clipboardData && e.clipboardData.items;
      if (!items) return;
      for (var i = 0; i < items.length; i++) {
        if (items[i].type && items[i].type.indexOf("image/") === 0) {
          loadRedactFile(items[i].getAsFile());
          break;
        }
      }
    });

    redactCanvas.addEventListener("pointerdown", function (e) {
      if (!rImg) return;
      e.preventDefault();
      rDrawing = true;
      rStart = canvasPos(e);
      rCur = rStart;
      if (redactCanvas.setPointerCapture) redactCanvas.setPointerCapture(e.pointerId);
    });
    redactCanvas.addEventListener("pointermove", function (e) {
      if (!rDrawing) return;
      rCur = canvasPos(e);
      redrawRedact(false);
    });
    function finishDrag() {
      if (!rDrawing || !rStart || !rCur) return;
      rDrawing = false;
      if (Math.abs(rCur.x - rStart.x) >= 6 && Math.abs(rCur.y - rStart.y) >= 6) {
        rBoxes.push({ x1: rStart.x, y1: rStart.y, x2: rCur.x, y2: rCur.y, mode: rMode });
      }
      rStart = null;
      rCur = null;
      redrawRedact(false);
      syncRedactButtons();
    }
    redactCanvas.addEventListener("pointerup", finishDrag);
    redactCanvas.addEventListener("pointercancel", finishDrag);

    if (rUndoBtn) {
      rUndoBtn.addEventListener("click", function () {
        rBoxes.pop();
        redrawRedact(false);
        syncRedactButtons();
      });
    }
    if (rClearBtn) {
      rClearBtn.addEventListener("click", function () {
        rBoxes = [];
        redrawRedact(false);
        syncRedactButtons();
      });
    }
    if (rDlBtn) {
      rDlBtn.addEventListener("click", function () {
        if (!rImg) return;
        redrawRedact(true);
        var a = document.createElement("a");
        a.download = "acyg-redacted-screenshot.png";
        a.href = redactCanvas.toDataURL("image/png");
        a.click();
        redrawRedact(false);
        trackEvent("export_redacted_screenshot");
      });
    }
  }

  // 14. Embed Widget Tab Switcher (/embed/)
  var embedTabs = document.querySelectorAll("[data-embed-tab]");
  var embedPanes = document.querySelectorAll("[data-embed-pane]");
  if (embedTabs.length && embedPanes.length) {
    embedTabs.forEach(function (tab) {
      tab.addEventListener("click", function () {
        var target = tab.getAttribute("data-embed-tab");
        embedTabs.forEach(function (t) {
          var on = t === tab;
          t.classList.toggle("active", on);
          t.setAttribute("aria-selected", on ? "true" : "false");
        });
        embedPanes.forEach(function (p) {
          p.hidden = p.getAttribute("data-embed-pane") !== target;
        });
      });
    });
  }

  document.addEventListener("click", function (e) {
    var link = e.target && e.target.closest ? e.target.closest("a[href]") : null;
    if (!link) return;
    var href = link.getAttribute("href") || "";
    if (refSrc && href.indexOf("https://www.vipai.pro/") === 0) {
      var nextHref = decorateVipaiUrl(href, refSrc);
      if (nextHref !== href) {
        link.setAttribute("href", nextHref);
        href = nextHref;
      }
    }
    if (link.classList.contains("agent-companion")) {
      trackEvent("click_agent_companion");
    } else if (link.closest(".agent-actions")) {
      trackEvent(link.classList.contains("btn-primary") ? "click_agent_download" : "click_agent_site");
    } else if (href.indexOf("vipai.pro/guest/orders") !== -1) {
      trackEvent("click_guest_orders");
    } else if (href.indexOf("vipai.pro/products") !== -1) {
      trackEvent("click_buy_vipai");
    } else if (href.indexOf("t.me/") !== -1) {
      trackEvent("click_telegram");
    }
  });
})();
