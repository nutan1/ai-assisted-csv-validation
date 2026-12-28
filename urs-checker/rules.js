// Browser version of src/urs_checks.py. Word lists and samples live in data.js.
// Nothing is uploaded: every check runs in the visitor's own browser.
(function (root) {
  "use strict";
  const W = "[\\p{L}\\p{N}_]";
  const B = `(?:(?<=${W})(?!${W})|(?<!${W})(?=${W}))`; // word boundary that also handles accented letters
  const esc = s => s.replace(/[.*+?^${}()|[\]\\\/]/g, "\\$&");
  const all = (re, t) => [...t.matchAll(re)].map(m => m[0]);
  const word = w => new RegExp(B + "(?:" + w + ")" + B, "giu");
  const OPEN = [word("etc"), word("and so on"), word("including but not limited to"), word("such as"), /and\/or/gi, word("e\\.g")];

  // Same rounding as Python: exact halves go to the even digit.
  const two = x => (x === 0.625 ? "0.62" : x === 0.125 ? "0.12" : x.toFixed(2));

  function runChecks(rows, R) {
    const out = [], off = new Set(R.disabled || []); // rule types the user switched off
    const add = (issue_type, ids, detail, matched_text = "", topic = "") =>
      off.has(issue_type) || out.push({ issue_type, req_ids: ids.join(";"), topic, matched_text, detail });
    const vagueRe = R.vague_terms.map(t => [t, new RegExp(`(?<![\\p{L}\\p{N}_-])${esc(t)}(?![\\p{L}\\p{N}_-])`, "iu")]);
    const weakRe = word(R.weak_modals.map(esc).join("|") || "(?!)"), shallRe = word("shall"), stop = new Set(R.stopwords);

    for (const { req_id: id, requirement_text: t } of rows) {
      if (!t) { add("empty_requirement", [id], "The requirement text is empty."); continue; }
      const vague = vagueRe.filter(([, re]) => re.test(t)).map(([w]) => w).join(", ");
      if (vague) add("vague_term", [id], `Vague wording with no measurable target: ${vague}.`, vague);
      const weak = [...new Set(all(weakRe, t).map(s => s.toLowerCase()))].sort().join(", ");
      if (weak) add("weak_modal", [id], `Optional wording instead of 'shall': ${weak}.`, weak);
      const open = OPEN.flatMap(re => all(re, t)).join(", ");
      if (open) add("open_ended_list", [id], `Open-ended wording leaves the scope undefined: ${open}.`, open);
      const n = all(shallRe, t).length;
      if (n > 1) add("compound_requirement", [id], `${n} 'shall' statements in one requirement. Split it so each can be tested alone.`, `${n} x shall`);
      if (n === 0 && !weak) add("no_mandatory_verb", [id], "No 'shall'. It is unclear whether the requirement is mandatory.");
    }

    const toks = rows.map(r => new Set((r.requirement_text.toLowerCase().match(/[a-z0-9]+/g) || []).filter(w => !stop.has(w))));
    if (!off.has("near_duplicate")) for (let i = 0; i < rows.length; i++) for (let j = i + 1; j < rows.length; j++) {
      let both = 0;
      for (const w of toks[i]) if (toks[j].has(w)) both++;
      const union = toks[i].size + toks[j].size - both, score = union ? both / union : 0;
      if (score >= R.near_duplicate_threshold)
        add("near_duplicate", [rows[i].req_id, rows[j].req_id], `Word overlap ${two(score)} (threshold ${R.near_duplicate_threshold}). Likely the same requirement.`, two(score));
    }

    const corpus = rows.map(r => r.requirement_text.toLowerCase()).join(" ");
    for (const [topic, keys] of Object.entries(R.expected_topics))
      if (!keys.some(k => corpus.includes(k))) add("missing_topic", [], `No requirement mentions ${topic.replace(/_/g, " ")}.`, "", topic);

    const cmp = (a, b) => (a < b ? -1 : a > b ? 1 : 0);
    out.sort((a, b) => cmp(a.issue_type, b.issue_type) || cmp(a.req_ids, b.req_ids) || cmp(a.topic, b.topic));
    return out.map((f, i) => ({ finding_id: "F-" + String(i + 1).padStart(3, "0"), ...f }));
  }

  function parseCsv(text) {
    const rows = []; let row = [], cell = "", q = false;
    text = text.replace(/^\uFEFF/, "");
    for (let i = 0; i < text.length; i++) {
      const c = text[i];
      if (q) { if (c === '"') { if (text[i + 1] === '"') { cell += '"'; i++; } else q = false; } else cell += c; }
      else if (c === '"' && cell === "") q = true;
      else if (c === ",") { row.push(cell); cell = ""; }
      else if (c === "\n" || c === "\r") { if (c === "\r" && text[i + 1] === "\n") i++; row.push(cell); rows.push(row); row = []; cell = ""; }
      else cell += c;
    }
    if (q) throw new Error("The CSV has a quotation mark that is never closed.");
    if (cell || row.length) { row.push(cell); rows.push(row); }
    return rows.filter(r => r.some(c => c.trim()));
  }

  function checkIds(rows) {
    const seen = new Set();
    for (const r of rows) {
      if (!r.req_id) throw new Error("A requirement has no ID.");
      if (seen.has(r.req_id)) throw new Error(`The ID ${r.req_id} is used more than once. Give each requirement its own ID.`);
      seen.add(r.req_id);
    }
    return rows;
  }

  function fromCsv(text) {
    const [head = [], ...body] = parseCsv(text), names = head.map(h => h.trim().toLowerCase());
    const id = names.indexOf("req_id"), tx = names.indexOf("requirement_text");
    if (id < 0 || tx < 0) throw new Error("The CSV needs columns named req_id and requirement_text.");
    return checkIds(body.map(r => ({ req_id: (r[id] || "").trim(), requirement_text: (r[tx] || "").replace(/\s+/g, " ").trim() })));
  }

  // One requirement per line. "ID | text", "URS-001: text" and plain text all work.
  function fromText(text) {
    if (/^\uFEFF?[^\n]*\breq_id\b[^\n]*\brequirement_text\b/i.test(text)) return fromCsv(text);
    const rows = text.split(/\r?\n/).map(l => l.trim()).filter(Boolean).map(l => {
      const bar = l.match(/^(\S[^|]*?)\s+\|(?:\s+(.*))?$/) || l.match(/^([A-Za-z]{2,}[-_ ]?\d[\w.-]*?)[:.)]?\s+(.+)$/);
      return bar ? { req_id: bar[1], requirement_text: (bar[2] || "").trim() } : { req_id: "", requirement_text: l };
    });
    const used = new Set(rows.map(r => r.req_id)); let n = 0;
    for (const r of rows) if (!r.req_id) { do n++; while (used.has("REQ-" + String(n).padStart(3, "0"))); r.req_id = "REQ-" + String(n).padStart(3, "0"); }
    return checkIds(rows);
  }

  const toText = rows => rows.map(r => `${r.req_id} | ${r.requirement_text}`).join("\n");
  root.URSRules = { runChecks, all: ["vague_term", "weak_modal", "open_ended_list", "compound_requirement", "no_mandatory_verb", "empty_requirement", "near_duplicate", "missing_topic"], fromCsv, fromText, toText };
})(typeof window === "undefined" ? globalThis : window);
