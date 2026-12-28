// Page logic: setup, rules, way of working, AI runs, comparison and review. Nothing is stored or sent.
{
const $ = i => document.getElementById(i), D = window.URS_DATA, U = window.URSRules, A = window.URSAI, MAX = 1000;
const NAMES = { vague_term: "Vague wording", weak_modal: "Optional verb", open_ended_list: "Open-ended list", compound_requirement: "Several requirements in one",
  near_duplicate: "Near-copy", no_mandatory_verb: "No “shall”", empty_requirement: "Empty requirement", missing_topic: "Missing topic" };
const RISK = ["High", "Medium", "Low"], TEST = ["Scripted", "Unscripted", "Not testable"];
const el = (t, s, c) => { const e = document.createElement(t); if (s != null) e.textContent = s; if (c) e.className = c; return e; };
const pl = (n, w) => `${n} ${w}${n === 1 ? "" : "s"}`, list = v => [...new Set(v.split(/[,\n]/).map(x => x.trim()).filter(Boolean))];
const say = (id, m) => { $(id).textContent = m || ""; $(id).hidden = !m; };
const go = id => { const h = $(id).querySelector("h2"); $(id).hidden = false; h.tabIndex = -1; h.focus({ preventScroll: true }); $(id).scrollIntoView({ block: "start" }); };
const today = () => { const d = new Date(); return [d.getFullYear(), d.getMonth() + 1, d.getDate()].map(n => String(n).padStart(2, "0")).join("-"); };
const picker = (opts, label, val = "") => { const s = el("select"); s.setAttribute("aria-label", label); s.add(new Option("Choose", "")); opts.forEach(o => s.add(new Option(o[0].toUpperCase() + o.slice(1), o))); s.value = val; return s; };
let rows = [], findings = [], cfg = null, way = "", human = new Map(), runs = [], names = [], queue = [], unsaved = false;

// ---------------------------------------------------------------- downloads
function csv(name, cols, data) {
  const q = v => { v = String(v ?? ""); if (/^[=+\-@\t\r]/.test(v)) v = "'" + v; return /[",\r\n]/.test(v) ? '"' + v.replace(/"/g, '""') + '"' : v; };
  const a = el("a"); a.href = URL.createObjectURL(new Blob(["\uFEFF" + [cols, ...data.map(r => cols.map(c => r[c]))].map(r => r.map(q).join(",")).join("\r\n") + "\r\n"], { type: "text/csv" }));
  a.download = name; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 1000);
}

// ---------------------------------------------------------------- step 1: rules
function showRules(R) {
  $("types").replaceChildren(...U.all.map(t => { const l = el("label", null, "chk"), c = el("input"); c.type = "checkbox"; c.value = t; c.checked = true; l.append(c, NAMES[t]); return l; }));
  $("vague").value = R.vague_terms.join(", "); $("weak").value = R.weak_modals.join(", "); $("dup").value = R.near_duplicate_threshold;
  $("topics").value = Object.entries(R.expected_topics).map(([t, k]) => `${t.replace(/_/g, " ")}: ${k.join(", ")}`).join("\n");
}
function readRules() {
  const topics = {};
  for (const l of $("topics").value.split("\n").map(x => x.trim()).filter(Boolean)) {
    const i = l.indexOf(":"), name = l.slice(0, i).trim(), keys = list(l.slice(i + 1)).map(k => k.toLowerCase());
    if (i < 1 || !name || !keys.length) throw Error(`Write the topic “${l}” as a name, a colon, then the words to look for.`);
    topics[name.replace(/\s+/g, "_")] = keys;
  }
  return { ...D.rules, vague_terms: list($("vague").value), weak_modals: list($("weak").value), near_duplicate_threshold: +$("dup").value, expected_topics: topics,
    disabled: [...$("types").querySelectorAll("input")].filter(c => !c.checked).map(c => c.value) };
}
function ruleChanges(R) {
  const d = D.rules, same = (a, b) => JSON.stringify(a) === JSON.stringify(b), out = [];
  if (R.disabled.length) out.push("switched off: " + R.disabled.map(t => NAMES[t].toLowerCase()).join(", "));
  if (!same(R.vague_terms, d.vague_terms)) out.push("vague words edited");
  if (!same(R.weak_modals, d.weak_modals)) out.push("optional verbs edited");
  if (R.near_duplicate_threshold !== d.near_duplicate_threshold) out.push(`near-copy threshold ${R.near_duplicate_threshold * 100}%`);
  if (!same(R.expected_topics, d.expected_topics)) out.push("topics edited");
  return out.length ? out.join("; ") : "default rules";
}
const hideAll = () => ["results", "path", "human", "ai", "report"].forEach(i => $(i).hidden = true);
const fail = m => { say("err", m); if (m) hideAll(); };
function check(focus) {
  try {
    cfg = readRules(); rows = U.fromText($("text").value);
    if (!rows.length) throw Error("Add at least one requirement first.");
    if (rows.length > MAX) throw Error(`This page checks up to ${MAX} requirements at a time. This text has ${rows.length}.`);
    if (rows.some(r => r.req_id.includes(";"))) throw Error("Requirement IDs cannot contain a semicolon.");
  } catch (e) { return fail(e.message); }
  say("err"); findings = U.runChecks(rows, cfg);
  const by = new Map(rows.map(r => [r.req_id, []])), gaps = findings.filter(f => f.issue_type === "missing_topic"), n = findings.length;
  findings.forEach(f => f.req_ids.split(";").forEach(i => by.get(i)?.push(f)));
  $("sum").textContent = n ? `${pl(n, "rule finding")} to review` : "No findings from these rules";
  $("sub").textContent = `${pl(rows.length, "requirement")} checked. ${[...by.values()].filter(a => a.length).length} with wording to review, ${pl(gaps.length, "missing topic")}. Rules used: ${ruleChanges(cfg)}. No AI is used in this step.`;
  $("gaps").hidden = !gaps.length; $("gaps").querySelector("ul").replaceChildren(...gaps.map(g => el("li", g.topic.replace(/_/g, " "))));
  $("rows").replaceChildren(...rows.map(r => {
    const fs = by.get(r.req_id), tr = el("tr", null, fs.length ? "hit" : ""), id = el("th", r.req_id), td = el("td"); id.scope = "row";
    if (!fs.length) td.textContent = "No findings";
    fs.forEach(f => { const p = el("p"); p.append(el("b", NAMES[f.issue_type] + (f.issue_type === "near_duplicate" ? ` (${f.req_ids.split(";").join(" and ")})` : "") + ". "), f.detail); td.append(p); });
    tr.append(id, el("td", r.requirement_text || "(empty)"), td); return tr;
  }));
  $("save").hidden = !n; $("path").hidden = false;
  if (focus) go("results"); else $("results").hidden = false;
}
function load(id) {
  const s = D.samples.find(x => x.id === id); $("text").value = s ? U.toText(s.rows) : ""; $("file").value = ""; say("err");
  if (s) check(false); else hideAll();
}
D.samples.forEach(s => $("sample").add(new Option(s.name, s.id))); $("sample").add(new Option("My own text", ""));
[.4, .5, .6, .7, .8, .9].forEach(v => $("dup").add(new Option(`${Math.round(v * 100)}% or more of their main words`, v)));
$("sample").addEventListener("change", e => load(e.target.value));
$("clear").addEventListener("click", () => { $("sample").value = ""; load(""); $("text").focus(); });
$("text").addEventListener("input", () => { $("sample").value = ""; say("err"); hideAll(); });
document.querySelector("#setup details").addEventListener("input", e => { if (!["proj", "sop"].includes(e.target.id)) { say("err"); hideAll(); } });
$("defaults").addEventListener("click", () => { showRules(D.rules); check(false); });
$("form").addEventListener("submit", e => { e.preventDefault(); if (!$("setup").disabled) check(true); });
$("file").addEventListener("change", async e => {
  const f = e.target.files[0]; if (!f) return; $("sample").value = ""; hideAll();
  try {
    if (!/\.(csv|txt)$/i.test(f.name)) throw Error("Use a CSV or TXT file. From Word or Excel, copy and paste the requirements, or save as CSV first.");
    if (f.size > 1e6) throw Error("This file is larger than 1 MB. Try a smaller one.");
    const t = await f.text(); $("text").value = /\.csv$/i.test(f.name) ? U.toText(U.fromCsv(t)) : t; check(true);
  } catch (x) { fail(x.message); }
});
$("save").addEventListener("click", () => csv("urs_rule_findings.csv", ["finding_id", "issue_type", "req_ids", "topic", "matched_text", "detail"], findings));

// ---------------------------------------------------------------- step 2: way of working, and the human's own ratings
$("go").addEventListener("click", () => {
  way = document.querySelector("[name=way]:checked").value; $("setup").disabled = $("ways").disabled = true; $("lock").hidden = false;
  $("prompt").value = A.buildPrompt(rows);
  $("demo").hidden = JSON.stringify(rows) !== JSON.stringify(D.samples[0].rows);
  if (way === "review") return go("ai");
  $("hrows").replaceChildren(...rows.map(r => {
    const tr = el("tr"), id = el("th", r.req_id); id.scope = "row"; tr.append(id, el("td", r.requirement_text || "(empty)"));
    [["risk", RISK, "Your risk"], ["test", TEST, "Your testing"]].forEach(([k, o, l]) => {
      const td = el("td"), s = picker(o, `${l} for ${r.req_id}`); td.dataset.l = l;
      s.addEventListener("change", () => { human.set(r.req_id, { ...human.get(r.req_id), [k]: s.value }); unsaved = true; say("herr"); }); td.append(s); tr.append(td);
    }); return tr;
  }));
  go("human");
});
const rated = id => { const h = human.get(id); return h?.risk && h?.test ? h : null; };
$("hlock").addEventListener("click", () => {
  const n = rows.filter(r => rated(r.req_id)).length, half = rows.filter(r => { const h = human.get(r.req_id); return h && !h.risk !== !h.test; }).map(r => r.req_id);
  if (half.length) return say("herr", `Choose both a risk and a testing approach, or neither, for ${half.join(", ")}.`);
  if (!n) return say("herr", "Rate at least one requirement first, so there is something to compare.");
  $("hset").disabled = true; go("ai");
});
$("restart").addEventListener("click", () => {
  if (unsaved && !confirm("Start again? Your ratings, AI replies and decisions on this page will be cleared.")) return;
  human = new Map(); runs = []; queue = []; unsaved = false;
  ["setup", "ways", "hset", "aset"].forEach(i => $(i).disabled = false); $("lock").hidden = $("unbuild").hidden = true;
  ["human", "ai", "report"].forEach(i => $(i).hidden = true); makeRuns(); say("herr"); say("rerr"); check(false); $("text").focus();
});

// ---------------------------------------------------------------- step 3: AI runs
function makeRuns() {
  $("copied").textContent = "";
  $("runs").replaceChildren(...[1, 2, 3].map(n => {
    const d = el("div", null, "run"), l = el("label", `Run ${n}: model used`), m = el("input"), l2 = el("label", `Run ${n}: AI reply`), t = el("textarea"), s = el("p", null, "st");
    m.type = "text"; m.id = "m" + n; m.placeholder = "Model name and version"; t.id = "r" + n; t.spellcheck = false; t.placeholder = "Paste the full reply"; s.id = "s" + n; s.setAttribute("role", "status"); s.hidden = true;
    l2.style.marginTop = "12px"; l.append(m); l2.append(t); d.append(l, l2, s);
    [m, t].forEach(x => x.addEventListener("input", () => { unsaved = true; s.hidden = true; })); return d;
  }));
}
$("copy").addEventListener("click", async () => {
  try { await navigator.clipboard.writeText($("prompt").value); $("copied").textContent = "Copied. Paste it into a new chat."; }
  catch { $("prompt").closest("details").open = true; $("prompt").select(); $("copied").textContent = "Press Ctrl+C to copy the selected prompt."; }
});
$("saved").addEventListener("click", async () => {
  $("saved").disabled = true;
  try {
    const t = await Promise.all([1, 2, 3].map(async n => { const r = await fetch(`../evaluation/responses/p3_run${n}.json`); if (!r.ok) throw 0; return r.text(); }));
    t.forEach((x, i) => { $("r" + (i + 1)).value = x; $("m" + (i + 1)).value = "opus 5.6 (saved run)"; $("s" + (i + 1)).hidden = true; });
    build();
  } catch { $("copied").textContent = "The saved runs could not be loaded. Check your connection and try again."; }
  $("saved").disabled = false;
});
function build() {
  const text = [1, 2, 3].map(n => $("r" + n).value.trim()), ids = rows.map(r => r.req_id); let ok = true;
  names = [1, 2, 3].map(n => $("m" + n).value.trim());
  runs = text.map((t, i) => {
    const s = $("s" + (i + 1)), show = (m, bad) => { s.textContent = m; s.className = "st" + (bad ? " bad" : ""); s.hidden = false; };
    try {
      if (!t) throw Error("Paste the AI reply for this run.");
      if (!names[i]) throw Error("Name the model used for this run.");
      if (text.indexOf(t) < i) throw Error(`This reply is identical to run ${text.indexOf(t) + 1}. Use a separate chat for each run.`);
      const p = A.parseResponse(t, ids); show("Reply checked. All requirements are covered."); return p;
    } catch (e) { ok = false; show(e.message, true); }
  });
  if (!ok) return $("runs").querySelector(".bad").scrollIntoView({ block: "center" });
  $("aset").disabled = true; $("unbuild").hidden = false; makeReport(); go("report");
}
$("build").addEventListener("click", build);
$("unbuild").addEventListener("click", () => {
  if (queue.some(q => q.human_decision && !q.carried) && !confirm("Change the AI runs? Your decisions in the report will be cleared.")) return;
  queue = []; $("aset").disabled = false; $("unbuild").hidden = $("report").hidden = true; go("ai");
});

// ---------------------------------------------------------------- step 4: comparison and review
const vals = (id, k) => runs.map(p => k === "risk" ? p.reqs.get(id).risk : A.testing(p.reqs.get(id)));
function compare() {
  return rows.map(({ req_id, requirement_text }) => {
    const risks = vals(req_id, "risk"), tests = vals(req_id, "test"), h = way === "compare" ? rated(req_id) : null;
    const ar = A.majority(risks), at = A.majority(tests), steady = new Set(risks).size === 1 && new Set(tests).size === 1;
    let result = steady ? "AI runs agree" : "AI runs differ";
    if (h) {
      const d = [];
      if (!ar) d.push("no AI majority on risk"); else if (ar !== h.risk) d.push(A.RANK[ar] < A.RANK[h.risk] ? "AI rated risk lower than you" : "AI rated risk higher than you");
      if (!at) d.push("no AI majority on testing"); else if (at !== h.test) d.push("different testing approach");
      result = d.length ? d.join("; ") : steady ? "You and AI agree" : "You agree with most AI runs";
      result = result[0].toUpperCase() + result.slice(1);
      if (d.length && !steady) result += "; AI runs differ";
    } else if (way === "compare") result = "Not rated by you. " + result;
    return { req_id, requirement_text, h, risks, tests, ar, at, result, human_risk: h?.risk || "", human_testing: h?.test || "", ai_risk_runs: risks.join(" / "), ai_risk_majority: ar || "none", ai_testing_runs: tests.join(" / "), ai_testing_majority: at || "none",
      flag: h ? ar !== h.risk || at !== h.test : !steady };
  });
}
function makeReport() {
  const C = compare(), n = rows.length, mine = C.filter(c => c.h), same = new Set(names.map(x => x.toLowerCase())).size === 1;
  queue = A.buildQueue(rows, findings, runs).map(q => ({ ...q, human_decision: "", decision_date: "", comment: "" }));
  // Where the person already rated the risk and every AI run agrees, their own rating is carried over. Anything else is left open.
  for (const c of mine) if (c.risks.every(r => r === c.h.risk)) Object.assign(queue.find(q => q.item === "RISK " + c.req_id), { human_decision: c.h.risk, decision_date: today(), carried: true });
  const proj = $("proj").value.trim(), sop = $("sop").value.trim();
  $("meta").textContent = [proj && `Project: ${proj}`, sop && `SOP: ${sop}`, `Date: ${today()}`, pl(n, "requirement"), `Rules: ${ruleChanges(cfg)}`, `Way of working: ${way === "compare" ? "rated by a person first, then compared with AI" : "AI first, then human review"}`, `AI runs: ${names.join("; ")}`].filter(Boolean).join(". ") + ".";
  const iss = s => queue.filter(q => q.level === "issue" && q.source === s).length, tile = (b, t) => { const d = el("div"); d.append(el("b", b), t); return d; };
  const tiles = [tile(iss("rules"), "issues found only by rules"), tile(iss("ai"), "issues raised only by AI"), tile(iss("rules+ai"), "issues found by both"), tile(`${C.filter(c => new Set(c.risks).size === 1).length} of ${n}`, "risk ratings the same in all 3 AI runs")];
  if (way === "compare") tiles.push(tile(`${mine.filter(c => c.ar === c.h.risk).length} of ${mine.length}`, "risk: you and most AI runs agree"), tile(`${mine.filter(c => c.at === c.h.test).length} of ${mine.length}`, "testing: you and most AI runs agree"),
    tile(mine.filter(c => c.ar && A.RANK[c.ar] < A.RANK[c.h.risk]).length, "rated lower by AI than by you. Check these first."), tile(mine.filter(c => c.ar && A.RANK[c.ar] > A.RANK[c.h.risk]).length, "rated higher by AI than by you"));
  $("nums").replaceChildren(...tiles);
  const quality = runs.flatMap((p, i) => A.qualityChecks(p).map(q => `Run ${i + 1}, ${q.req_id}: ${q.detail}`));
  $("lesson").textContent = (same ? "All three runs used the same model, so agreement shows repeatability, not three independent opinions. " : "The runs used different model names, so differences may come from the models as well as from chance. ") + "Agreement does not prove that an answer is right." + (quality.length ? " Problems in the AI drafts: " + quality.join(" ") : "");
  $("cmph").textContent = way === "compare" ? "You and AI compared" : "How steady the AI was";
  $("cmpp").textContent = "Testing follows CSA thinking: scripted steps for higher risk, unscripted exploration for lower risk. “Not testable” means no test could be drafted from the wording.";
  const heads = way === "compare" ? ["ID", "You: risk", "AI: risk in 3 runs", "You: testing", "AI: testing in 3 runs", "Result"] : ["ID", "AI: risk in 3 runs", "AI: testing in 3 runs", "Result"];
  const htr = el("tr"); heads.forEach(h => { const t = el("th", h); t.scope = "col"; htr.append(t); }); $("cmpt").replaceChildren(htr);
  $("cmp").replaceChildren(...C.map(c => {
    const tr = el("tr", null, c.flag ? "hit" : ""), th = el("th", c.req_id); th.scope = "row"; th.title = c.requirement_text; tr.append(th);
    const v = way === "compare" ? [c.human_risk || "Not rated", c.ai_risk_runs, c.human_testing || "Not rated", c.ai_testing_runs, c.result] : [c.ai_risk_runs, c.ai_testing_runs, c.result];
    v.forEach((x, i) => { const td = el("td", x); td.dataset.l = heads[i + 1]; tr.append(td); }); return tr;
  }));
  $("queue").replaceChildren(...[["issue", "Problems in the URS", "Is this a real problem?"], ["risk", "Final risk", "Final risk rating"], ["tests", "Draft tests from run 1", "Use these tests?"]].map(([lv, title, q]) => {
    const d = el("details", null, "box"), items = queue.filter(x => x.level === lv), sum = el("summary"), t = el("table", null, "wide"), b = el("tbody"), h = el("thead"), hr = el("tr");
    ["Item", "What was proposed", q].forEach(x => { const c = el("th", x); c.scope = "col"; hr.append(c); }); h.append(hr);
    d.open = lv === "issue"; sum.dataset.lv = lv; sum.dataset.t = title; items.forEach(x => b.append(line(x, q))); t.append(h, b); d.append(sum, t); return d;
  }));
  $("dech").textContent = "AI and the rules only propose. You decide." + (way === "compare" ? " Where you and all three AI runs gave the same risk, your own earlier rating is carried over. You can still change it." : "");
  $("open").checked = false; say("rerr"); progress();
}
const TITLES = { wording: "Unclear wording", compound: "Several requirements in one", duplicate: "Duplicate", contradiction: "Contradiction", gap: "Gap", other: "Other" };
function line(q, label) {
  const tr = el("tr"), th = el("th"), td = el("td"), act = el("td"), id = q.item.replace(/^\w+ /, ""); th.scope = "row"; act.dataset.l = label;
  if (q.level === "issue") {
    const [, fam, rest] = q.item.match(/^ISSUE (\w+): (.*)$/s), onIds = rows.some(r => rest.split("+").includes(r.req_id));
    th.textContent = TITLES[fam] + (onIds ? ": " + rest.replace(/\+/g, ", ") : q.source.includes("rules") ? ": " + rest.replace(/_/g, " ") : " in the whole URS"); td.append(el("p", q.ai_reason));
  } else {
    th.textContent = id; const r = runs[0].reqs.get(id); td.append(el("p", rows.find(x => x.req_id === id).requirement_text));
    if (q.level === "risk") {
      const h = way === "compare" ? rated(id) : null;
      td.append(el("p", `AI risk in runs 1 to 3: ${vals(id, "risk").join(", ")}.` + (h ? ` You: ${h.risk}.` : "")), el("p", "AI reason (run 1): " + r.risk_reason));
    } else r.tests.forEach(t => { const d = el("details"), o = el("ol"); t.steps.forEach(s => o.append(el("li", s))); d.append(el("summary", `${t.title} (${t.type})`), o, el("p", "Expected: " + t.expected_result)); td.append(d); });
  }
  td.append(el("p", q.why_review[0].toUpperCase() + q.why_review.slice(1) + ".", "small"));
  const s = picker(q.allowed_decisions.split("|"), `${label} ${th.textContent}`, q.human_decision), c = el("textarea"), note = el("p", q.carried ? "Your earlier rating. All AI runs agree." : "", "small");
  c.placeholder = "Comment (why)"; c.setAttribute("aria-label", `Comment for ${th.textContent}`);
  s.addEventListener("change", () => { q.human_decision = s.value; q.decision_date = s.value ? today() : ""; q.carried = false; note.textContent = ""; unsaved = true; say("rerr"); progress(); });
  c.addEventListener("input", () => { q.comment = c.value; unsaved = true; });
  act.append(s, c, note); tr.append(th, td, act); q.tr = tr; return tr;
}
function progress() {
  const done = queue.filter(q => q.human_decision).length, all = queue.length, who = $("who").value.trim();
  $("status").textContent = done === all ? `Every item is decided${who ? ` by ${who}` : ". Add the reviewer name below"}. It still needs approval under your own SOP.` : `Draft. ${done} of ${pl(all, "item")} decided by a person.`;
  $("queue").querySelectorAll("summary[data-lv]").forEach(s => { const g = queue.filter(q => q.level === s.dataset.lv); s.textContent = `${s.dataset.t}: ${g.filter(q => q.human_decision).length} of ${g.length} decided`; });
  queue.forEach(q => { q.tr.className = q.human_decision ? "done" : ""; });
  filter();
}
const filter = () => queue.forEach(q => { q.tr.hidden = $("open").checked && !!q.human_decision; });
$("open").addEventListener("change", filter); $("who").addEventListener("input", progress);
const context = () => ({ project: $("proj").value.trim(), sop_reference: $("sop").value.trim(), rules_used: ruleChanges(cfg), way_of_working: way === "compare" ? "human first, then compared" : "AI first, then human review", ai_models: names.join("; ") });
$("dlq").addEventListener("click", () => {
  const who = $("who").value.trim();
  if (queue.some(q => q.human_decision) && !who) { say("rerr", "Add the reviewer name first, so each decision shows who made it."); return $("who").focus(); }
  say("rerr"); unsaved = false;
  csv("urs_review.csv", ["item", "level", "ai_classification", "ai_reason", "why_review", "allowed_decisions", "source", "reviewer", "human_decision", "decision_date", "comment", "project", "sop_reference", "rules_used", "way_of_working", "ai_models"], queue.map(q => ({ ...q, ...context(), reviewer: q.human_decision ? who : "" })));
});
$("dlc").addEventListener("click", () => {
  const f = id => queue.find(q => q.item === "RISK " + id).human_decision;
  csv("human_ai_comparison.csv", ["req_id", "requirement_text", "human_risk", "ai_risk_runs", "ai_risk_majority", "human_testing", "ai_testing_runs", "ai_testing_majority", "result", "final_risk", "project", "sop_reference", "rules_used", "way_of_working", "ai_models"], compare().map(c => ({ ...c, ...context(), final_risk: f(c.req_id) })));
});
$("print").addEventListener("click", () => {
  const d = [...$("queue").querySelectorAll("details")], was = d.map(x => x.open); d.forEach(x => x.open = true); window.print(); d.forEach((x, i) => x.open = was[i]);
});
window.addEventListener("beforeunload", e => { if (unsaved) e.preventDefault(); });
showRules(D.rules); makeRuns(); load(D.samples[0].id);
}
