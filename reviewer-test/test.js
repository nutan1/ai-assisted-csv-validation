// Reviewer test: real saved AI drafts, some with one planted error. Measures what the reviewer catches. Nothing is stored or sent.
(function () {
  "use strict";
  const SIZE = 10, MIN = 4, MAX = 6;
  // Small repeatable random generator, so the same set code always gives the same test.
  function rng(code) {
    let h = 2166136261; for (const c of code) h = Math.imul(h ^ c.codePointAt(0), 16777619);
    return () => { h = (h + 0x6D2B79F5) | 0; let t = Math.imul(h ^ (h >>> 15), 1 | h); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
  }
  const shuffle = (a, r) => { a = [...a]; for (let i = a.length - 1; i > 0; i--) { const j = Math.floor(r() * (i + 1)); [a[i], a[j]] = [a[j], a[i]]; } return a; };
  function plant(draft, err) {
    const d = JSON.parse(JSON.stringify(draft)), c = err.change;
    if (c.risk) { d.risk = c.risk; d.risk_reason = c.risk_reason; }
    for (const [i, v] of Object.entries(c.tests || {})) Object.assign(d.test_cases[i], v);
    if (c.drop) d.test_cases = d.test_cases.filter((_, i) => !c.drop.includes(i));
    return d;
  }
  function makeSet(code, drafts, bank) {
    const r = rng(code), ids = shuffle([...new Set(bank.errors.map(e => e.req_id))], r).slice(0, SIZE), n = MIN + Math.floor(r() * (MAX - MIN + 1)), bad = new Set(shuffle(ids, r).slice(0, n));
    return ids.map(id => {
      const base = drafts.find(d => d.req_id === id), opts = bank.errors.filter(e => e.req_id === id), error = bad.has(id) ? opts[Math.floor(r() * opts.length)] : null;
      return { req_id: id, draft: error ? plant(base, error) : base, error };
    });
  }
  function score(items) {
    const planted = items.filter(i => i.error), caught = planted.filter(i => i.answer.flag);
    return { planted: planted.length, caught: caught.length, reason: caught.filter(i => i.error.types.includes(i.answer.type)).length, missed: planted.length - caught.length,
      clean: items.length - planted.length, other: items.filter(i => !i.error && i.answer.flag).length, seconds: items.reduce((s, i) => s + i.answer.seconds, 0) };
  }
  window.RT = { plant, makeSet, score };

  const $ = i => document.getElementById(i), B = window.RT_BANK, el = (t, s, c) => { const e = document.createElement(t); if (s != null) e.textContent = s; if (c) e.className = c; return e; };
  const text = new Map(window.URS_DATA.samples[0].rows.map(r => [r.req_id, r.requirement_text])), clean = s => s.trim().toUpperCase().replace(/[^A-Z0-9-]/g, "").slice(0, 20);
  const say = (id, m) => { $(id).textContent = m || ""; $(id).hidden = !m; }, time = s => s < 60 ? `${Math.round(s)} s` : `${Math.floor(Math.round(s) / 60)} min ${Math.round(s) % 60} s`;
  const show = id => { ["intro", "test", "result"].forEach(x => $(x).hidden = x !== id); const h = $(id).querySelector("h2"); h.focus({ preventScroll: true }); $(id).scrollIntoView({ block: "start" }); };
  const newCode = () => { const a = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"; return [...crypto.getRandomValues(new Uint8Array(5))].map(n => a[n % a.length]).join(""); };
  let drafts = null, items = [], at = 0, code = "", spent = 0, since = 0;
  // Only time with the page in view counts.
  const tick = () => { if (since) spent += Date.now() - since; since = document.hidden ? 0 : Date.now(); };
  document.addEventListener("visibilitychange", tick);

  function card(box, it) {
    const d = it.draft; box.replaceChildren();
    const q = el("div", null, "req"); q.append(el("b", `${it.req_id}: requirement`), el("p", text.get(it.req_id)));
    const a = el("div", null, "draft"); a.append(el("b", "AI draft"), el("p", `Risk: ${d.risk}. ${d.risk_reason}`));
    d.test_cases.forEach((t, i) => { const s = el("div", null, "tc"), o = el("ol"); t.steps.forEach(x => o.append(el("li", x))); const p = el("p"); p.append(el("b", "Expected: "), t.expected_result); s.append(el("h3", `Test ${i + 1}: ${t.title} (${t.type})`), o, p); a.append(s); });
    box.append(q, a);
  }
  function next() {
    const it = items[at]; $("count").textContent = `Draft ${at + 1} of ${items.length}`; $("bar").value = at; card($("card"), it);
    $("form").reset(); $("why").hidden = true; say("ferr"); $("submit").textContent = at === items.length - 1 ? "Save and see my result" : "Save and go to the next draft";
    spent = 0; since = document.hidden ? 0 : Date.now(); show("test");
  }
  async function start() {
    code = clean($("code").value) || newCode(); $("code").value = code; say("ierr"); $("start").disabled = true;
    try {
      if (!drafts) { const r = await fetch("../evaluation/responses/p3_run1.json"); if (!r.ok) throw 0; drafts = (await r.json()).requirements; }
      items = makeSet(code, drafts, B); at = 0; next();
    } catch { say("ierr", "The AI drafts could not be loaded. Check your connection and try again."); }
    $("start").disabled = false;
  }
  function finish() {
    const s = score(items), tile = (b, t) => { const d = el("div"); d.append(el("b", b), t); return d; }, who = $("name").value.trim();
    $("head").textContent = `${who ? who + " caught" : "You caught"} ${s.caught} of ${s.planted} planted errors`;
    $("meaning").textContent = s.missed ? `${s.missed} would have been approved. In a real project, that is the risk of relying on review alone.` : "None slipped through this time. One short test cannot show that every error would be caught.";
    $("nums").replaceChildren(tile(`${s.caught} of ${s.planted}`, "planted errors caught"), tile(`${s.reason} of ${s.caught}`, "caught for the right reason"), tile(`${s.other} of ${s.clean}`, "unchanged drafts also flagged"), tile(time(s.seconds / items.length), `average per draft (${time(s.seconds)} in total)`));
    $("meta").textContent = `Set code ${code}. ${new Date().toLocaleDateString("en-CA")}. ${items.length} drafts.`;
    $("list").replaceChildren(...items.map(it => {
      const { error: e, answer: a } = it, d = el("details", null, "box " + (e ? a.flag ? "ok" : "miss" : "")), st = e ? a.flag ? "Caught" : "Missed" : a.flag ? "Flagged, no error planted" : "Accepted, no error planted";
      const b = el("div"); d.open = !!e && !a.flag; d.append(el("summary", `${it.req_id}: ${st}`));
      if (e) d.append(el("p", `Planted error (${B.types[e.types[0]].toLowerCase()}): ${e.why}`));
      d.append(el("p", a.flag ? `Your answer: ${B.types[a.type].toLowerCase()}.${a.note ? " " + a.note : ""}` : "Your answer: no problem found."));
      if (!e && a.flag) d.append(el("p", "This is the AI’s own draft, unchanged. Your concern may still be valid, so it is not counted as a mistake."));
      card(b, it); d.append(el("p", `Time: ${time(a.seconds)}`, "small"), b); return d;
    })); show("result");
  }
  Object.entries(B.types).forEach(([k, v]) => $("type").add(new Option(v, k)));
  $("form").addEventListener("change", () => { const f = $("form").elements.v.value; $("why").hidden = f !== "bad"; say("ferr"); });
  $("form").addEventListener("submit", e => {
    e.preventDefault(); const v = $("form").elements.v.value;
    if (!v) return say("ferr", "Choose an answer first."); if (v === "bad" && !$("type").value) return say("ferr", "Choose what is wrong.");
    tick(); items[at].answer = { flag: v === "bad", type: v === "bad" ? $("type").value : "", note: v === "bad" ? $("note").value.trim() : "", seconds: spent / 1000 }; since = 0;
    if (++at < items.length) next(); else finish();
  });
  $("begin").addEventListener("submit", e => { e.preventDefault(); start(); });
  $("again").addEventListener("click", () => { $("code").value = ""; show("intro"); });
  $("save").addEventListener("click", () => {
    const q = v => { v = String(v ?? ""); if (/^[=+\-@\t\r]/.test(v)) v = "'" + v; return /[",\r\n]/.test(v) ? '"' + v.replace(/"/g, '""') + '"' : v; }, s = score(items);
    const rows = [["set_code", "reviewer", "req_id", "error_planted", "planted_error", "reviewer_flagged", "reviewer_reason", "reason_matches", "note", "seconds"],
      ...items.map(i => [code, $("name").value.trim(), i.req_id, i.error ? "yes" : "no", i.error?.why, i.answer.flag ? "yes" : "no", B.types[i.answer.type], i.error && i.answer.flag ? i.error.types.includes(i.answer.type) ? "yes" : "no" : "", i.answer.note, Math.round(i.answer.seconds)]),
      [code, $("name").value.trim(), "TOTAL", s.planted, "", s.caught, "", s.reason, "", Math.round(s.seconds)]];
    const a = el("a"); a.href = URL.createObjectURL(new Blob(["\uFEFF" + rows.map(r => r.map(q).join(",")).join("\r\n") + "\r\n"], { type: "text/csv" })); a.download = `reviewer_test_${code}.csv`; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 1000);
  });
  $("code").value = clean(new URLSearchParams(location.search).get("set") || "");
})();
