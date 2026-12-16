(function(){
  "use strict";

  /* Shared Inline Dictionary Data (drives both inline tips and auto-populated Glossary) */
  var TERM_TIPS = {{tips_json}};

  var DRAWER_TITLES = {
    "1A": "Reference 1A · Regulatory Sandbox X & Live BVLOS Corridors (SUP 30/26)",
    "1B": "Reference 1B · CAD Advisory Circulars & Licensing Quick-Card (AC-002 to AC-017)",
    "1T": "Reference 1T · Full 12-Milestone Statutory Timeline & Official Links",
    "2M": "Reference 2M · Full Direct 5+1 HK LAE Sector Crowding Matrix",
    "2S": "Reference 2S · Six Concrete Hong Kong Market Scenes & Benchmarks",
    "2A": "Reference 2A · Hong Kong Funding & CITF Drone/Dock Toolbox (Verified May–Sept 2026 Rules)",
    "2L": "Reference 2L · Statutory Spine, Insurance Tiers & 7-Signal Opportunity Matrix",
    "3U": "Reference 3U · 2028–2029 Airspace (UTM) Stress-Test Scenarios",
    "3A": "Reference 3A · Parent Affiliate (華設) & Market Neutrality",
    "5A": "Reference 5A · Priority Non-CSCEC Wet-Charter Bench & Pricing Floor",
    "5D": "Reference 5D · Pilot Hurdles, Pre-SPV Liability & Gate 2 Ops Model",
    "5G": "Reference 5G · Q1 1–1–1 Sprint, 5-Stakeholder Radar, Client Q&A & Risk Matrix",
    "roster": "Full Official Sandbox X UTM & Shared-Platform Occupants (Oct 2026 TLB Lists)",
    "SRC": "Verified Official Sources & Deep-Dive Reading Room (Sources & Links)",
    "glossary": "Plain-English LAE Glossary (Quick Reference)"
  };

  function populateGlossary(rootEl) {
    if (!rootEl) return;
    var tbody = rootEl.querySelector("#glossary-tbody");
    if (!tbody) return;
    tbody.innerHTML = "";
    var entries = Object.keys(TERM_TIPS).map(function(k){ return TERM_TIPS[k]; });
    entries.sort(function(a, b){
      if ((a.g || "") !== (b.g || "")) return (a.g || "").localeCompare(b.g || "");
      return (a.t || "").localeCompare(b.t || "");
    });
    entries.push({
      t: "[TBC] Marker",
      g: "Workshop Standard",
      d: "Unverified pricing, grant caps, or commercial quotes awaiting live Hong Kong buyer or insurer bids—explicitly flagged rather than guessed."
    });
    entries.forEach(function(item){
      var tr = document.createElement("tr");
      var td1 = document.createElement("td");
      var strong = document.createElement("strong");
      strong.textContent = item.t || "";
      td1.appendChild(strong);
      var td2 = document.createElement("td");
      td2.textContent = item.g || "";
      var td3 = document.createElement("td");
      td3.textContent = item.d || "";
      tr.appendChild(td1);
      tr.appendChild(td2);
      tr.appendChild(td3);
      tbody.appendChild(tr);
    });
  }

  /* 1. Build Print Appendix once from template slots */
  var appBody = document.getElementById("print-appendix-body");
  if (appBody) {
    ["1A","1B","1T","2M","2S","2A","2L","3U","3A","5A","5D","5G","roster","SRC","glossary"].forEach(function(key){
      var tpl = document.getElementById("tpl-" + key);
      if (!tpl) return;
      var sec = document.createElement("article");
      sec.className = "slide";
      var h = document.createElement("h3");
      h.textContent = DRAWER_TITLES[key] || key;
      sec.appendChild(h);
      sec.appendChild(tpl.content.cloneNode(true));
      if (key === "glossary") populateGlossary(sec);
      var srch = sec.querySelector(".glossary-search");
      if (srch) srch.remove();
      appBody.appendChild(sec);
    });
  }

  /* 2. Unified Overlay Manager (Focus Trap + Restore + Stacked Esc) */
  var ovRoot = document.getElementById("overlay-root");
  var ovPanel = document.getElementById("overlay-panel");
  var ovTitle = document.getElementById("overlay-title");
  var ovBody = document.getElementById("overlay-body");
  var ovClose = document.getElementById("overlay-close");
  var ovBackdrop = document.getElementById("overlay-backdrop");
  var lastTrigger = null;

  function focusablesIn(el) {
    return Array.prototype.slice.call(
      el.querySelectorAll('a[href],button:not([disabled]),input:not([disabled]),textarea:not([disabled]),select:not([disabled]),[tabindex]:not([tabindex="-1"])')
    );
  }

  function openOverlay(modeClass, title, nodeOrHtml, trigger) {
    if (typeof closeTip === "function") closeTip(false);
    lastTrigger = trigger || document.activeElement;
    if (lastTrigger && lastTrigger.hasAttribute("aria-expanded")) {
      lastTrigger.setAttribute("aria-expanded", "true");
    }
    ovPanel.className = "overlay-panel " + modeClass;
    ovTitle.textContent = title;
    ovBody.innerHTML = "";
    if (typeof nodeOrHtml === "string") {
      ovBody.innerHTML = nodeOrHtml;
    } else {
      ovBody.appendChild(nodeOrHtml);
    }
    ovRoot.classList.add("is-open");
    ovBody.scrollTop = 0;
    var focusTarget = ovBody.querySelector(".glossary-search") || ovClose;
    setTimeout(function(){ focusTarget.focus(); }, 10);
  }

  function closeOverlay() {
    if (!ovRoot.classList.contains("is-open")) return false;
    ovRoot.classList.remove("is-open");
    if (lastTrigger && lastTrigger.hasAttribute("aria-expanded")) {
      lastTrigger.setAttribute("aria-expanded", "false");
    }
    if (lastTrigger && typeof lastTrigger.focus === "function") {
      lastTrigger.focus();
    }
    lastTrigger = null;
    return true;
  }

  function openDrawerKey(key, trigger) {
    var tpl = document.getElementById("tpl-" + key);
    if (!tpl) return;
    var frag = tpl.content.cloneNode(true);
    if (key === "glossary") populateGlossary(frag);
    var wideKeys = { "roster": 1, "1T": 1, "2M": 1, "2L": 1, "3U": 1, "5G": 1, "SRC": 1 };
    var mode = wideKeys[key] ? "mode-wide" : "mode-drawer";
    openOverlay(mode, DRAWER_TITLES[key] || key, frag, trigger);
    if (key === "glossary") {
      var input = ovBody.querySelector(".glossary-search");
      var rows = Array.prototype.slice.call(ovBody.querySelectorAll(".glossary-tbl tbody tr"));
      if (input) {
        input.addEventListener("input", function(){
          var q = input.value.trim().toLowerCase();
          rows.forEach(function(tr){
            tr.style.display = (!q || tr.textContent.toLowerCase().indexOf(q) >= 0) ? "" : "none";
          });
        });
      }
    }
  }

  function openFastTrack(trigger) {
    var tpl = document.getElementById("tpl-fasttrack");
    if (!tpl) return;
    openOverlay("mode-center", "Executive 2-Minute Fast-Track", tpl.content.cloneNode(true), trigger);
  }

  function openPrintChooser(trigger) {
    var isFull = !document.body.classList.contains("print-core");
    var html = '' +
      '<p class="lead" style="margin-bottom:14px">Choose which layout to prepare for Print / Save as PDF (A4 portrait):</p>' +
      '<label class="subcard card-white" style="display:flex;gap:10px;align-items:flex-start;cursor:pointer;margin-bottom:10px">' +
      '  <input type="radio" name="packChoice" value="full" ' + (isFull ? "checked" : "") + ' style="margin-top:4px">' +
      '  <span><strong>Full Reading Pack (Default)</strong><br><span style="font-size:.86rem;color:var(--ink-2)">All 5 Chapters (19 sections · Case Studies A–D flattened) plus Reference Appendices 1A, 1B, 1T, 2M, 2S, 2A, 2L, 3U, 3A, 5A, 5D, 5G, Roster, Sources (SRC) &amp; Glossary.</span></span>' +
      '</label>' +
      '<label class="subcard card-white" style="display:flex;gap:10px;align-items:flex-start;cursor:pointer;margin-bottom:12px">' +
      '  <input type="radio" name="packChoice" value="core" ' + (!isFull ? "checked" : "") + ' style="margin-top:4px">' +
      '  <span><strong>Core Pack Only</strong><br><span style="font-size:.86rem;color:var(--ink-2)">Executive cover, Core Chapters 01–05 (Case Studies A–D flattened), and today’s recorded decisions without appendices.</span></span>' +
      '</label>' +
      '<p style="font-size:.79rem;color:var(--ink-2);margin:0 0 12px;background:var(--paper);border:1px solid var(--rule);border-radius:6px;padding:7px 10px"><strong>Tip:</strong> Uncheck “Headers and footers” in Chrome’s print dialog for a clean borderless executive PDF.</p>' +
      '<div style="display:flex;justify-content:flex-end;gap:8px">' +
      '  <button type="button" class="btn-secondary" id="print-cancel-btn">Cancel</button>' +
      '  <button type="button" class="btn-primary" id="do-print-btn">Print / Save as PDF</button>' +
      '</div>';
    openOverlay("mode-compact", "Print / Save as PDF", html, trigger);
    document.getElementById("print-cancel-btn").addEventListener("click", closeOverlay);
    document.getElementById("do-print-btn").addEventListener("click", function(){
      var sel = ovBody.querySelector('input[name="packChoice"]:checked');
      var mode = sel ? sel.value : "full";
      document.body.classList.remove("print-full", "print-core");
      document.body.classList.add(mode === "core" ? "print-core" : "print-full");
      closeOverlay();
      window.print();
    });
  }

  ovClose.addEventListener("click", closeOverlay);
  ovBackdrop.addEventListener("click", closeOverlay);

  ovRoot.addEventListener("keydown", function(e){
    if (e.key !== "Tab") return;
    var items = focusablesIn(ovPanel);
    if (!items.length) return;
    var first = items[0], last = items[items.length - 1];
    if (e.shiftKey && document.activeElement === first) {
      e.preventDefault();
      last.focus();
    } else if (!e.shiftKey && document.activeElement === last) {
      e.preventDefault();
      first.focus();
    }
  });

  document.querySelectorAll("[data-drawer]").forEach(function(btn){
    btn.addEventListener("click", function(){ openDrawerKey(btn.getAttribute("data-drawer"), btn); });
  });
  document.getElementById("btn-fasttrack").addEventListener("click", function(){ openFastTrack(this); });
  document.querySelectorAll("[data-open-fasttrack]").forEach(function(btn){
    btn.addEventListener("click", function(){ openFastTrack(btn); });
  });
  var btnSources = document.getElementById("btn-sources");
  if (btnSources) btnSources.addEventListener("click", function(){ openDrawerKey("SRC", this); });
  document.getElementById("btn-glossary").addEventListener("click", function(){ openDrawerKey("glossary", this); });
  document.getElementById("btn-print").addEventListener("click", function(){ openPrintChooser(this); });
  document.getElementById("close-print-btn").addEventListener("click", function(){ openPrintChooser(this); });

  document.querySelectorAll(".inline-blowup-btn[aria-controls]").forEach(function(btn){
    var target = document.getElementById(btn.getAttribute("aria-controls"));
    if (!target) return;
    btn.addEventListener("click", function(){
      var on = target.classList.toggle("is-open");
      btn.setAttribute("aria-expanded", on ? "true" : "false");
    });
  });

  /* 3. SVG / HTML Linked Highlighting (data-ref) */
  function setLinked(ref) {
    document.querySelectorAll("[data-ref]").forEach(function(el){
      var match = ref && el.getAttribute("data-ref") === ref;
      el.classList.toggle("is-linked", !!match);
      if (el.classList.contains("svg-node")) {
        el.classList.toggle("is-dim", !!ref && !match);
      }
    });
  }
  document.querySelectorAll("[data-ref]").forEach(function(el){
    var ref = el.getAttribute("data-ref");
    el.addEventListener("mouseenter", function(){ setLinked(ref); });
    el.addEventListener("mouseleave", function(){ setLinked(""); });
    el.addEventListener("focus", function(){ setLinked(ref); });
    el.addEventListener("blur", function(){ setLinked(""); });
    el.addEventListener("click", function(){ setLinked(ref); });
  });

  /* 4. Chapter 02 Chart 1 (Sandbox X Distribution) */
  var DIST_NOTES = {
    utm: "<strong>15 UTM Demonstrations (39.5%):</strong> Primes led by CMHK, China Telecom, China Unicom, Esri, Thales, LSCM, SUTPC, and Chinney Alliance + CETC are competing to anchor Hong Kong’s 2028 SLATMS airspace architecture.",
    other: "<strong>13 Other Complex Scenarios (34.2%):</strong> Domain-specific industrial, utility &amp; technical risk trials (CLP, Towngas, HAECO, HKUST + RaSpect, Aerovision/Innology)—demonstrating active vertical demand.",
    shared: "<strong>6 Shared-Platform Projects (15.8%):</strong> Cross-department networks spanning Police, Fire, Marine, CEDD, DSD, HyD, MTR, EMSD &amp; ArchSD (e.g., Esri across 12 collaborators: 9 govt departments + 3 partners)—consolidating public-agency workflows.",
    uca: "<strong>4 Unconventional Aircraft &gt;150 kg (10.5%):</strong> Pre-legislative eVTOL consortiums (AECOM + AutoFlight + Chun Wo; KC Smart Mobility + Cyberport + EHang; China Travel; Geosys + DevB)—testing &gt;150 kg frameworks ahead of 2027 law."
  };
  var distTakeaway = document.getElementById("dist-takeaway");
  document.querySelectorAll("[data-dist-bar]").forEach(function(btn){
    btn.addEventListener("click", function(){
      var key = btn.getAttribute("data-dist-bar");
      document.querySelectorAll("[data-dist-bar]").forEach(function(b){
        var on = b === btn;
        b.classList.toggle("is-active", on);
        b.setAttribute("aria-pressed", on ? "true" : "false");
      });
      if (distTakeaway && DIST_NOTES[key]) distTakeaway.innerHTML = DIST_NOTES[key];
    });
  });

  /* 5. Chapter 02 Chart 2 (2D Direct 5+1 Sector Quadrant Map Inspector) */
  var SCATTER_DATA = {
    L1: {
      tone: "tone-red", badgeColor: "var(--heat-red-dark)",
      badge: "RED · PACKED / CAPEX",
      title: "1. Drones & Hardware",
      comp: "Mature Mainland OEMs (DJI, AutoFlight, EHang, JOUAV, Flyability) lead manufacturing; 2 docks on CITF (PA26-132, PA26-041), 4 eVTOL trials.",
      part: "Aircraft (≤150 kg & >150 kg), automated docks (AC-016), sensors, batteries, maintenance (MRO).",
      verdict: "High capital depreciation — best sourced or leased rather than manufactured or owned early."
    },
    L2: {
      tone: "tone-red", badgeColor: "var(--heat-red-dark)",
      badge: "RED · GIANTS (55%+ OF SANDBOX X)",
      title: "2. Airspace & Traffic Control (UTM)",
      comp: "Telecom and GIS primes (CMHK, Esri, China Telecom, China Unicom, Thales, SUTPC, LSCM, Chinney+CETC) dominate 15 UTM + 6 Shared-Platform Sandbox X trials.",
      part: "Digital flight traffic control, 2028 SLATMS, OFCA 1.4 GHz / 5G comms, GNSS interference checks.",
      verdict: "Crowded at prime level; a short-term pre-UTM gap exists before 2028 for fast, low-cost flight-planning and risk tools."
    },
    L3: {
      tone: "tone-red", badgeColor: "var(--heat-red-dark)",
      badge: "RED / AMBER · RATE WAR",
      title: "3. Flying Services",
      comp: "Entry AC-005 flights start at HK$7,800+ visual / HK$10,800+ thermal (3-crew baseline); CSCEC+Godo and Fame Faith+SF already run site/delivery routes across 165+ AOP holders.",
      part: "Manual pilots, standard visual/thermal inspections, basic point-to-point deliveries.",
      verdict: "Commoditised day-rates — better engaged as insured all-in wet-charter subcontractors."
    },
    L4: {
      tone: "tone-teal", badgeColor: "var(--teal-dark)",
      badge: "OPEN GAP · HIGH FRICTION",
      title: "4. Ground Sites & Building Clearance",
      comp: "CAD permits clear only the sky; urban landlords, wharves, and parks lack integrated ground-to-air sign-off across structural load, parapet wind/downwash, BD/FSD/LandsD, DMC, and AC-016 dock siting.",
      part: "Rooftops, podium structural loads, parapet wind/downwash, BD / FSD / LandsD / DMC approvals, AC-016 dock siting, future landing pads.",
      verdict: "Wide-open civil/structural and statutory engineering gap where hardware makers stall (examined in Chapter 05)."
    },
    L5: {
      tone: "tone-amber", badgeColor: "var(--amber-dark)",
      badge: "OPEN VALUE-ADD GAP",
      title: "5. Engineering & Industry Applications",
      comp: "Peers active on upstream public-works studies (Mannings–SMEDI CE 18/2026 HK$22.1M, AECOM Sandbox X UCA), while contractors and asset owners want timestamped civil engineering outputs rather than raw video.",
      part: "Automated site monitoring (一飛多用), AI slope/defect reports, turnkey complex missions (Cat. C lifting, viaducts), public-works studies.",
      verdict: "Strong gap for engineering-led turnkey workflows examined in Chapter 05."
    },
    L6: {
      tone: "tone-navy", badgeColor: "var(--navy)",
      badge: "CROSS-CUTTING ENABLERS & HURDLES",
      title: "6. Others: Insurance, Privacy, Ethics & Export",
      comp: "Tightening insurance (Cap. 41 ≥15 insurers), PDPO camera privacy (Cap. 486), noise, AI accountability, cross-border data rules, CITF caps, and Malaysia/Oman pacts.",
      part: "Statutory vs. property liability gaps, PDPO privacy, safety accountability, CITF funding, and HK-wrapped ASEAN/Middle East export.",
      verdict: "Drives near-term demand for pre-insurance risk tools and opens a Year 2–3 HK export gateway (Chapters 04–05)."
    }
  };
  var inspCard = document.getElementById("scatter-inspector");
  var inspBadge = document.getElementById("insp-badge");
  var inspTitle = document.getElementById("insp-title");
  var inspComp = document.getElementById("insp-comp");
  var inspPart = document.getElementById("insp-part");
  var inspVerdict = document.getElementById("insp-verdict");
  var scatterNodes = Array.prototype.slice.call(document.querySelectorAll("[data-scatter-layer]"));

  function selectScatterLayer(key) {
    var d = SCATTER_DATA[key];
    if (!d || !inspCard) return;
    scatterNodes.forEach(function(n){
      n.classList.toggle("is-selected", n.getAttribute("data-scatter-layer") === key);
    });
    inspCard.className = "inspector-card " + d.tone;
    inspBadge.style.color = d.badgeColor;
    inspBadge.textContent = d.badge;
    inspTitle.textContent = d.title;
    inspComp.textContent = d.comp;
    inspPart.textContent = d.part;
    inspVerdict.textContent = d.verdict;
  }
  scatterNodes.forEach(function(n){
    var key = n.getAttribute("data-scatter-layer");
    n.addEventListener("click", function(){ selectScatterLayer(key); });
    n.addEventListener("keydown", function(e){
      if (e.key === "Enter" || e.key === " ") {
        e.preventDefault();
        selectScatterLayer(key);
      }
    });
  });

  /* 6. Chapter 04 Unified 8-Model Triage Filter Pills (default: top4) */
  var scoreRows = Array.prototype.slice.call(document.querySelectorAll(".score-row"));
  document.querySelectorAll("[data-score-filter]").forEach(function(btn){
    btn.addEventListener("click", function(){
      var mode = btn.getAttribute("data-score-filter");
      document.querySelectorAll("[data-score-filter]").forEach(function(b){
        var on = b === btn;
        b.classList.toggle("is-active", on);
        b.setAttribute("aria-pressed", on ? "true" : "false");
      });
      scoreRows.forEach(function(r){
        var tier = r.getAttribute("data-tier");
        var hide = (mode === "top4" && tier !== "top4") || (mode === "no" && tier !== "no");
        r.classList.toggle("is-filtered-out", hide);
      });
    });
  });

  /* 8. Chapter 05 Option Tabs + Triage Jump */
  var tabBtns = Array.prototype.slice.call(document.querySelectorAll(".m5-tabs .tab-btn"));
  var tabOrder = ["A","B","C","D"];
  function selectOptionTab(letter) {
    tabBtns.forEach(function(t){
      var on = t.id === "tab-" + letter;
      t.classList.toggle("is-active", on);
      t.setAttribute("aria-selected", on ? "true" : "false");
      t.setAttribute("tabindex", on ? "0" : "-1");
    });
    tabOrder.forEach(function(ltr){
      var p = document.getElementById("panel-" + ltr);
      if (p) p.classList.toggle("tab-inactive", ltr !== letter);
    });
  }
  tabBtns.forEach(function(t, idx){
    t.addEventListener("click", function(){ selectOptionTab(tabOrder[idx]); });
    t.addEventListener("keydown", function(e){
      var nextIdx = null;
      if (e.key === "ArrowRight") nextIdx = (idx + 1) % tabBtns.length;
      else if (e.key === "ArrowLeft") nextIdx = (idx - 1 + tabBtns.length) % tabBtns.length;
      else if (e.key === "Home") nextIdx = 0;
      else if (e.key === "End") nextIdx = tabBtns.length - 1;
      if (nextIdx !== null) {
        e.preventDefault();
        selectOptionTab(tabOrder[nextIdx]);
        tabBtns[nextIdx].focus();
      }
    });
  });

  /* 9. Dual Mode: Present Mode, Contents Map Jump, Scroll-Spy & Reading Progress Bar */
  var slides = Array.prototype.slice.call(document.querySelectorAll("[data-slide]"));
  var curSlide = 0;
  var btnPresent = document.getElementById("btn-present");
  var btnPresentLabel = document.getElementById("btn-present-label");
  var presCounter = document.getElementById("present-counter");
  var presFill = document.getElementById("present-fill");
  var presPrev = document.getElementById("pres-prev");
  var presNext = document.getElementById("pres-next");
  var chapBtns = Array.prototype.slice.call(document.querySelectorAll(".chap-btn"));
  var presJumps = Array.prototype.slice.call(document.querySelectorAll(".pres-jump"));
  var readFill = document.getElementById("read-progress-fill");

  function setChapterActive(chapId) {
    chapBtns.forEach(function(c){
      c.classList.toggle("is-current", c.getAttribute("data-chapter") === String(chapId));
    });
    presJumps.forEach(function(p){
      p.classList.toggle("is-current", p.getAttribute("data-pres-ch") === String(chapId));
    });
  }

  function jumpToChapter(ch) {
    if (document.body.classList.contains("present-mode")) {
      var idx = slides.findIndex(function(s){ return s.getAttribute("data-chapter-id") === String(ch); });
      if (idx >= 0) showSlide(idx);
    } else {
      var target = ch === "0" ? document.getElementById("top") : document.getElementById("ch" + ch);
      if (target) target.scrollIntoView({ behavior: "smooth", block: "start" });
      setChapterActive(ch);
    }
  }

  function showSlide(i) {
    if (!slides.length) return;
    if (typeof closeTip === "function") closeTip(false);
    curSlide = Math.max(0, Math.min(slides.length - 1, i));
    slides.forEach(function(s, idx){
      s.classList.toggle("is-current", idx === curSlide);
    });
    var active = slides[curSlide];
    active.scrollTop = 0;
    var numStr = String(curSlide + 1).padStart(2, "0");
    var totStr = String(slides.length);
    var title = active.getAttribute("data-title") || "";
    presCounter.textContent = numStr + " / " + totStr + " · " + title;
    presFill.style.width = "100%";
    presFill.style.transform = "scaleX(" + ((curSlide + 1) / slides.length) + ")";
    presPrev.disabled = curSlide === 0;
    presNext.disabled = curSlide === slides.length - 1;
    var ch = active.getAttribute("data-chapter-id") || "0";
    setChapterActive(ch);
  }

  function togglePresent(forceState) {
    var on = typeof forceState === "boolean" ? forceState : !document.body.classList.contains("present-mode");
    document.body.classList.toggle("present-mode", on);
    btnPresent.classList.toggle("is-active", on);
    btnPresent.setAttribute("aria-pressed", on ? "true" : "false");
    btnPresentLabel.textContent = on ? "Exit Present" : "Present Mode";
    if (on) {
      showSlide(curSlide);
    } else {
      slides.forEach(function(s){ s.classList.remove("is-current"); });
    }
  }

  btnPresent.addEventListener("click", function(){ togglePresent(); });
  document.getElementById("hero-start-present").addEventListener("click", function(){
    curSlide = 0;
    togglePresent(true);
  });
  document.getElementById("pres-exit").addEventListener("click", function(){ togglePresent(false); });
  presPrev.addEventListener("click", function(){ showSlide(curSlide - 1); });
  presNext.addEventListener("click", function(){ showSlide(curSlide + 1); });

  document.getElementById("btn-map").addEventListener("click", function(){
    if (document.body.classList.contains("present-mode")) showSlide(0);
    else document.getElementById("top").scrollIntoView({ behavior: "smooth", block: "start" });
  });

  chapBtns.forEach(function(btn){
    btn.addEventListener("click", function(){ jumpToChapter(btn.getAttribute("data-chapter")); });
  });
  presJumps.forEach(function(btn){
    btn.addEventListener("click", function(){ jumpToChapter(btn.getAttribute("data-pres-ch")); });
  });
  document.querySelectorAll("[data-jump-chapter]").forEach(function(btn){
    btn.addEventListener("click", function(){ jumpToChapter(btn.getAttribute("data-jump-chapter")); });
  });

  document.querySelectorAll("[data-jump-opt]").forEach(function(btn){
    btn.addEventListener("click", function(){
      var opt = btn.getAttribute("data-jump-opt");
      selectOptionTab(opt);
      var panel = document.getElementById("panel-" + opt);
      if (document.body.classList.contains("present-mode")) {
        var sIdx = slides.indexOf(panel);
        if (sIdx >= 0) showSlide(sIdx);
      } else if (panel) {
        panel.scrollIntoView({ behavior: "smooth", block: "start" });
      }
    });
  });

  /* Explore Mode Scroll-Spy + Reading Progress Bar */
  if ("IntersectionObserver" in window) {
    var chaps = Array.prototype.slice.call(document.querySelectorAll("section[data-ch]"));
    var io = new IntersectionObserver(function(entries){
      if (document.body.classList.contains("present-mode")) return;
      entries.forEach(function(en){
        if (en.isIntersecting) {
          var id = en.target.getAttribute("data-ch");
          if (id && id !== "0") setChapterActive(id);
        }
      });
    }, { rootMargin: "-25% 0px -65% 0px", threshold: 0 });
    chaps.forEach(function(c){ io.observe(c); });
  }

  function updateReadProgress() {
    if (!readFill || document.body.classList.contains("present-mode")) return;
    var docH = document.documentElement.scrollHeight - window.innerHeight;
    var ratio = docH > 0 ? Math.max(0.04, Math.min(1, window.scrollY / docH)) : 1;
    readFill.style.transform = "scaleX(" + ratio + ")";
  }
  window.addEventListener("scroll", updateReadProgress, { passive: true });
  updateReadProgress();

  /* Global Keyboard Navigation */
  document.addEventListener("keydown", function(e){
    var tag = (e.target && e.target.tagName) ? e.target.tagName.toLowerCase() : "";
    var typing = tag === "input" || tag === "textarea" || tag === "select" || (e.target && e.target.isContentEditable);

    if (e.key === "Escape") {
      if (typeof closeTip === "function" && closeTip(true)) {
        e.preventDefault();
        return;
      }
      if (closeOverlay()) {
        e.preventDefault();
        return;
      }
      if (document.body.classList.contains("present-mode")) {
        e.preventDefault();
        togglePresent(false);
        return;
      }
    }

    if (typing || ovRoot.classList.contains("is-open")) return;

    if ((e.key === "p" || e.key === "P") && !e.ctrlKey && !e.metaKey && !e.altKey) {
      e.preventDefault();
      togglePresent();
      return;
    }

    if (document.body.classList.contains("present-mode")) {
      if (e.key === "ArrowRight" || e.key === "PageDown" || e.key === " ") {
        e.preventDefault();
        showSlide(curSlide + 1);
      } else if (e.key === "ArrowLeft" || e.key === "PageUp") {
        e.preventDefault();
        showSlide(curSlide - 1);
      } else if (e.key === "Home") {
        e.preventDefault();
        showSlide(0);
      } else if (e.key === "End") {
        e.preventDefault();
        showSlide(slides.length - 1);
      }
    }
  });

  /* 10. Live Workshop Checklist Persistence (localStorage + Print Mirror + Summary + .txt export) */
  var STORE_KEY = "cdg-lae-hub-16dec2026-room";
  var LEGACY_STORE_KEY = "cdg-lae-hub-15dec2026-room";
  var defState = function(){
    return { statuses: {"1":"", "2":"", "3":""}, picks: [], optD: "", accounts: "", rooms: "", oppE: "", notes: {"1":"", "2":"", "3":""} };
  };
  var state = defState();
  try {
    var saved = localStorage.getItem(STORE_KEY) || localStorage.getItem(LEGACY_STORE_KEY);
    if (saved) {
      var parsed = JSON.parse(saved);
      if (parsed && typeof parsed === "object") {
        state.statuses = Object.assign({"1":"", "2":"", "3":""}, parsed.statuses || {});
        state.picks = Array.isArray(parsed.picks) ? parsed.picks : [];
        state.optD = parsed.optD || "";
        state.accounts = parsed.accounts || "";
        state.rooms = parsed.rooms || "";
        state.oppE = parsed.oppE || "";
        state.notes = Object.assign({"1":"", "2":"", "3":""}, parsed.notes || {});
      }
    }
  } catch (err) {}

  function saveState() {
    try {
      localStorage.setItem(STORE_KEY, JSON.stringify(state));
      var lbl = document.getElementById("save-status");
      if (lbl) lbl.textContent = "Saved locally (" + new Date().toLocaleTimeString([], {hour:"2-digit", minute:"2-digit"}) + ")";
    } catch (err) {}
  }

  function renderChecklist() {
    document.querySelectorAll(".state-btn").forEach(function(b){
      var d = b.getAttribute("data-dec-id"), v = b.getAttribute("data-val");
      b.classList.toggle("is-selected", state.statuses[d] === v);
    });
    document.querySelectorAll(".pick-btn[data-pick]").forEach(function(b){
      var on = state.picks.indexOf(b.getAttribute("data-pick")) >= 0;
      b.classList.toggle("is-selected", on);
      b.setAttribute("aria-pressed", on ? "true" : "false");
    });
    document.querySelectorAll(".pick-btn[data-optd]").forEach(function(b){
      var on = state.optD === b.getAttribute("data-optd");
      b.classList.toggle("is-selected", on);
      b.setAttribute("aria-pressed", on ? "true" : "false");
    });
    var accEl = document.getElementById("warm-accounts");
    if (accEl && accEl.value !== state.accounts) accEl.value = state.accounts || "";
    var roomEl = document.getElementById("mine-rooms");
    if (roomEl && roomEl.value !== state.rooms) roomEl.value = state.rooms || "";
    var oppEl = document.getElementById("mine-oppe");
    if (oppEl && oppEl.value !== state.oppE) oppEl.value = state.oppE || "";
    var accTxt = (state.accounts || "").trim();
    var roomTxt = (state.rooms || "").trim();
    var oppTxt = (state.oppE || "").trim();

    ["1","2","3"].forEach(function(id){
      var ta = document.getElementById("note-" + id);
      if (ta && ta.value !== state.notes[id]) ta.value = state.notes[id] || "";
      var st = state.statuses[id] || "Pending";
      var nt = (state.notes[id] || "").trim() || "—";
      var m = document.getElementById("mirror-" + id);
      if (m) {
        if (id === "2") {
          var pk = state.picks.length ? state.picks.map(function(x){ return "Case Study " + x; }).join(", ") : "None";
          var od = state.optD || "Unset";
          m.textContent = "Status: " + st + " · Case Studies: " + pk + " · Case Study D Yr-1 Calls: " + od + " · Doors: " + (accTxt || "—") + " · Rooms: " + (roomTxt || "—") + " · Opp E: " + (oppTxt || "—") + "\nNotes: " + nt;
        } else {
          m.textContent = "Status: " + st + "\nNotes: " + nt;
        }
      }
      var ss = document.getElementById("sum-s" + id);
      var sn = document.getElementById("sum-n" + id);
      if (ss) ss.textContent = st;
      if (sn) sn.textContent = nt === "—" ? "No room notes entered yet." : nt;
    });
    var sp2 = document.getElementById("sum-p2");
    if (sp2) {
      var pText = state.picks.length ? state.picks.map(function(x){ return "Case Study " + x; }).join(" + ") : "None selected";
      sp2.textContent = "Case Studies: " + pText + " · Case Study D Yr-1 Calls: " + (state.optD || "Unset");
    }
    var smine = document.getElementById("sum-mine");
    if (smine) {
      var mineParts = [];
      if (accTxt) mineParts.push("Doors: " + accTxt);
      if (roomTxt) mineParts.push("Rooms: " + roomTxt);
      if (oppTxt) mineParts.push("Opp E: " + oppTxt);
      smine.textContent = mineParts.join(" · ");
    }
    var liveWrap = document.getElementById("live-summary-wrap");
    if (liveWrap) {
      var hasAny = Boolean(
        state.statuses["1"] || state.statuses["2"] || state.statuses["3"] ||
        state.picks.length || state.optD || accTxt || roomTxt || oppTxt ||
        (state.notes["1"] || "").trim() || (state.notes["2"] || "").trim() || (state.notes["3"] || "").trim()
      );
      liveWrap.classList.toggle("is-empty-summary", !hasAny);
    }
  }

  document.querySelectorAll(".state-btn").forEach(function(b){
    b.addEventListener("click", function(){
      var d = b.getAttribute("data-dec-id"), v = b.getAttribute("data-val");
      state.statuses[d] = state.statuses[d] === v ? "" : v;
      renderChecklist();
      saveState();
    });
  });

  document.querySelectorAll(".pick-btn[data-pick]").forEach(function(b){
    b.addEventListener("click", function(){
      var p = b.getAttribute("data-pick");
      var idx = state.picks.indexOf(p);
      if (idx >= 0) state.picks.splice(idx, 1);
      else state.picks.push(p);
      state.picks.sort();
      renderChecklist();
      saveState();
    });
  });

  document.querySelectorAll(".pick-btn[data-optd]").forEach(function(b){
    b.addEventListener("click", function(){
      var v = b.getAttribute("data-optd");
      state.optD = state.optD === v ? "" : v;
      renderChecklist();
      saveState();
    });
  });

  var warmAccInput = document.getElementById("warm-accounts");
  if (warmAccInput) {
    warmAccInput.addEventListener("input", function(){
      state.accounts = warmAccInput.value;
      renderChecklist();
      saveState();
    });
  }
  var mineRoomsInput = document.getElementById("mine-rooms");
  if (mineRoomsInput) {
    mineRoomsInput.addEventListener("input", function(){
      state.rooms = mineRoomsInput.value;
      renderChecklist();
      saveState();
    });
  }
  var mineOppeInput = document.getElementById("mine-oppe");
  if (mineOppeInput) {
    mineOppeInput.addEventListener("input", function(){
      state.oppE = mineOppeInput.value;
      renderChecklist();
      saveState();
    });
  }

  ["1","2","3"].forEach(function(id){
    var ta = document.getElementById("note-" + id);
    if (ta) {
      ta.addEventListener("input", function(){
        state.notes[id] = ta.value;
        renderChecklist();
        saveState();
      });
    }
  });

  function exportSummaryTxt() {
    var lines = [
      "CDG International Limited (Hong Kong)",
      "Hong Kong Low-Altitude Economy Strategic Workshop — Decisions Record (16 December 2026)",
      "Date Exported: " + new Date().toLocaleString(),
      "------------------------------------------------------------------------",
      "",
      "1. Confirm Strategic Frame & Four Red Lines",
      "   Status: " + (state.statuses["1"] || "Pending"),
      "   Notes: " + ((state.notes["1"] || "").trim() || "None"),
      "",
      "2. Select Q1 2027 Market-Opening Priorities",
      "   Status: " + (state.statuses["2"] || "Pending"),
      "   Q1 2027 Case Study Angles: " + (state.picks.length ? state.picks.map(function(x){ return "Case Study " + x; }).join(", ") : "None selected"),
      "   Case Study D Year-1 Low-Burn Export Calls: " + (state.optD || "Unset"),
      "   Warm Buyer / Landlord / Insurer Doors: " + ((state.accounts || "").trim() || "None"),
      "   Priority Industry Rooms & Contacts: " + ((state.rooms || "").trim() || "None"),
      "   Opportunity E Ideas Raised in Room: " + ((state.oppE || "").trim() || "None"),
      "   Notes: " + ((state.notes["2"] || "").trim() || "None"),
      "",
      "3. Lock Senior Time Cap & Partner Action Owners",
      "   Status: " + (state.statuses["3"] || "Pending"),
      "   Notes: " + ((state.notes["3"] || "").trim() || "None"),
      "",
      "------------------------------------------------------------------------",
      "Internal — For Leadership Discussion Only"
    ];
    var blob = new Blob([lines.join("\n")], { type: "text/plain;charset=utf-8" });
    var url = URL.createObjectURL(blob);
    var a = document.createElement("a");
    a.href = url;
    a.download = "CDG_LAE_Workshop_Decisions_16Dec2026.txt";
    document.body.appendChild(a);
    a.click();
    a.remove();
    setTimeout(function(){ URL.revokeObjectURL(url); }, 1000);
  }

  document.getElementById("btn-export-notes").addEventListener("click", exportSummaryTxt);
  document.getElementById("close-export-btn").addEventListener("click", exportSummaryTxt);

  document.getElementById("btn-reset-notes").addEventListener("click", function(){
    if (!window.confirm("Reset all recorded workshop decisions, case-study picks, and notes?")) return;
    state = defState();
    try { localStorage.removeItem(STORE_KEY); localStorage.removeItem(LEGACY_STORE_KEY); } catch (err) {}
    renderChecklist();
    var lbl = document.getElementById("save-status");
    if (lbl) lbl.textContent = "Checklist reset";
  });

  /* 10. Accessible Inline Hover / Click Dictionary (TERM_TIPS + #tip-pop) */
  var tipPop = document.getElementById("tip-pop");
  var tipGrp = document.getElementById("tip-pop-grp");
  var tipTitle = document.getElementById("tip-pop-title");
  var tipBody = document.getElementById("tip-pop-body");
  var tipCloseBtn = document.getElementById("tip-pop-close");
  var activeTipEl = null;
  var tipPinned = false;
  var tipLeaveTimer = null;

  function clearTipTimer() {
    if (tipLeaveTimer) {
      clearTimeout(tipLeaveTimer);
      tipLeaveTimer = null;
    }
  }

  function positionTip(el) {
    if (!tipPop || !el || tipPop.hidden) return;
    var r = el.getBoundingClientRect();
    var vw = window.innerWidth || document.documentElement.clientWidth || 1024;
    var vh = window.innerHeight || document.documentElement.clientHeight || 768;
    tipPop.style.visibility = "hidden";
    tipPop.hidden = false;
    var pw = tipPop.offsetWidth || 300;
    var ph = tipPop.offsetHeight || 96;
    var left = Math.max(12, Math.min(r.left, vw - pw - 12));
    var top = r.bottom + 8;
    if (top + ph > vh - 12 && r.top - ph - 8 >= 12) {
      top = r.top - ph - 8;
    } else if (top + ph > vh - 12) {
      top = Math.max(12, vh - ph - 12);
    }
    tipPop.style.left = Math.round(left) + "px";
    tipPop.style.top = Math.round(top) + "px";
    tipPop.style.visibility = "";
  }

  function openTip(el, pin) {
    if (!tipPop || !el) return;
    var key = el.getAttribute("data-tip");
    var entry = TERM_TIPS[key];
    if (!entry) return;
    clearTipTimer();
    if (activeTipEl && activeTipEl !== el) activeTipEl.classList.remove("is-pinned");
    activeTipEl = el;
    tipPinned = !!pin;
    tipGrp.textContent = entry.g;
    tipTitle.textContent = entry.t;
    tipBody.textContent = entry.d;
    tipPop.classList.toggle("is-pinned", tipPinned);
    el.classList.toggle("is-pinned", tipPinned);
    tipPop.hidden = false;
    positionTip(el);
  }

  function closeTip(restoreFocus) {
    clearTipTimer();
    var prev = activeTipEl;
    var wasOpen = !!(tipPop && !tipPop.hidden);
    if (activeTipEl) activeTipEl.classList.remove("is-pinned");
    activeTipEl = null;
    tipPinned = false;
    if (tipPop) {
      tipPop.hidden = true;
      tipPop.classList.remove("is-pinned");
    }
    if (restoreFocus && wasOpen && prev && typeof prev.focus === "function") {
      prev.focus();
    }
    return wasOpen;
  }

  function scheduleTipHide() {
    clearTipTimer();
    if (tipPinned) return;
    tipLeaveTimer = setTimeout(function(){
      if (!tipPinned) closeTip(false);
    }, 120);
  }

  if (tipPop) {
    document.addEventListener("mouseover", function(e){
      var el = e.target && e.target.closest ? e.target.closest(".tip[data-tip]") : null;
      if (el) {
        clearTipTimer();
        if (!tipPinned) openTip(el, false);
        return;
      }
      if (e.target && e.target.closest && e.target.closest("#tip-pop")) {
        clearTipTimer();
      }
    });
    document.addEventListener("mouseout", function(e){
      if (tipPinned) return;
      var fromTip = e.target && e.target.closest ? e.target.closest(".tip[data-tip], #tip-pop") : null;
      var toTip = e.relatedTarget && e.relatedTarget.closest ? e.relatedTarget.closest(".tip[data-tip], #tip-pop") : null;
      if (fromTip && !toTip) scheduleTipHide();
    });
    document.addEventListener("focusin", function(e){
      var el = e.target && e.target.closest ? e.target.closest(".tip[data-tip]") : null;
      if (el && !tipPinned) openTip(el, false);
    });
    document.addEventListener("focusout", function(e){
      if (tipPinned) return;
      var fromTip = e.target && e.target.closest ? e.target.closest(".tip[data-tip]") : null;
      if (!fromTip) return;
      setTimeout(function(){
        var ae = document.activeElement;
        if (!tipPinned && (!ae || !ae.closest || !ae.closest("#tip-pop, .tip[data-tip]"))) {
          closeTip(false);
        }
      }, 60);
    });
    document.addEventListener("click", function(e){
      var el = e.target && e.target.closest ? e.target.closest(".tip[data-tip]") : null;
      if (el) {
        e.preventDefault();
        e.stopPropagation();
        if (tipPinned && activeTipEl === el) closeTip(false);
        else openTip(el, true);
        return;
      }
      if (e.target && e.target.closest && e.target.closest("#tip-pop")) return;
      if (activeTipEl) closeTip(false);
    });
    document.addEventListener("keydown", function(e){
      var el = e.target && e.target.closest ? e.target.closest(".tip[data-tip]") : null;
      if (!el) return;
      if (e.key === "Enter" || e.key === " ") {
        e.preventDefault();
        if (tipPinned && activeTipEl === el) closeTip(false);
        else openTip(el, true);
      }
    });
    if (tipCloseBtn) {
      tipCloseBtn.addEventListener("click", function(e){
        e.stopPropagation();
        closeTip(true);
      });
    }
    window.addEventListener("scroll", function(){
      if (!activeTipEl || tipPop.hidden) return;
      if (tipPinned) positionTip(activeTipEl);
      else closeTip(false);
    }, { capture: true, passive: true });
    window.addEventListener("resize", function(){
      if (activeTipEl && !tipPop.hidden) positionTip(activeTipEl);
    });
  }

  renderChecklist();
})();
