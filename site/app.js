(function () {
  const CITIES = [["mumbai", "Mumbai"], ["vadodara", "Vadodara"], ["jaipur", "Jaipur"], ["delhi", "Delhi"], ["agra", "Agra"]];
  const CRAVINGS = [
    ["Pav bhaji", ["pav bhaji", "bhaji"]], ["Vada pav", ["vada pav", "wada pav"]], ["Chaat", ["chaat", "pani puri", "bhel", "golgappa", "dahi bhalle", "samosa"]],
    ["Kachori", ["kachori"]], ["Dosa & idli", ["dosa", "idli", "south indian", "medu"]], ["Thali", ["thali"]],
    ["Chole", ["chole", "kulche", "bhature"]], ["Dal baati", ["baati"]], ["Sev usal", ["usal"]], ["Dabeli", ["dabeli"]],
    ["Farsan", ["gathiya", "bhajiya", "dhokla", "khaman", "handvo", "farsan", "pattice", "fafda", "papdi"]],
    ["Sweets", ["sweet", "halwa", "kulfi", "ice cream", "jalebi", "ghevar", "mithai", "petha", "lassi", "rabri", "gajak", "feeni"]],
    ["Chai & coffee", ["chai", "tea", "coffee", "matcha"]], ["Breakfast", ["breakfast", "poha"]], ["Pizza", ["pizza"]],
    ["Punjabi", ["punjabi", "dhaba", "paratha", "makki"]], ["Sights", ["__sight__"]]
  ];
  const CITY_IMG = { mumbai: "city-mumbai", vadodara: "city-vadodara", jaipur: "city-jaipur", delhi: "city-delhi", agra: "city-agra" };
  const SIGHT_IMG = { "amer fort": "amer-fort", "city palace": "city-palace", "hawa mahal": "city-jaipur", "jal mahal": "jal-mahal",
    "albert hall museum": "albert-hall-museum", "jantar mantar": "jantar-mantar", "nahargarh fort": "nahargarh-fort", "patrika gate": "patrika-gate",
    "panna meena ka kund": "panna-meena-ka-kund", "galtaji temple": "galtaji-temple", "red fort": "city-delhi", "humayun's tomb": "humayuns-tomb",
    "qutub minar": "qutub-minar", "taj mahal": "city-agra", "lotus temple": "lotus-temple", "gateway of india": "city-mumbai", "marine drive": "marine-drive",
    "chhatrapati shivaji maharaj terminus": "csmt" };
  const DISH_IMG = { "Pav bhaji": "dish-pav-bhaji", "Vada pav": "dish-vada-pav", "Dabeli": "dish-dabeli", "Sev usal": "dish-sev-usal",
    "Kachori": "dish-kachori", "Dal baati": "dish-dal-baati", "Chole": "dish-chole", "Dosa & idli": "dish-dosa", "Chaat": "dish-chaat",
    "Thali": "dish-thali", "Pizza": "dish-pizza", "Farsan": "dish-farsan", "Sweets": "dish-sweets", "Chai & coffee": "dish-chai",
    "Breakfast": "dish-breakfast", "Punjabi": "dish-punjabi" };
  const DISH_ORDER = ["Pav bhaji", "Vada pav", "Dabeli", "Sev usal", "Kachori", "Dal baati", "Chole", "Dosa & idli", "Chaat", "Thali", "Pizza", "Farsan", "Sweets", "Chai & coffee", "Breakfast", "Punjabi"];
  const DISH_NAME = { "dish-sev-usal": "misal pav, a close cousin" };
  /* Returns {src, own}: own = a photo of this very place; otherwise an example of its dish or city. */
  function photoFor(p) {
    const own = SIGHT_IMG[p.n.toLowerCase()];
    if (own) return { src: "img/" + own + ".jpg", own: true };
    if (p.t === "food" || p.t === "cafe") {
      for (const label of DISH_ORDER) { const words = CRAVINGS.find((c) => c[0] === label)[1]; if (craveHit(p, words)) return { src: "img/" + DISH_IMG[label] + ".jpg", dish: label }; }
    }
    return { init: true };
  }
  const TYPE_LABEL = { food: "Restaurant", cafe: "Cafe", sight: "Sight", experience: "Experience", shopping: "Shopping" };
  const GENERIC = new Set(["food", "restaurant", "cafe", "sight", "shopping"]);
  function letterOf(p) { return (p.n.replace(/^(shree|shri|the|cafe|hotel)\s+/i, "").match(/[A-Za-z0-9]/) || ["?"])[0].toUpperCase(); }
  /* Reel details (OpenSpec change reel-details): things to try, tips, price, hours. */
  const txt = (v) => (typeof v === "string" && v.trim()) ? v.trim() : null;
  const tries = (p) => ((p.d && Array.isArray(p.d.try)) ? p.d.try : []).map(txt).filter(Boolean);
  function tryLine(p, n) { const t = tries(p).slice(0, n); return t.length ? el("span", "try", "Try: " + t.join(" · ")) : null; }
  /* What a place is known for, never a bare "food". */
  function subtitle(p) {
    const k = (p.k || []).filter((x) => !GENERIC.has(String(x).trim().toLowerCase()));
    if (k.length) return k.join(" · ");
    if (p.sug && p.sug.r) return p.sug.r;
    const n = (p.p || []).length;
    return (n && !tries(p).length) ? `${TYPE_LABEL[p.t] || "Place"} · see the reel for what to order` : (TYPE_LABEL[p.t] || "Place");
  }
  /* A photo box: the place's own photo, an example dish photo (labelled), or a coloured initial tile. */
  function visual(p, cls, withCap) {
    const ph = photoFor(p);
    const box = el("div", cls + (ph.init ? " init" : ""));
    if (ph.init) { let h = 0; for (const ch of p.n) h = (h * 31 + ch.charCodeAt(0)) >>> 0; box.dataset.tone = String(h % 6); box.append(el("b", null, letterOf(p))); box.setAttribute("aria-hidden", "true"); return box; }
    box.append(img(ph.src, ph.own ? p.n : ""));
    if (withCap && !ph.own) box.append(el(withCap === "fig" ? "figcaption" : "span", "cap", `Example: ${DISH_NAME[ph.src.slice(4, -4)] || ph.dish.toLowerCase()}`));
    return box;
  }
  function img(src, alt) { const i = document.createElement("img"); i.src = src; i.alt = alt || ""; i.loading = "lazy"; i.decoding = "async"; i.onerror = () => { i.remove(); }; return i; }
  const HEART = "M12 20.5s-7.5-4.6-9.3-9.2C1.4 8 3.4 4.5 6.9 4.5c2 0 3.5 1.1 4.1 2.5.6-1.4 2.1-2.5 4.1-2.5 3.5 0 5.5 3.5 4.2 6.8-1.8 4.6-9.3 9.2-9.3 9.2z";
  const FACE = ["#1565c0", "#0d7a55", "#c2346a", "#a8431d", "#6a4fb3", "#00796b", "#b26a00", "#455a64"];
  const $ = (id) => document.getElementById(id);
  const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; };
  const safe = (u) => (typeof u === "string" && u.startsWith("https://")) ? u : null;
  const ls = { get(k, d) { try { const v = localStorage.getItem(k); return v ? JSON.parse(v) : d; } catch (e) { return d; } }, set(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) {} } };
  const reduce = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  let all = [], city = "mumbai", mode = "explore", crave = null, query = "", kind = "all", limit = 24;
  let votes = new Map(), myVotes = new Set(), myId = null, canVote = false, db = null, userApi = null, names = {}, writing = Promise.resolve();
  let skips = ls.get("skips", {});

  const inCity = () => all.filter((p) => p.city.toLowerCase() === city);
  const cityName = () => (CITIES.find((c) => c[0] === city) || CITIES[0])[1];
  const count = (p) => (votes.get(p.id) || new Set()).size;
  const hay = (p) => [p.n, p.a, ...(p.k || []), ...tries(p), p.sug && p.sug.r].filter(Boolean).join(" ").toLowerCase();
  const craveHit = (p, words) => words[0] === "__sight__" ? (p.t === "sight" || p.t === "experience") : words.some((w) => hay(p).includes(w));

  function toast(m) { const t = $("toast"); t.textContent = m; t.hidden = false; clearTimeout(toast.t); toast.t = setTimeout(() => { t.hidden = true; }, 2400); }
  function heartSvg() { const ns = "http://www.w3.org/2000/svg"; const s = document.createElementNS(ns, "svg"); s.setAttribute("viewBox", "0 0 24 24"); s.setAttribute("aria-hidden", "true"); const p = document.createElementNS(ns, "path"); p.setAttribute("d", HEART); s.append(p); return s; }
  function initials(id) { const n = id === myId ? "You" : (names[id] || ""); const parts = n.trim().split(/\s+/).filter(Boolean); return parts.length ? (parts[0][0] + (parts[1] ? parts[1][0] : "")).toUpperCase() : "?"; }
  function faceColor(id) { let h = 0; for (const ch of id) h = (h * 31 + ch.charCodeAt(0)) >>> 0; return FACE[h % FACE.length]; }
  function nameOf(id) { return id === myId ? "you" : (names[id] || "someone"); }
  function whoLine(ids) {
    const l = [...ids].map(nameOf); if (!l.length) return "";
    const s = l.length > 3 ? `${l.slice(0, 3).join(", ")} and ${l.length - 3} more` : l.join(", ").replace(/, ([^,]*)$/, " and $1");
    return `${s} ${l.length === 1 && l[0] !== "you" ? "wants" : "want"} to go`;
  }

  /* ---------- cities and modes ---------- */
  function buildCards() {
    const nav = $("cards"); nav.textContent = "";
    for (const [slug, name] of CITIES) {
      const n = all.filter((p) => p.city === name).length;
      const b = el("button", "pill"); b.type = "button"; b.dataset.c = slug;
      const pi = img("img/" + CITY_IMG[slug] + ".jpg", ""); pi.loading = "eager"; b.append(pi, el("span", "tick", "✓"));
      b.append(el("span", "nm", name), el("span", "ct", n ? String(n) : "soon"));
      b.setAttribute("aria-label", `${name}, ${n ? n + " places" : "places coming soon"}`);
      b.addEventListener("click", () => { location.hash = slug; });
      nav.append(b);
    }
  }
  function route() {
    const h = location.hash.slice(1).toLowerCase();
    const [c, m] = h.split("-");
    if (CITIES.some((x) => x[0] === c)) city = c;
    if (["explore", "quick", "picks"].includes(m)) mode = m;
    document.body.dataset.city = city;
    const nav = $("cards");
    for (const b of nav.children) {
      b.setAttribute("aria-current", String(b.dataset.c === city));
      if (b.dataset.c === city) { const l = b.offsetLeft - nav.offsetLeft, r = l + b.offsetWidth; if (l < nav.scrollLeft || r > nav.scrollLeft + nav.clientWidth) nav.scrollTo({ left: Math.max(0, l - 16), behavior: reduce ? "auto" : "smooth" }); }
    }
    crave = null; query = ""; $("q").value = ""; limit = 24;
    setMode(mode, false); renderAll();
  }
  function setMode(m, push) {
    mode = m;
    for (const [id, key] of [["t-explore", "explore"], ["t-quick", "quick"], ["t-picks", "picks"]]) {
      $(id).setAttribute("aria-selected", String(key === m)); $(id).tabIndex = key === m ? 0 : -1;
      $("p-" + key).hidden = key !== m;
    }
    if (push) { history.replaceState(null, "", "#" + city + (m === "explore" ? "" : "-" + m)); if (window.innerWidth < 700) { const t = $("p-" + m); window.scrollTo({ top: Math.max(0, t.getBoundingClientRect().top + window.scrollY - 70), behavior: reduce ? "auto" : "smooth" }); } }
    renderAll();
  }

  /* ---------- explore ---------- */
  function buildChips(list) {
    const box = $("chips"); box.textContent = "";
    const found = CRAVINGS.map(([label, words]) => [label, words, list.filter((p) => craveHit(p, words)).length]).filter((x) => x[2] >= 2);
    $("crave").hidden = !found.length;
    for (const [label, words, n] of found) {
      const b = el("button", "chip"); b.type = "button";
      const ci = DISH_IMG[label] ? "img/" + DISH_IMG[label] + ".jpg" : (label === "Sights" ? "img/" + CITY_IMG[city] + ".jpg" : null);
      if (ci) b.append(img(ci, "")); else b.classList.add("noimg");
      b.append(document.createTextNode(label), el("span", "n", String(n)));
      b.setAttribute("aria-pressed", String(crave === label));
      b.addEventListener("click", () => { crave = crave === label ? null : label; limit = 24; renderExplore(); });
      box.append(b);
    }
  }
  function heartBtn(p, cls) {
    const b = el("button", cls || "heart"); b.type = "button";
    const mine = myVotes.has(p.id), n = count(p);
    b.setAttribute("aria-pressed", String(mine));
    b.setAttribute("aria-label", `${mine ? "Remove from" : "Add to"} my picks: ${p.n}. ${n} ${n === 1 ? "heart" : "hearts"}.`);
    if (cls === "big love") { b.append(heartSvg(), document.createTextNode(mine ? "I'd go ✓" : "I'd go")); }
    else { b.append(heartSvg(), el("span", "c", n ? String(n) : "")); }
    if (!canVote) b.title = "Sign in to vote";
    b.addEventListener("click", () => { toggle(p.id); if (!reduce) { b.classList.remove("pop"); void b.offsetWidth; b.classList.add("pop"); } });
    return b;
  }
  function placeRow(p) {
    const li = el("li", "place");
    const o = el("button", "open"); o.type = "button";
    o.append(visual(p, "ph", "span"));
    const body = el("div", "body");
    const sub = subtitle(p);
    body.append(el("span", "pn", p.n), el("span", "pk", sub));
    const tl = tryLine(p, 2); if (tl) body.append(tl);
    const meta = el("span", "meta");
    if (p.a) meta.append(el("span", "tag area", p.a));
    if (p.sug && !(p.p && p.p.length)) meta.append(sugTag(p));
    else if (p.p && p.p.length > 1) meta.append(el("span", "tag", `${p.p.length} reels`));
    if (meta.childNodes.length) body.append(meta);
    o.append(body);
    o.setAttribute("aria-label", `${p.n}. ${sub}${tl ? ". " + tl.textContent : ""}${p.a ? ". " + p.a : ""}. Open details.`);
    o.addEventListener("click", () => openSheet(p));
    li.append(o, heartBtn(p));
    return li;
  }
  function renderExplore() {
    const list = inCity();
    buildChips(list);
    let shown = list.filter((p) => (kind === "all" || p.t === kind) && (!crave || craveHit(p, CRAVINGS.find((c) => c[0] === crave)[1])) && (!query || query.split(/\s+/).every((w) => hay(p).includes(w))));
    shown.sort((a, b) => (count(b) - count(a)) || ((b.p || []).length - (a.p || []).length) || a.n.localeCompare(b.n));
    const g = $("grid"); g.textContent = "";
    for (const p of shown.slice(0, limit)) g.append(placeRow(p));
    if (shown.length > limit) {
      const li = el("li", "full");
      const m = el("button", "more", `Show ${Math.min(24, shown.length - limit)} more of ${shown.length - limit}`); m.type = "button";
      m.addEventListener("click", () => { limit += 24; renderExplore(); });
      li.append(m); g.append(li);
    }
    $("empty").hidden = shown.length > 0;
    $("empty").textContent = list.length ? "Nothing matches. Clear the search or pick another craving." : "Nothing here yet.";
  }

  /* ---------- quick pick ---------- */
  function deckList() { const s = new Set(skips[city] || []); return inCity().filter((p) => !myVotes.has(p.id) && !s.has(p.id)); }
  function renderQuick() {
    $("quickTitle").textContent = `Quick Pick`;
    const list = inCity(), deck = deckList(), done = list.length - deck.length;
    $("bar").style.width = list.length ? `${Math.round(done / list.length * 100)}%` : "0";
    const d = $("deck"); d.textContent = "";
    const btns = [$("qNo"), $("qYes"), $("qInfo")];
    if (!deck.length) {
      const c = el("div", "qcard done");
      c.append(el("h3", null, list.length ? "That's everything!" : "Nothing to pick yet"),
        el("p", null, list.length ? `You've been through all ${list.length} places in ${cityName()}. See what everyone chose in Our Picks.` : "Places for this city are on the way."));
      if (list.length) {
        const r = el("button", "big line", "Start over"); r.type = "button";
        r.addEventListener("click", () => { skips[city] = []; ls.set("skips", skips); renderQuick(); });
        const go = el("button", "big fill", "See Our Picks"); go.type = "button"; go.addEventListener("click", () => setMode("picks", true));
        const row = el("div", "row"); row.append(go, r); c.append(row);
      }
      d.append(c); btns.forEach((b) => { b.disabled = true; });
      $("qHint").textContent = ""; return;
    }
    btns.forEach((b) => { b.disabled = false; });
    if (deck[1]) d.append(qCard(deck[1], true));
    const card = qCard(deck[0], false); d.append(card); drag(card, deck[0]);
    $("qHint").textContent = `${deck.length} left in ${cityName()}${canVote ? "" : " · sign in to vote"}`;
  }
  function qCard(p, back) {
    const c = el("article", "qcard" + (back ? " back" : ""));
    if (!back) c.setAttribute("aria-label", p.n);
    const v = visual(p, "ph", "span"); c.append(v);
    const qb = el("div", "qb");
    qb.append(el("h3", null, p.n));
    const meta = el("div", "meta");
    if (p.a) meta.append(el("span", "tag area", p.a));
    meta.append((p.p && p.p.length) ? el("span", "tag", `${p.p.length} reel${p.p.length > 1 ? "s" : ""}`) : sugTag(p));
    qb.append(meta);
    const k = (p.k || []).filter((x) => !GENERIC.has(String(x).trim().toLowerCase()));
    if (k.length) { const ul = el("ul", "kn"); for (const x of k.slice(0, 4)) ul.append(el("li", null, x)); qb.append(ul); }
    else qb.append(el("p", "pk", subtitle(p)));
    const qt = tryLine(p, 3); if (qt) qb.append(qt);
    const who = whoLine(votes.get(p.id) || new Set()); if (who) qb.append(el("p", "going", "♥ " + who));
    c.append(qb, el("span", "stamp yes", "I'D GO"), el("span", "stamp no", "SKIP"));
    return c;
  }
  function decide(yes) {
    const deck = deckList(); if (!deck.length) return;
    const p = deck[0], card = $("deck").lastElementChild;
    if (yes && !canVote) { toast("Sign in to vote"); signIn(); return; }
    const finish = () => {
      if (yes) { toggle(p.id); toast(`Added ${p.n}`); }
      else { skips[city] = [...(skips[city] || []), p.id]; ls.set("skips", skips); renderQuick(); }
    };
    if (reduce || !card) return finish();
    card.style.transition = "transform .28s ease-in, opacity .28s";
    card.style.transform = `translateX(${yes ? 520 : -520}px) rotate(${yes ? 18 : -18}deg)`; card.style.opacity = "0";
    setTimeout(finish, 260);
  }
  function drag(card, p) {
    let x0 = null, dx = 0;
    const yes = card.querySelector(".stamp.yes"), no = card.querySelector(".stamp.no");
    card.addEventListener("pointerdown", (e) => { x0 = e.clientX; dx = 0; card.setPointerCapture(e.pointerId); card.style.transition = "none"; });
    card.addEventListener("pointermove", (e) => {
      if (x0 === null) return; dx = e.clientX - x0;
      card.style.transform = `translateX(${dx}px) rotate(${dx / 18}deg)`;
      yes.style.opacity = Math.max(0, Math.min(1, dx / 90)); no.style.opacity = Math.max(0, Math.min(1, -dx / 90));
    });
    const end = () => {
      if (x0 === null) return; x0 = null;
      if (dx > 100) decide(true); else if (dx < -100) decide(false);
      else { card.style.transition = "transform .2s"; card.style.transform = ""; yes.style.opacity = 0; no.style.opacity = 0; if (Math.abs(dx) < 6) openSheet(p); }
    };
    card.addEventListener("pointerup", end); card.addEventListener("pointercancel", end);
  }

  /* ---------- our picks ---------- */
  function renderPicks() {
    $("picksTitle").textContent = `Our Picks`;
    const mine = $("mineOnly").checked;
    const list = inCity().filter((p) => mine ? myVotes.has(p.id) : count(p) > 0).sort((a, b) => count(b) - count(a) || a.n.localeCompare(b.n));
    const ol = $("lead"); ol.textContent = "";
    list.forEach((p, i) => {
      const li = el("li");
      li.append(el("span", "rank", String(i + 1)), visual(p, "ph thumb"));
      const o = el("button", "open"); o.type = "button"; o.append(el("span", "pn", p.n));
      const ids = [...(votes.get(p.id) || [])];
      o.append(el("span", "pk", whoLine(new Set(ids)) || "No hearts yet"));
      o.addEventListener("click", () => openSheet(p));
      const faces = el("div", "faces"); faces.setAttribute("aria-hidden", "true");
      for (const id of ids.slice(0, 5)) { const f = el("span", "face", initials(id)); f.style.background = faceColor(id); faces.append(f); }
      const right = el("div", "right");
      right.append(faces, heartBtn(p, "heart inline"));
      li.append(o, right);
      ol.append(li);
    });
    $("leadEmpty").hidden = list.length > 0;
    $("leadEmpty").textContent = mine ? "You haven't picked anything here yet. Try Quick Pick." : "No hearts yet. Be the first: try Quick Pick.";
  }

  /* ---------- sheet ---------- */
  function openSheet(p) {
    const box = $("sheetIn"); box.textContent = "";
    const x = el("button", "close", "×"); x.type = "button"; x.setAttribute("aria-label", "Close"); x.addEventListener("click", () => $("sheet").close());
    const fig = visual(p, "hero", "fig"); box.append(fig, x);
    const h = el("h2", null, p.n); h.id = "sName"; box.append(h);
    const row = el("div", "row"); row.append(el("span", "tag", TYPE_LABEL[p.t] || p.t));
    if (p.a) row.append(el("span", "tag area", p.a));
    if (p.sug && !(p.p && p.p.length)) row.append(sugTag(p));
    box.append(row);
    const kk = (p.k || []).filter((x) => !GENERIC.has(String(x).trim().toLowerCase()));
    if (kk.length) { const ul = el("ul", "kn"); for (const k of kk) ul.append(el("li", null, k)); box.append(ul); }
    if (p.sug && p.sug.r) box.append(el("p", null, p.sug.r));
    const d0 = p.d || {}, tips = (Array.isArray(d0.tips) ? d0.tips : []).map(txt).filter(Boolean);
    const facts = [["Try", tries(p).join(" · ")], ...tips.map((t) => ["Tip", t]), ["Price", txt(d0.price)], ["Hours", txt(d0.hours)]].filter((f) => f[1]);
    if (facts.length) {
      const g = el("section", "gtk"); g.setAttribute("aria-labelledby", "gtkH");
      const gh = el("p", "section-h", "Good to know"); gh.id = "gtkH"; g.append(gh);
      const dl = el("dl"); for (const [k, v] of facts) dl.append(el("dt", null, k), el("dd", null, v)); g.append(dl);
      g.append(el("p", "gtk-note", "From a reel. Prices and hours may have changed."));
      box.append(g);
    }
    const who = whoLine(votes.get(p.id) || new Set()); if (who) box.append(el("p", "going", "♥ " + who));
    const acts = el("div", "row");
    acts.append(heartBtn(p, "big love"));
    if (p.g) { const a = el("a", "big fill", "Open in Maps"); a.href = "https://www.google.com/maps/search/?api=1&query=" + encodeURIComponent(p.n + ", " + p.city) + "&query_place_id=" + encodeURIComponent(p.g); a.target = "_blank"; a.rel = "noopener"; acts.append(a); }
    box.append(acts);
    const reels = (p.p || []).filter((r) => safe(r.u));
    if (reels.length) {
      box.append(el("p", "section-h", `Saved from ${reels.length} reel${reels.length > 1 ? "s" : ""}`));
      const ul = el("ul", "links"); for (const r of reels) { const a = el("a", null, r.c ? "@" + r.c : "Instagram post"); a.href = r.u; a.target = "_blank"; a.rel = "noopener"; const li = el("li"); li.append(a); ul.append(li); } box.append(ul);
    }
    const src = ((p.sug && p.sug.s) || []).filter(safe);
    if (src.length) {
      box.append(el("p", "section-h", recBy(p) ? `${recBy(p)}'s link` : "Suggested by"));
      const ul = el("ul", "links"); for (const u of src) { const a = el("a", null, new URL(u).hostname.replace(/^www\./, "")); a.href = u; a.target = "_blank"; a.rel = "noopener"; const li = el("li"); li.append(a); ul.append(li); } box.append(ul);
    }
    const d = $("sheet"); d.dataset.pid = p.id;
    if (!d.open) { try { d.showModal(); } catch (e) { d.setAttribute("open", ""); } }
  }
  $("sheet").addEventListener("click", (e) => { if (e.target === $("sheet")) $("sheet").close(); });

  /* ---------- sign-in (Cognito managed login, code grant with PKCE) ---------- */
  let cfg = null, idToken = null, refreshToken = null, tokenExp = 0, poll = null;
  const ss = { get(k) { try { return sessionStorage.getItem(k); } catch (e) { return null; } }, set(k, v) { try { sessionStorage.setItem(k, v); } catch (e) {} }, del(k) { try { sessionStorage.removeItem(k); } catch (e) {} } };
  const b64url = (buf) => btoa(String.fromCharCode(...new Uint8Array(buf))).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
  const randomStr = (n) => b64url(crypto.getRandomValues(new Uint8Array(n)));
  function claimsOf(jwt) { try { return JSON.parse(decodeURIComponent(escape(atob(jwt.split(".")[1].replace(/-/g, "+").replace(/_/g, "/"))))); } catch (e) { return {}; } }
  function redirectUri() { return cfg.siteUrl + "/"; }
  async function signIn() {
    if (!cfg) return;
    const verifier = randomStr(48), state = randomStr(16);
    const challenge = b64url(await crypto.subtle.digest("SHA-256", new TextEncoder().encode(verifier)));
    ss.set("pkce", JSON.stringify({ verifier, state, back: location.hash }));
    const q = new URLSearchParams({ response_type: "code", client_id: cfg.clientId, redirect_uri: redirectUri(), scope: "openid email profile",
      code_challenge: challenge, code_challenge_method: "S256", state });
    location.assign(cfg.loginUrl + "/oauth2/authorize?" + q);
  }
  function signOut() {
    ["id", "refresh", "exp"].forEach((k) => ss.del("tok-" + k));
    const q = new URLSearchParams({ client_id: cfg.clientId, logout_uri: redirectUri() });
    location.assign(cfg.loginUrl + "/logout?" + q);
  }
  function keep(tok) {
    idToken = tok.id_token; tokenExp = Date.now() + (tok.expires_in || 3600) * 1000 - 60000;
    if (tok.refresh_token) refreshToken = tok.refresh_token;
    ss.set("tok-id", idToken); ss.set("tok-exp", String(tokenExp)); if (refreshToken) ss.set("tok-refresh", refreshToken);
  }
  async function tokenCall(body) {
    const r = await fetch(cfg.loginUrl + "/oauth2/token", { method: "POST", headers: { "content-type": "application/x-www-form-urlencoded" }, body: new URLSearchParams(body) });
    if (!r.ok) throw new Error("token " + r.status);
    return r.json();
  }
  async function freshToken() {
    if (idToken && Date.now() < tokenExp) return idToken;
    if (!refreshToken) return null;
    try { keep(await tokenCall({ grant_type: "refresh_token", client_id: cfg.clientId, refresh_token: refreshToken })); return idToken; }
    catch (e) { idToken = null; refreshToken = null; ["id", "refresh", "exp"].forEach((k) => ss.del("tok-" + k)); return null; }
  }
  async function finishSignIn() {
    const p = new URLSearchParams(location.search);
    if (!p.has("code") && !p.has("error")) return;
    const saved = JSON.parse(ss.get("pkce") || "{}"); ss.del("pkce");
    history.replaceState(null, "", location.pathname + (saved.back || location.hash || ""));
    if (p.has("error")) {
      const why = p.get("error_description") || "";
      toast(/invite-only/i.test(why) ? "This trip page is invite-only. Ask Ankit to add your email." : "Sign-in didn't finish. Please try again.");
      return;
    }
    if (!saved.state || saved.state !== p.get("state")) { toast("Sign-in expired. Please try again."); return; }
    try { keep(await tokenCall({ grant_type: "authorization_code", client_id: cfg.clientId, code: p.get("code"), redirect_uri: redirectUri(), code_verifier: saved.verifier })); }
    catch (e) { toast("Sign-in didn't finish. Please try again."); }
  }

  /* ---------- friends' suggestions (OpenSpec change friend-place-submissions) ---------- */
  function recBy(p) { const b = p.sug && p.sug.b; return b && b !== "claude" ? String(b) : null; }
  function sugTag(p) { const b = recBy(p); return b ? el("span", "tag rec", `Recommended by ${b}`) : el("span", "tag sug", "Suggested"); }
  const KIND_LABEL = [["", "Not sure"], ["food", "Food"], ["cafe", "Cafe"], ["sight", "Sight"], ["shopping", "Shopping"], ["experience", "Experience"]];
  function field(label, input, hint) { const l = el("label", "field"); l.append(document.createTextNode(label)); if (hint) l.append(el("small", null, hint)); l.append(input); return l; }
  function openAddForm() {
    if (!canVote) { toast("Sign in to add a place"); signIn(); return; }
    const box = $("sheetIn"); box.textContent = ""; box.classList.add("pad");
    const x = el("button", "close", "×"); x.type = "button"; x.setAttribute("aria-label", "Close"); x.addEventListener("click", () => $("sheet").close());
    const h = el("h2", null, "Add a place"); h.id = "sName";
    const f = el("form", "form"); f.noValidate = true;
    const citySel = el("select"); for (const [slug, name] of CITIES) { const o = el("option", null, name); o.value = name; if (slug === city) o.selected = true; citySel.append(o); }
    const name = el("input"); name.maxLength = 200; name.required = true; name.placeholder = "e.g. Laxmi Mishthan Bhandar";
    const reason = el("textarea"); reason.maxLength = 200; reason.required = true; reason.placeholder = "e.g. Best ghewar in town, go early";
    const link = el("input"); link.type = "url"; link.maxLength = 500; link.required = true; link.placeholder = "https://www.instagram.com/reel/...";
    const kind = el("select"); for (const [v, t] of KIND_LABEL) { const o = el("option", null, t); o.value = v; kind.append(o); }
    const area = el("input"); area.maxLength = 80; area.placeholder = "e.g. Johari Bazaar";
    const err = el("p", "formerr"); err.setAttribute("role", "alert");
    const send = el("button", "big fill", "Send to Ankit for review"); send.type = "submit";
    const two = el("div", "two"); two.append(field("Kind", kind), field("Area", area, "optional"));
    f.append(field("City", citySel), field("Place name", name), field("What's good there?", reason), field("Link", link, "Instagram reel, YouTube or Google Maps"), two, err, send);
    f.addEventListener("submit", async (e) => {
      e.preventDefault(); err.textContent = "";
      const body = { city: citySel.value, name: name.value.trim(), reason: reason.value.trim(), link: link.value.trim(), kind: kind.value, area: area.value.trim() };
      if (!body.name || !body.reason) { err.textContent = "Add the place name and what's good there."; return; }
      if (!/^https:\/\/\S+$/.test(body.link)) { err.textContent = "Paste a link that starts with https://"; return; }
      send.disabled = true; send.textContent = "Sending…";
      try {
        await api("POST", "/submissions", body);
        $("sheet").close(); toast("Thanks! Ankit will review it."); loadMine();
      } catch (ex) {
        if (ex.code === 401) { setSignedOut(); toast("Your sign-in expired. Sign in again to add a place."); $("sheet").close(); return; }
        err.textContent = ex.msg || "Couldn't send that. Check your connection and try again.";
      } finally { send.disabled = false; send.textContent = "Send to Ankit for review"; }
    });
    box.append(x, h, el("p", "lede", "Ankit reviews every suggestion before it shows up for the group."), f);
    const d = $("sheet"); delete d.dataset.pid;
    if (!d.open) { try { d.showModal(); } catch (e) { d.setAttribute("open", ""); } }
    setTimeout(() => name.focus(), 50);
  }
  const STATUS = { pending: ["Waiting for review", ""], added: ["Added ✓", "added"], not_added: ["Not added", ""] };
  async function loadMine() {
    if (!canVote) { $("mineBox").hidden = true; return; }
    try {
      const rows = await api("GET", "/submissions/me");
      const ul = $("mineList"); ul.textContent = "";
      for (const r of Array.isArray(rows) ? rows : []) {
        const li = el("li"); const left = el("div"); left.append(el("b", null, r.name), el("small", null, r.city));
        const [label, cls] = STATUS[r.status] || [r.status, ""];
        li.append(left, el("span", "chip-s" + (cls ? " " + cls : ""), label)); ul.append(li);
      }
      $("mineBox").hidden = !ul.children.length;
    } catch (e) { $("mineBox").hidden = true; }
  }
  $("addBtn").addEventListener("click", openAddForm);
  $("sheet").addEventListener("close", () => $("sheetIn").classList.remove("pad"));

  /* ---------- votes (trip API) ---------- */
  async function api(method, path, body) {
    const tok = await freshToken();
    if (!tok) throw Object.assign(new Error("signed out"), { code: 401 });
    const r = await fetch(cfg.apiUrl + path, { method, headers: { authorization: "Bearer " + tok, "content-type": "application/json" }, body: body ? JSON.stringify(body) : undefined });
    if (!r.ok) { let msg = ""; try { msg = (await r.json()).error || ""; } catch (e) {} throw Object.assign(new Error("api " + r.status), { code: r.status, msg }); }
    return r.json();
  }
  async function loadVotes() {
    try {
      const rows = await api("GET", "/votes");
      const m = new Map();
      for (const row of Array.isArray(rows) ? rows : []) {
        names[row.sub] = String(row.name || "");
        for (const pid of row.places || []) { if (!m.has(pid)) m.set(pid, new Set()); m.get(pid).add(row.sub); }
        if (row.sub === myId) myVotes = new Set(row.places || []);
      }
      votes = m; renderAll();
    } catch (e) { if (e.code === 401) setSignedOut(); else $("status").textContent = "Hearts couldn't load right now. Browsing still works."; }
  }
  function toggle(pid) {
    if (!canVote) { toast("Sign in to vote"); signIn(); return; }
    const next = new Set(myVotes); next.has(pid) ? next.delete(pid) : next.add(pid); myVotes = next;
    const s = new Set(votes.get(pid) || []); next.has(pid) ? s.add(myId) : s.delete(myId); votes.set(pid, s);
    renderAll();
    const body = { places: [...next] };
    writing = writing.then(() => api("PUT", "/votes/me", body)).catch((e) => {
      if (e.code === 401) { setSignedOut(); toast("Your sign-in expired. Sign in again to save hearts."); }
      else toast("Couldn't save that heart. Check your connection.");
    });
  }
  function stat(text, num, cls) { const s = el("span", "stat" + (cls ? " " + cls : "")); if (num != null) s.append(el("b", null, String(num)), document.createTextNode(" ")); s.append(document.createTextNode(text)); return s; }
  function renderBanner(picked) {
    const list = inCity();
    $("cityTitle").textContent = cityName();
    const bi = $("bannerImg"); const src = "img/" + CITY_IMG[city] + ".jpg"; if (!bi.src.endsWith(src)) bi.src = src;
    const lede = $("cityLede"); lede.textContent = "";
    if (!list.length) { lede.append(stat("Places coming soon")); return; }
    const sug = list.filter((p) => !(p.p || []).length).length;
    lede.append(stat(list.length === 1 ? "place" : "places", list.length));
    if (sug) lede.append(stat("suggested", sug));
    if (canVote) lede.append(stat("♥ picked by the group", picked, "love"));
  }
  function renderAll() {
    const total = inCity().filter((p) => count(p) > 0).length; $("pickCount").textContent = String(total);
    if (total) $("pickCount").removeAttribute("data-zero"); else $("pickCount").setAttribute("data-zero", "");
    renderBanner(total);
    if (mode === "explore") renderExplore(); else if (mode === "quick") renderQuick(); else renderPicks();
    const d = $("sheet"); if (d.open && d.dataset.pid) { const p = all.find((x) => String(x.id) === d.dataset.pid); if (p) openSheet(p); }
  }
  function authButton(signedIn, first) {
    const b = $("authBtn"); b.hidden = false;
    b.textContent = signedIn ? "Sign out" : "Sign in";
    b.classList.toggle("out", !!signedIn);
    b.onclick = signedIn ? signOut : signIn;
    $("who").textContent = signedIn && first ? `Hi ${first}` : "";
  }
  function setSignedOut() {
    canVote = false; myId = null; myVotes = new Set(); votes = new Map(); clearInterval(poll);
    authButton(false); $("status").textContent = "Browse freely. Sign in with Google or an email code to heart places and see the group's picks.";
    $("addBtn").textContent = "Sign in to add"; $("mineBox").hidden = true;
    renderAll();
  }
  async function startVotes() {
    try { cfg = await (await fetch("config.json", { cache: "no-store" })).json(); } catch (e) { cfg = null; }
    if (!cfg || !cfg.apiUrl) { $("status").textContent = "Voting isn't set up yet. Browsing works."; return; }
    idToken = ss.get("tok-id"); refreshToken = ss.get("tok-refresh"); tokenExp = Number(ss.get("tok-exp") || 0);
    await finishSignIn();
    if (!(await freshToken())) { setSignedOut(); return; }
    const c = claimsOf(idToken); myId = c.sub || null; canVote = !!myId;
    authButton(true, c.given_name || (c.name || "").split(" ")[0] || (c.email || "").split("@")[0]);
    $("status").textContent = "";
    $("addBtn").textContent = "+ Add a place";
    await loadVotes(); loadMine();
    clearInterval(poll); poll = setInterval(() => { if (!document.hidden) loadVotes(); }, 30000);
    document.addEventListener("visibilitychange", () => { if (!document.hidden && canVote) loadVotes(); });
  }

  /* ---------- theme (light by default) and first-visit tip ---------- */
  const SUN = '<svg class="i" viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/></svg>';
  const MOON = '<svg class="i" viewBox="0 0 24 24" aria-hidden="true"><path d="M20 14.5A8 8 0 1 1 9.5 4a6.5 6.5 0 0 0 10.5 10.5z"/></svg>';
  function setTheme(t) {
    if (t === "dark") document.documentElement.dataset.theme = "dark"; else delete document.documentElement.dataset.theme;
    const dark = t === "dark";
    $("themeBtn").innerHTML = dark ? SUN : MOON;
    $("themeBtn").setAttribute("aria-label", dark ? "Switch to light mode" : "Switch to dark mode");
    const m = document.querySelector('meta[name="theme-color"]'); if (m) m.content = dark ? "#15120f" : "#fbf7f0";
  }
  setTheme(ls.get("theme", "light"));
  $("themeBtn").addEventListener("click", () => { const t = document.documentElement.dataset.theme === "dark" ? "light" : "dark"; ls.set("theme", t); setTheme(t); });
  if (!ls.get("tipDone", false)) $("tip").hidden = false;
  $("tipOk").addEventListener("click", () => { ls.set("tipDone", true); $("tip").hidden = true; });

  /* ---------- wiring ---------- */
  for (const [id, key] of [["t-explore", "explore"], ["t-quick", "quick"], ["t-picks", "picks"]]) $(id).addEventListener("click", () => setMode(key, true));
  $("p-explore").parentElement && document.querySelector(".seg").addEventListener("keydown", (e) => {
    const order = ["explore", "quick", "picks"]; const i = order.indexOf(mode);
    if (e.key === "ArrowRight" || e.key === "ArrowLeft") { const n = order[(i + (e.key === "ArrowRight" ? 1 : 2)) % 3]; setMode(n, true); $("t-" + n).focus(); e.preventDefault(); }
  });
  $("q").addEventListener("input", (e) => { query = e.target.value.trim().toLowerCase(); limit = 24; renderExplore(); });
  $("type").addEventListener("change", (e) => { kind = e.target.value; limit = 24; renderExplore(); });
  $("mineOnly").addEventListener("change", renderPicks);
  $("qYes").addEventListener("click", () => decide(true));
  $("qNo").addEventListener("click", () => decide(false));
  $("qInfo").addEventListener("click", () => { const d = deckList(); if (d.length) openSheet(d[0]); });
  document.addEventListener("keydown", (e) => {
    if (mode !== "quick" || $("sheet").open || /input|select|textarea/i.test(e.target.tagName)) return;
    if (e.key === "ArrowRight") { decide(true); e.preventDefault(); } else if (e.key === "ArrowLeft") { decide(false); e.preventDefault(); }
  });
  window.addEventListener("hashchange", route);

  fetch("places.json").then((r) => r.json()).then((data) => {
    all = (Array.isArray(data) ? data : []).filter((p) => CITIES.some((c) => c[1] === p.city));
    buildCards(); route(); startVotes();
  }).catch(() => { $("cityTitle").textContent = "Places couldn't load"; $("cityLede").textContent = "Reload the page to try again."; });
  fetch("credits.json").then((r) => r.json()).then((cr) => {
    const ul = $("credits");
    for (const [k, c] of Object.entries(cr || {})) {
      const li = el("li"); const label = k.replace(/^(city|dish)-/, "").replace(/-/g, " ");
      li.append(document.createTextNode(`${label}: ${c.a}, ${c.l} `));
      if (safe(c.u)) { const a = el("a", null, "source"); a.href = c.u; a.target = "_blank"; a.rel = "noopener"; li.append(a); }
      ul.append(li);
    }
  }).catch(() => {});
})();
