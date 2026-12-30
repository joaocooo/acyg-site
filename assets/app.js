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
