/* CDG Hong Kong LAE Strategic Workshop Hub — V2 Dual-Mode Runtime */
(function () {
  "use strict";

  const STORE_KEY = "cdg-lae-hub-v2-16dec2026-room";
  const DATA = window.LAE_DATA || {};
  const TIPS = window.TERM_TIPS || {};

  // ---- Helper Utilities ----
  const qs = (sel, root = document) => root.querySelector(sel);
  const qsa = (sel, root = document) => Array.from(root.querySelectorAll(sel));

  // Mirror already-decoded Explore images into Present Mode media slots (avoids Base64 bloat)
  function hydratePresentMedia() {
    qsa(".media-mirror[data-mirror-slot]").forEach((slotEl) => {
      const slot = slotEl.getAttribute("data-mirror-slot");
      const srcImg = qs('#explore-view [data-hero-slot="' + slot + '"] .hero-img');
      if (!srcImg) return;
      const clone = document.createElement("img");
      clone.className = "present-hero-img";
      clone.alt = slotEl.getAttribute("data-mirror-alt") || srcImg.alt || "";
      clone.src = srcImg.src;
      slotEl.replaceChildren(clone);
    });
  }

  // ---- Tip Popover Engine ----
  const tipPop = qs("#tip-pop");
  const tipTitle = qs("#tip-pop-title");
  const tipGrp = qs("#tip-pop-grp");
  const tipDesc = qs("#tip-pop-desc");
  let activeTipBtn = null;
  let tipPinned = false;
  let tipHoverTimer = null;

  function showTip(btn, pin) {
    const key = btn.getAttribute("data-tip");
    const entry = TIPS[key];
    if (!entry || !tipPop) return;
    if (tipHoverTimer) clearTimeout(tipHoverTimer);
    activeTipBtn = btn;
    tipPinned = !!pin;
    tipGrp.textContent = entry.g || "";
    tipTitle.textContent = entry.t || key;
    tipDesc.textContent = entry.d || "";
    tipPop.hidden = false;
    const rect = btn.getBoundingClientRect();
    const w = Math.min(360, window.innerWidth - 24);
    let left = Math.max(12, Math.min(rect.left, window.innerWidth - w - 12));
    let top = rect.bottom + 8;
    if (top + 140 > window.innerHeight) {
      top = Math.max(12, rect.top - 130);
    }
    tipPop.style.left = left + "px";
    tipPop.style.top = top + "px";
  }

  function hideTip() {
    if (tipHoverTimer) clearTimeout(tipHoverTimer);
    if (tipPop) tipPop.hidden = true;
    activeTipBtn = null;
    tipPinned = false;
  }

  document.addEventListener("mouseover", (e) => {
    const btn = e.target.closest(".tip[data-tip]");
    if (btn) {
      if (tipHoverTimer) clearTimeout(tipHoverTimer);
      if (!tipPinned) showTip(btn, false);
      return;
    }
    if (e.target.closest("#tip-pop") && tipHoverTimer) clearTimeout(tipHoverTimer);
  });

  document.addEventListener("mouseout", (e) => {
    if (tipPinned) return;
    const from = e.target.closest(".tip[data-tip], #tip-pop");
    const to = e.relatedTarget && e.relatedTarget.closest ? e.relatedTarget.closest(".tip[data-tip], #tip-pop") : null;
    if (from && !to) {
      tipHoverTimer = setTimeout(() => {
        if (!tipPinned) hideTip();
      }, 120);
    }
  });

  document.addEventListener("click", (e) => {
    const btn = e.target.closest(".tip[data-tip]");
    if (btn) {
      e.stopPropagation();
      if (activeTipBtn === btn && tipPinned && !tipPop.hidden) {
        hideTip();
      } else {
        showTip(btn, true);
      }
      return;
    }
    if (e.target.closest("#tip-pop-close")) {
      hideTip();
      return;
    }
    if (tipPop && !tipPop.hidden && !e.target.closest("#tip-pop")) {
      hideTip();
    }
  });

  // ---- Overlay Modal / Drawer System ----
  const overlayRoot = qs("#overlay-root");
  const overlayTitle = qs("#overlay-title");
  const overlayBody = qs("#overlay-body");
  let lastFocus = null;

  function openOverlay(title, htmlContent) {
    if (!overlayRoot) return;
    lastFocus = document.activeElement;
    overlayTitle.textContent = title;
    overlayBody.innerHTML = htmlContent;
    overlayRoot.classList.add("is-open");
    overlayRoot.setAttribute("aria-hidden", "false");
    const closeBtn = qs(".overlay-close", overlayRoot);
    if (closeBtn) closeBtn.focus();
  }

  function closeOverlay() {
    if (!overlayRoot || !overlayRoot.classList.contains("is-open")) return;
    overlayRoot.classList.remove("is-open");
    overlayRoot.setAttribute("aria-hidden", "true");
    overlayBody.innerHTML = "";
    if (lastFocus && typeof lastFocus.focus === "function") lastFocus.focus();
  }

  function buildGlossaryHtml() {
    const keys = Object.keys(TIPS).sort((a, b) => TIPS[a].t.localeCompare(TIPS[b].t));
    let rows = keys
      .map((k) => {
        const it = TIPS[k];
        return `<tr data-gsearch="${(it.t + " " + it.g + " " + it.d).toLowerCase().replace(/"/g, "")}">
          <td><strong>${it.t}</strong><div class="muted-note">${it.g}</div></td>
          <td>${it.d}</td>
        </tr>`;
      })
      .join("");
    rows += `<tr data-gsearch="[tbc] unverified marker provisional verification required">
      <td><strong>[TBC] Tag</strong><div class="muted-note">Verification Standard</div></td>
      <td>To Be Confirmed — marks provisional numbers, private partner claims, or unverified market estimates preserved honestly without guessing.</td>
    </tr>`;
    return `
      <p><strong>${keys.length + 1} verified HK LAE companies, agencies, statutory terms &amp; tags</strong> — click any highlighted inline term across the hub or search here:</p>
      <div class="filter-bar"><input type="search" class="search-inp glossary-search" placeholder="Filter glossary (e.g. AOP, AC-016, Cap. 41, Sparky, CITF)…" aria-label="Filter glossary"></div>
      <div class="tbl-wrap"><table class="tbl glossary-tbl"><thead><tr><th>Term / Organisation</th><th>Plain-English Definition &amp; Workshop Role</th></tr></thead><tbody>${rows}</tbody></table></div>
    `;
  }

  function openDrawerKey(key) {
    if (key === "glossary") {
      openOverlay("Plain-English HK LAE Glossary (" + (Object.keys(TIPS).length + 1) + " Entries)", buildGlossaryHtml());
      return;
    }
    const tpl = qs('#tpl-' + key);
    if (tpl) {
      openOverlay(tpl.getAttribute("data-title") || "Reference Note", tpl.innerHTML);
    }
  }

  document.addEventListener("click", (e) => {
    const drawerTrigger = e.target.closest("[data-drawer]");
    if (drawerTrigger) {
      openDrawerKey(drawerTrigger.getAttribute("data-drawer"));
      return;
    }
    if (e.target.id === "btn-fasttrack") openDrawerKey("fasttrack");
    else if (e.target.id === "btn-sources") openDrawerKey("SRC");
    else if (e.target.id === "btn-glossary") openDrawerKey("glossary");
    else if (e.target.closest(".overlay-close") || e.target === overlayRoot) closeOverlay();
  });

  document.addEventListener("input", (e) => {
    if (e.target.classList.contains("glossary-search")) {
      const q = e.target.value.trim().toLowerCase();
      qsa("#overlay-body .glossary-tbl tbody tr").forEach((tr) => {
        tr.style.display = !q || (tr.getAttribute("data-gsearch") || "").includes(q) ? "" : "none";
      });
    }
  });

  // ---- Interactive Chapter 01 Explorer A: SVG Bubble Inspector & Live AOP Table ----
  const ecoMap = {};
  ((DATA.ecosystem && DATA.ecosystem.archetypes) || []).forEach((a) => { ecoMap[a.id] = a; });

  function selectArchetype(id) {
    const it = ecoMap[id];
    const insp = qs("#eco-inspector");
    if (!it || !insp) return;
    qsa(".eco-bubble").forEach((el) => el.classList.toggle("is-selected", el.getAttribute("data-arch") === id));
    insp.innerHTML = `
      <div class="card-h"><h4>${it.num}. ${it.name}</h4><span class="tag tone-${it.tone}">${it.scale}</span></div>
      <p><strong>Named Players:</strong> ${it.named}</p>
      <p><strong>Teaming DNA:</strong> ${it.teaming_dna}</p>
      <p><strong>Objective Role (Ch 01):</strong> ${it.neutral_role}</p>
      <p style="margin-top:8px;padding-top:8px;border-top:1px dashed var(--line)"><strong>CDG Fit Lens (Ch 04 Preview):</strong> ${it.cdg_relationship}</p>
    `;
  }

  let activeAopGrp = "all";
  function filterAopTable() {
    const inp = qs("#aop-search");
    const q = inp ? inp.value.trim().toLowerCase() : "";
    let shown = 0;
    qsa("#aop-tbody tr").forEach((tr) => {
      const grp = tr.getAttribute("data-group") || "";
      const txt = (tr.getAttribute("data-search") || "").toLowerCase();
      const ok = (activeAopGrp === "all" || grp === activeAopGrp) && (!q || txt.includes(q));
      tr.classList.toggle("is-filtered-out", !ok);
      if (ok) shown++;
    });
    const cnt = qs("#aop-shown-cnt");
    if (cnt) cnt.textContent = String(shown);
  }

  // ---- Explorer B: CAD Circular Filter, Timeline Selector, UTM Scenarios ----
  function selectTimeline(id) {
    const list = (DATA.regulatory && DATA.regulatory.milestones_12) || [];
    const hit = list.find((m) => m.id === id) || list[0];
    if (!hit) return;
    qsa(".tl-node").forEach((b) => b.classList.toggle("is-active", b.getAttribute("data-tl") === hit.id));
    const detail = qs("#tl-detail");
    if (detail) {
      detail.innerHTML = `<div class="card-h"><h4>${hit.date} · ${hit.title}</h4><span class="tag tone-navy">${hit.id}</span></div><p>${hit.detail}</p>`;
    }
  }

  function selectUtmScenario(id) {
    const list = (DATA.regulatory && DATA.regulatory.utm_scenarios) || [];
    const hit = list.find((s) => s.id === id) || list[0];
    if (!hit) return;
    qsa("[data-utm-sc]").forEach((b) => b.classList.toggle("is-active", b.getAttribute("data-utm-sc") === hit.id));
    const out = qs("#utm-sc-detail");
    if (out) {
      out.innerHTML = `<div class="card-h"><h4>${hit.name}</h4></div><p><strong>Trigger:</strong> ${hit.trigger}</p><p><strong>Strategic Impact:</strong> ${hit.impact}</p>`;
    }
  }

  // ---- Generic Data-Filter Handlers ----
  document.addEventListener("click", (e) => {
    const bub = e.target.closest(".eco-bubble[data-arch]");
    if (bub) { selectArchetype(bub.getAttribute("data-arch")); return; }

    const aopPill = e.target.closest("[data-aop-grp]");
    if (aopPill) {
      activeAopGrp = aopPill.getAttribute("data-aop-grp");
      qsa("[data-aop-grp]").forEach((p) => p.classList.toggle("is-active", p === aopPill));
      filterAopTable();
      return;
    }

    const cadPill = e.target.closest("[data-cad-cat]");
    if (cadPill) {
      const cat = cadPill.getAttribute("data-cad-cat");
      qsa("[data-cad-cat]").forEach((p) => p.classList.toggle("is-active", p === cadPill));
      qsa(".cad-card").forEach((c) => c.classList.toggle("is-filtered-out", cat !== "all" && c.getAttribute("data-cat") !== cat));
      return;
    }

    const citfPill = e.target.closest("[data-citf-cl]");
    if (citfPill) {
      const cl = citfPill.getAttribute("data-citf-cl");
      qsa("[data-citf-cl]").forEach((p) => p.classList.toggle("is-active", p === citfPill));
      qsa("#citf-tbody tr").forEach((tr) => tr.classList.toggle("is-filtered-out", cl !== "all" && tr.getAttribute("data-cluster") !== cl));
      return;
    }

    const tlBtn = e.target.closest(".tl-node[data-tl]");
    if (tlBtn) { selectTimeline(tlBtn.getAttribute("data-tl")); return; }

    const scBtn = e.target.closest("[data-utm-sc]");
    if (scBtn) { selectUtmScenario(scBtn.getAttribute("data-utm-sc")); return; }

    const scoreBtn = e.target.closest("[data-score-filter]");
    if (scoreBtn) {
      const mode = scoreBtn.getAttribute("data-score-filter");
      qsa("[data-score-filter]").forEach((b) => b.classList.toggle("is-active", b === scoreBtn));
      qsa(".score-row").forEach((r) => {
        const active = r.getAttribute("data-active") === "1";
        const show = mode === "all" || (mode === "top4" && active) || (mode === "no" && !active);
        r.classList.toggle("is-filtered-out", !show);
      });
      return;
    }

    const caseTab = e.target.closest(".case-tab[data-case]");
    if (caseTab) {
      activateCaseTab(caseTab.getAttribute("data-case"));
      return;
    }

    const jumpCase = e.target.closest("[data-jump-case]");
    if (jumpCase) {
      const code = jumpCase.getAttribute("data-jump-case");
      activateCaseTab(code);
      const sec = qs("#ch5");
      if (sec) sec.scrollIntoView({ behavior: "smooth" });
      return;
    }

    const blowBtn = e.target.closest(".blowup-btn");
    if (blowBtn) {
      const target = qs("#" + blowBtn.getAttribute("aria-controls"));
      const expanded = blowBtn.getAttribute("aria-expanded") === "true";
      blowBtn.setAttribute("aria-expanded", String(!expanded));
      if (target) target.hidden = expanded;
      return;
    }

    const chBtn = e.target.closest(".ch-tab[data-target]");
    if (chBtn) {
      const id = chBtn.getAttribute("data-target");
      qsa(".ch-tab").forEach((b) => b.classList.toggle("is-active", b === chBtn));
      const sec = qs("#" + id);
      if (sec) sec.scrollIntoView({ behavior: "smooth" });
      return;
    }
  });

  document.addEventListener("input", (e) => {
    if (e.target.id === "aop-search") filterAopTable();
  });

  function activateCaseTab(code) {
    qsa(".case-tab").forEach((b) => {
      const on = b.getAttribute("data-case") === code;
      b.classList.toggle("is-active", on);
      b.setAttribute("aria-selected", String(on));
    });
    qsa(".case-panel").forEach((p) => p.classList.toggle("is-active", p.id === "panel-" + code));
  }

  // ---- Interactive Scroll-Spy for 6 Top Chapters ----
  if ("IntersectionObserver" in window) {
    const chObs = new IntersectionObserver((entries) => {
      entries.forEach((ent) => {
        if (ent.isIntersecting) {
          const id = ent.target.id;
          qsa(".ch-tab").forEach((b) => b.classList.toggle("is-active", b.getAttribute("data-target") === id));
        }
      });
    }, { rootMargin: "-110px 0px -60% 0px", threshold: 0.01 });
    qsa(".chapter-sec").forEach((s) => chObs.observe(s));
  }

  // ---- 2-Rail Guided Present Mode (Core 16 + Deep-Dive D1-D8 / Full 24) ----
  const coreBeats = qsa('.pres-beat[data-rail="core"]');
  const deepBeats = qsa('.pres-beat[data-rail="deep"]');
  const allBeats = qsa(".pres-beat");
  let presTrack = "core"; // "core" (16) or "full" (24)
  let presIdx = 0;        // active index inside current rail list
  let activeDeepId = null; // when detoured cleanly via Deep-Dive button
  let returnCoreIdx = 0;

  function activeRailList() {
    return presTrack === "full" ? allBeats : coreBeats;
  }

  function showBeat() {
    allBeats.forEach((b) => b.classList.remove("is-active"));
    let current = null;
    const ctr = qs("#present-counter");
    const backBtn = qs("#pres-back-core");
    const trackBtn = qs("#pres-track-toggle");

    if (activeDeepId) {
      const idx = deepBeats.findIndex((b) => b.getAttribute("data-beat-id") === activeDeepId);
      current = deepBeats[Math.max(0, idx)];
      if (ctr) ctr.textContent = `${activeDeepId} / ${String(deepBeats.length).padStart(2, "0")} · Deep-Dive`;
      if (backBtn) backBtn.hidden = false;
    } else {
      const list = activeRailList();
      presIdx = Math.max(0, Math.min(presIdx, list.length - 1));
      current = list[presIdx];
      if (ctr) ctr.textContent = `${String(presIdx + 1).padStart(2, "0")} / ${String(list.length).padStart(2, "0")}`;
      if (backBtn) backBtn.hidden = true;
    }

    if (current) {
      current.classList.add("is-active");
      const ch = current.getAttribute("data-pres-ch");
      qsa(".pres-jump").forEach((j) => j.classList.toggle("is-active", j.getAttribute("data-pres-ch") === ch));
    }
    if (trackBtn) {
      trackBtn.textContent = presTrack === "core" ? "Track: Core 16" : "Track: Full 24";
    }

    // Update contextual Deep-Dive chip
    const ddChip = qs("#pres-deep-ctx");
    if (ddChip && current) {
      const rel = current.getAttribute("data-deep-link") || "";
      if (rel && !activeDeepId) {
        ddChip.hidden = false;
        ddChip.setAttribute("data-go-deep", rel);
        ddChip.textContent = `Deep-Dive ${rel} (D)`;
      } else {
        ddChip.hidden = true;
      }
    }
  }

  function enterPresentMode(startIdx) {
    document.body.classList.add("present-mode");
    activeDeepId = null;
    if (typeof startIdx === "number") presIdx = startIdx;
    showBeat();
  }

  function exitPresentMode() {
    document.body.classList.remove("present-mode");
    activeDeepId = null;
  }

  function stepPresent(delta) {
    if (activeDeepId) {
      const i = deepBeats.findIndex((b) => b.getAttribute("data-beat-id") === activeDeepId);
      const next = i + delta;
      if (next >= 0 && next < deepBeats.length) {
        activeDeepId = deepBeats[next].getAttribute("data-beat-id");
      } else if (delta > 0) {
        activeDeepId = null;
        presIdx = Math.min(activeRailList().length - 1, returnCoreIdx + 1);
      } else {
        activeDeepId = null;
        presIdx = returnCoreIdx;
      }
      showBeat();
      return;
    }
    const list = activeRailList();
    presIdx = Math.max(0, Math.min(list.length - 1, presIdx + delta));
    showBeat();
  }

  document.addEventListener("click", (e) => {
    if (e.target.id === "btn-present") { enterPresentMode(0); return; }
    if (e.target.id === "pres-exit") { exitPresentMode(); return; }
    if (e.target.id === "pres-prev") { stepPresent(-1); return; }
    if (e.target.id === "pres-next") { stepPresent(1); return; }
    if (e.target.id === "pres-back-core") {
      activeDeepId = null;
      presIdx = returnCoreIdx;
      showBeat();
      return;
    }
    if (e.target.id === "pres-track-toggle") {
      presTrack = presTrack === "core" ? "full" : "core";
      activeDeepId = null;
      presIdx = 0;
      showBeat();
      return;
    }
    const goDeep = e.target.closest("[data-go-deep]");
    if (goDeep) {
      if (!activeDeepId) returnCoreIdx = presIdx;
      activeDeepId = goDeep.getAttribute("data-go-deep");
      showBeat();
      return;
    }
    const jBtn = e.target.closest(".pres-jump[data-pres-ch]");
    if (jBtn) {
      const ch = jBtn.getAttribute("data-pres-ch");
      activeDeepId = null;
      const list = activeRailList();
      const idx = list.findIndex((b) => b.getAttribute("data-pres-ch") === ch);
      if (idx >= 0) presIdx = idx;
      showBeat();
      return;
    }
  });

  // Keyboard shortcuts
  document.addEventListener("keydown", (e) => {
    const bub = e.target && e.target.closest ? e.target.closest(".eco-bubble[data-arch]") : null;
    if (bub && (e.key === "Enter" || e.key === " ")) {
      e.preventDefault();
      selectArchetype(bub.getAttribute("data-arch"));
      return;
    }
    const tag = (e.target && e.target.tagName) || "";
    const inInput = tag === "INPUT" || tag === "TEXTAREA";
    if (e.key === "Escape") {
      if (tipPop && !tipPop.hidden) { hideTip(); return; }
      if (overlayRoot && overlayRoot.classList.contains("is-open")) { closeOverlay(); return; }
      if (document.body.classList.contains("present-mode")) { exitPresentMode(); return; }
    }
    if (inInput || (overlayRoot && overlayRoot.classList.contains("is-open"))) return;

    if (document.body.classList.contains("present-mode")) {
      if (e.key === "ArrowRight" || e.key === "PageDown" || e.key === " ") { e.preventDefault(); stepPresent(1); }
      else if (e.key === "ArrowLeft" || e.key === "PageUp") { e.preventDefault(); stepPresent(-1); }
      else if (e.key === "Home") { e.preventDefault(); activeDeepId = null; presIdx = 0; showBeat(); }
      else if (e.key === "End") { e.preventDefault(); activeDeepId = null; presIdx = activeRailList().length - 1; showBeat(); }
      else if (e.key.toLowerCase() === "d") {
        const dd = qs("#pres-deep-ctx");
        if (dd && !dd.hidden) { e.preventDefault(); dd.click(); }
      } else if (e.key.toLowerCase() === "b" && activeDeepId) {
        e.preventDefault();
        activeDeepId = null;
        presIdx = returnCoreIdx;
        showBeat();
      }
      return;
    }

    if (e.key.toLowerCase() === "p") enterPresentMode(0);
    else if (e.key.toLowerCase() === "f") openDrawerKey("fasttrack");
    else if (e.key.toLowerCase() === "s") openDrawerKey("SRC");
    else if (e.key.toLowerCase() === "g") openDrawerKey("glossary");
  });

  // ---- Print-to-PDF 1-to-1 Controls ----
  function triggerPrint(modeClass) {
    document.body.classList.remove("print-core", "print-full", "print-present-full");
    document.body.classList.add(modeClass);
    document.body.classList.toggle("print-present-full", modeClass === "print-core" && presTrack === "full");
    window.print();
  }
  document.addEventListener("click", (e) => {
    if (e.target.id === "btn-print-core") triggerPrint("print-core");
    else if (e.target.id === "btn-print-full") triggerPrint("print-full");
  });

  // ---- Bidirectional Synced Workshop Checklist & Room Decisions ----
  function loadState() {
    try {
      return JSON.parse(localStorage.getItem(STORE_KEY) || "{}") || {};
    } catch (_) {
      return {};
    }
  }
  function saveState(st) {
    try { localStorage.setItem(STORE_KEY, JSON.stringify(st)); } catch (_) {}
  }

  let roomState = loadState();
  if (!roomState.decisions) roomState.decisions = {};
  if (!Array.isArray(roomState.picks)) roomState.picks = [];
  if (!roomState.notes) roomState.notes = {};

  function renderChecklistUI() {
    qsa("[data-dec-id][data-val]").forEach((btn) => {
      const id = btn.getAttribute("data-dec-id");
      const val = btn.getAttribute("data-val");
      btn.classList.toggle("is-picked", roomState.decisions[id] === val);
    });
    qsa("[data-pick]").forEach((btn) => {
      btn.classList.toggle("is-picked", roomState.picks.includes(btn.getAttribute("data-pick")));
    });
    ["note-1", "owners-cap", "warm-accounts", "mine-rooms", "mine-oppe"].forEach((fid) => {
      const val = roomState.notes[fid] || "";
      qsa('[data-field="' + fid + '"]').forEach((inp) => {
        if (inp.value !== val) inp.value = val;
      });
    });

    // Update Live Decision Summary visibility & contents (hidden until touched!)
    const hasAny =
      Object.keys(roomState.decisions).length > 0 ||
      roomState.picks.length > 0 ||
      Object.values(roomState.notes).some((v) => String(v || "").trim().length > 0);
    qsa(".live-summary-wrap").forEach((wrap) => {
      wrap.classList.toggle("is-empty-summary", !hasAny);
    });
    const labels = { A: "Case Study A", B: "Case Study B", C: "Case Study C", D: "Case Study D", E: "Opportunity E" };
    const pTxt = roomState.picks.map((c) => labels[c] || c).join(" + ") || "None yet";
    qsa(".sum-p2").forEach((el) => { el.textContent = pTxt; });
    const dTxt = [1, 2, 3].map((i) => `D${i}: ${roomState.decisions[String(i)] || "Pending"}`).join(" · ");
    qsa(".sum-decs").forEach((el) => { el.textContent = dTxt; });
  }

  document.addEventListener("click", (e) => {
    const decBtn = e.target.closest("[data-dec-id][data-val]");
    if (decBtn) {
      const id = decBtn.getAttribute("data-dec-id");
      const val = decBtn.getAttribute("data-val");
      roomState.decisions[id] = roomState.decisions[id] === val ? "" : val;
      if (!roomState.decisions[id]) delete roomState.decisions[id];
      saveState(roomState);
      renderChecklistUI();
      return;
    }
    const pickBtn = e.target.closest("[data-pick]");
    if (pickBtn) {
      const code = pickBtn.getAttribute("data-pick");
      if (roomState.picks.includes(code)) {
        roomState.picks = roomState.picks.filter((x) => x !== code);
      } else {
        roomState.picks.push(code);
      }
      saveState(roomState);
      renderChecklistUI();
      return;
    }
    if (e.target.closest(".btn-export-notes")) {
      const names = { A: "Case Study A", B: "Case Study B", C: "Case Study C", D: "Case Study D", E: "Opportunity E" };
      const lines = [
        "CDG Hong Kong LAE Strategic Workshop — Room Decisions Summary (16 Dec 2026)",
        "========================================================================",
        "Decision 1 (Gate 1 Mandate, Spend Cap & Senior Hour Cap): " + (roomState.decisions["1"] || "Pending"),
        "Decision 2 (Innology Teaming & Lean Cat. A2 AOP): " + (roomState.decisions["2"] || "Pending"),
        "Decision 3 (Lead Angles, HQ DD & Action Owners): " + (roomState.decisions["3"] || "Pending"),
        "Selected Case Study Focus: " + (roomState.picks.map((c) => names[c] || c).join(", ") || "None selected"),
        "",
        "Room Notes (Mandate & Guardrails): " + (roomState.notes["note-1"] || "-"),
        "Weekly Senior Cap & Named Action Owners: " + (roomState.notes["owners-cap"] || "-"),
        "Target Warm Accounts (Q1 6-8 Cap): " + (roomState.notes["warm-accounts"] || "-"),
        "Priority Engineering / Industry Rooms: " + (roomState.notes["mine-rooms"] || "-"),
        "Opportunity E Nominations: " + (roomState.notes["mine-oppe"] || "-"),
      ];
      const blob = new Blob([lines.join("\n")], { type: "text/plain;charset=utf-8" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = "CDG_LAE_Workshop_Decisions_16Dec2026.txt";
      document.body.appendChild(a);
      a.click();
      a.remove();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
    }
  });

  document.addEventListener("input", (e) => {
    const fld = e.target.getAttribute && e.target.getAttribute("data-field");
    if (fld) {
      roomState.notes[fld] = e.target.value;
      saveState(roomState);
      renderChecklistUI();
    }
  });

  // ---- Boot Initialization ----
  hydratePresentMedia();
  selectArchetype("A6");
  selectTimeline("T8");
  selectUtmScenario("A");
  renderChecklistUI();
})();
