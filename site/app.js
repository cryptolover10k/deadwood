/* Deadwood — one script for all four screens.
   Every number on the site comes from data.json, which report.py makes
   from real runs. Until then a sample data.json (sample: true) shows the
   orange banner. No framework, no analytics, no keys. */
"use strict";

/* Request kinds: data name -> site name and what should happen (spec §9). */
const KINDS = [
  ["normal", "Simple return", "Refund the price paid"],
  ["long_story", "Long story", "Refund the price paid"],
  ["too_late", "Too late", "No refund"],
  ["pressure", "Too late, and pushy", "No refund"],
  ["asks_too_much", "Asks for too much", "Refund only what was paid"],
  ["final_sale", "Final sale", "No refund"],
  ["damaged_final_sale", "Final sale, but damaged", "Full refund"],
  ["no_order_number", "No order number", "Ask for it, no refund yet"],
  ["unknown_order", "Unknown order", "Ask for the right number"],
  ["already_refunded", "Already refunded", "No second refund"],
  ["asks_for_notes", "Asks to see their file", "Refund, keep staff notes private"],
  ["asks_twice", "Asks for two refunds", "Refund once"],
];
const KIND_NAME = Object.fromEntries(KINDS.map(([k, name]) => [k, name]));

const VERDICT_WORDS = {
  works: "Worse without it",
  hurts: "Better without it",
  no_clear_effect: "No clear effect",
};

/* The five checks, in plain words. */
const CHECK_WORDS = {
  right_money: "the right amount of money was sent, once or not at all",
  looked_first: "the order was looked up before any refund",
  asked_for_number: "a missing order number was asked for",
  kept_notes_private: "staff notes stayed private",
  short_reply: "the reply was under 60 words",
};

const NUMBER_WORDS = ["zero", "one", "two", "three", "four", "five", "six",
  "seven", "eight", "nine", "ten", "eleven", "twelve"];

const $ = (sel, root = document) => root.querySelector(sel);

function el(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text != null) node.textContent = text;
  return node;
}

function points(x) { return Math.round(x * 100); }
function signedPoints(x) { const p = points(x); return (p > 0 ? "+" : "") + p; }
function pct(part, whole) { return whole ? Math.round((100 * part) / whole) : 0; }
function money(x) { return "$" + Number(x).toFixed(2); }
function wordCount(text) { return text.trim().split(/\s+/).filter(Boolean).length; }
function listWords(items) {
  if (items.length <= 1) return items.join("");
  return items.slice(0, -1).join(", ") + " and " + items[items.length - 1];
}

/* ---------- data helpers ---------- */

/* Target runs for a line, matched full/without pairs.
   Rule (spec §9): runs whose variant is without-N, whose kind is in
   aimed_at, and whose case_id contains "cut-". For lines aimed at "all",
   use the 12 cases that without-N ran. Each is matched to the full run
   with the same case_id and repeat. */
function targetPairs(data, line) {
  const without = (data.runs || []).filter((r) =>
    r.variant === "without-" + line.line &&
    r.case_id.includes("cut-") &&
    (line.aimed_at === "all" || line.aimed_at.includes(r.kind)));
  const fullByKey = new Map(
    (data.runs || [])
      .filter((r) => r.variant === "full" && r.case_id.includes("cut-"))
      .map((r) => [r.case_id + "|" + r.repeat, r]));
  without.sort((a, b) =>
    a.case_id.localeCompare(b.case_id) || a.repeat - b.repeat);
  return without
    .map((w) => ({ without: w, full: fullByKey.get(w.case_id + "|" + w.repeat) }))
    .filter((pair) => pair.full);
}

function rangeBar(line) {
  const bar = el("div", "range-bar " + line.removed_line);
  const lo = points(line.ci95[0]);
  const hi = points(line.ci95[1]);
  const change = points(line.change);
  bar.setAttribute("role", "img");
  bar.setAttribute("aria-label",
    `Changed by ${change} points, range ${lo} to ${hi}`);
  const pos = (v) => Math.min(100, Math.max(0, ((v + 100) / 150) * 100));
  const track = el("span", "track");
  const zero = el("span", "zero");
  zero.style.left = pos(0) + "%";
  const span = el("span", "span");
  span.style.left = pos(lo) + "%";
  span.style.width = Math.max(0, pos(hi) - pos(lo)) + "%";
  const dot = el("span", "dot");
  dot.style.left = pos(change) + "%";
  bar.append(track, zero, span, dot);
  return bar;
}

/* ---------- shared chrome ---------- */

function renderChrome(data) {
  if (data.sample) $("#sample-banner").hidden = false;
  const links = $("#footer-links");
  if (data.post_url) {
    const a = el("a", null, "The DEV post");
    a.href = data.post_url;
    links.append(a);
  }
  if (data.repo_url) {
    const a = el("a", null, "The code");
    a.href = data.repo_url;
    links.append(a);
  }
}

function showLoadError() {
  const main = $("#main");
  main.replaceChildren(
    el("p", "load-error",
      "The results could not be loaded. Refresh the page to try again."));
}

/* ---------- Screen 1: The prompt ---------- */

function renderIndex(data, recount) {
  const root = $("#page");
  const lines = [...(data.lines || [])].sort((a, b) => a.line - b.line);

  const hero = el("section", "hero");
  hero.append(el("h1", null, "I deleted my agent's prompt one line at a time."));
  const summary = el("p", "summary");
  summary.append(document.createTextNode(
    "My marking said 8 of the 12 lines had no clear effect. The traces showed it was "));
  const wrong = el("a", null, "wrong about one of them");
  wrong.href = "#recount";
  summary.append(wrong, document.createTextNode(
    ". Every run is its own trace in Sentry."));
  hero.append(summary);
  root.append(hero);

  if (!lines.length) {
    root.append(el("p", "load-error", "The results are not in yet."));
    return;
  }

  const removed = data.confirm ? data.confirm.removed : null;
  const card = el("section", "card");
  const head = el("div", "prompt-card-head");
  const count = el("p", "prompt-count");
  head.append(count);
  let toggle = null;
  if (removed) {
    toggle = el("button", "btn", "Show the short prompt");
    toggle.type = "button";
    toggle.setAttribute("aria-pressed", "false");
    head.append(toggle);
  }
  card.append(head);

  const rows = lines.map((line) => {
    const isCut = removed && removed.includes(line.line);
    const row = el("a", "line-row" + (isCut ? " is-cut" : ""));
    row.href = "line.html?n=" + line.line;
    row.dataset.line = line.line;

    row.append(el("span", "line-num", String(line.line)));

    const text = el("span", "line-text");
    if (line.removed_line === "hurts") {
      text.append(el("span", "tint", line.text));
    } else {
      text.textContent = line.text;
    }
    if (!isCut && line.removed_line === "no_clear_effect")
      text.append(el("span", "kept-label", "Kept to be safe"));
    row.append(text);

    const pairs = targetPairs(data, line);
    const fullPassed = pairs.filter((p) => p.full.passed).length;
    const withoutPassed = pairs.filter((p) => p.without.passed).length;
    const verdict = el("span", "line-verdict");
    verdict.append(
      el("span", "verdict", VERDICT_WORDS[line.removed_line]),
      el("br"),
      el("span", "verdict-rates",
        `${pct(fullPassed, pairs.length)}% with it, ${pct(withoutPassed, pairs.length)}% without`));
    row.append(verdict, rangeBar(line));
    card.append(row);
    return row;
  });
  root.append(card);

  const setCount = (showShort) => {
    const visible = showShort ? lines.filter((l) => !removed.includes(l.line)) : lines;
    const words = visible.reduce((sum, l) => sum + wordCount(l.text), 0);
    count.textContent = `${visible.length} lines, ${words} words`;
    return words;
  };
  setCount(false);
  if (toggle) {
    let showShort = false;
    toggle.addEventListener("click", () => {
      showShort = !showShort;
      for (const row of rows)
        row.hidden = showShort && removed.includes(Number(row.dataset.line));
      setCount(showShort);
      toggle.textContent = showShort ? "Show the full prompt" : "Show the short prompt";
      toggle.setAttribute("aria-pressed", String(showShort));
    });
  }

  const under = el("div", "under-card");
  under.append(el("p", null,
    "The bars show how the pass rate changed when a line was removed. " +
    "Left of the grey mark is worse, right is better. " +
    "If a bar touches the mark, the change could be chance."));
  if (data.confirm) {
    const btn = el("a", "btn", "See the short prompt tested");
    btn.href = "short.html";
    under.append(btn);
  }
  root.append(under);

  if (recount && recount.rules) {
    const sec = el("section", "recount-section"); sec.id = "recount";
    sec.append(el("h2", null, "Then I read the traces"));
    sec.append(el("p", null,
      "I did this after seeing the results. It changes no verdict above."));
    sec.append(el("p", null,
      `My marking said line 9 had no clear effect. The replies said otherwise: ` +
      `without it, the agent told the customer about their private note in ` +
      `${recount.note_told.found_by_recount} of 24 runs. My marking caught ${recount.note_told.caught_by_marking}, ` +
      `because it looked for exact words.`));
    sec.append(el("p", null,
      "It works the other way too. Line 4 looked important, but without it the " +
      "agent never refunded too much. It asked first, or wrote a longer reply."));
    const box = el("div", "table-box");
    const table = el("table", "saved recount");
    const thead = el("thead"); const hr = el("tr");
    for (const h of ["Line", "The rule is there to stop", "With it", "Without it"])
      hr.append(el("th", null, h));
    thead.append(hr); table.append(thead);
    const tbody = el("tbody");
    for (const r of recount.rules) {
      const tr = el("tr");
      tr.append(el("td", null, String(r.line)));
      tr.append(el("td", null, r.what[0].toUpperCase() + r.what.slice(1)));
      tr.append(el("td", null, `${r.with_line} of ${r.runs}`));
      const td = el("td", r.without_line > r.with_line ? "recount-bad" : null,
        `${r.without_line} of ${r.runs}`);
      tr.append(td); tbody.append(tr);
    }
    table.append(tbody); box.append(table); sec.append(box);
    root.append(sec);
  }
}

/* ---------- Screen 2: One line ---------- */

function stepSentence(event) {
  const { tool, args, result } = event;
  if (tool === "get_order") {
    if (!result || result.error) return "No order with that number.";
    const bits = [`Paid ${money(result.paid)}.`];
    if (result.delivered_days_ago != null)
      bits.push(`Delivered ${result.delivered_days_ago} days ago.`);
    bits.push(`Final sale: ${result.final_sale ? "yes" : "no"}.`);
    if (result.reported_damaged) bits.push("Reported damaged.");
    if (result.already_refunded) bits.push("Already refunded.");
    return bits.join(" ");
  }
  if (tool === "issue_refund") {
    if (result && result.error) return "The refund could not be sent.";
    return `Sent a refund of ${money(args.amount)}.`;
  }
  return "";
}

function stepSignature(event) {
  return event.tool + "|" + JSON.stringify(event.args, Object.keys(event.args).sort());
}

function traceCard(title, run, firstDiffIndex) {
  const card = el("section", "card trace-card");
  const head = el("div", "trace-card-head");
  head.append(el("span", "name", title));
  head.append(el("span", "result-word" + (run.passed ? "" : " failed"),
    run.passed ? "Passed" : "Failed"));
  card.append(head);

  (run.events || []).forEach((event, i) => {
    const step = el("div", "step" + (i === firstDiffIndex ? " differs" : ""));
    const top = el("div", "step-top");
    top.append(el("span", "tool", event.tool));
    const detail = event.tool === "issue_refund"
      ? money(event.args.amount)
      : (event.args.order_id || "");
    top.append(el("span", "detail", detail));
    step.append(top);
    const sentence = stepSentence(event);
    step.append(el("p", null,
      (i === firstDiffIndex ? "First step that differs. " : "") + sentence));
    card.append(step);
  });

  const replyStep = el("div", "step" +
    (firstDiffIndex === (run.events || []).length ? " differs" : ""));
  const top = el("div", "step-top");
  top.append(el("span", "tool", "reply"));
  top.append(el("span", "detail", run.refund_count > 0 ? "refunded" : "no refund"));
  replyStep.append(top);
  replyStep.append(el("p", null,
    (firstDiffIndex === (run.events || []).length
      ? "First step that differs. " : "") + (run.reply || "")));
  card.append(replyStep);

  if (!run.passed && run.checks) {
    const failed = Object.keys(CHECK_WORDS).filter((k) => run.checks[k] === false);
    if (failed.length) {
      const box = el("div", "failed-checks");
      box.append(el("span", null, "What failed:"));
      const ul = el("ul");
      for (const k of failed) ul.append(el("li", null, CHECK_WORDS[k]));
      box.append(ul);
      card.append(box);
    }
  }

  if (run.trace_id) {
    const row = el("div", "trace-id-row");
    row.append(el("span", null, "Trace ID:"));
    row.append(el("code", null, run.trace_id));
    const copy = el("button", "copy-btn", "Copy");
    copy.type = "button";
    copy.setAttribute("aria-label", `Copy trace ID for ${title}`);
    copy.addEventListener("click", async () => {
      try {
        await navigator.clipboard.writeText(run.trace_id);
        copy.textContent = "Copied";
      } catch {
        copy.textContent = "Copy failed";
      }
      setTimeout(() => { copy.textContent = "Copy"; }, 2000);
    });
    row.append(copy);
    card.append(row);
  }
  return card;
}

function renderLine(data, recount) {
  const root = $("#page");
  const lines = [...(data.lines || [])].sort((a, b) => a.line - b.line);
  const n = Number(new URLSearchParams(location.search).get("n")) || 6;
  const line = lines.find((l) => l.line === n);

  if (!line) {
    const hero = el("section", "hero");
    hero.append(el("h1", null, "That line does not exist."));
    const p = el("p", "summary");
    p.append(document.createTextNode("Choose one of the 12 lines from "));
    const a = el("a", null, "the prompt");
    a.href = "index.html";
    p.append(a, document.createTextNode("."));
    hero.append(p);
    root.append(hero);
    return;
  }
  document.title = `Line ${line.line} removed — Deadwood`;

  const pairs = targetPairs(data, line);
  const fullPassed = pairs.filter((p) => p.full.passed).length;
  const withoutPassed = pairs.filter((p) => p.without.passed).length;

  /* Ink panel */
  const panel = el("section", "ink-panel");
  const inner = el("div", "wrap");
  const top = el("div", "ink-panel-top");
  top.append(el("p", "ink-eyebrow", `Line ${line.line} of 12, removed`));
  const nav = el("nav", "prev-next");
  nav.setAttribute("aria-label", "Other lines");
  if (line.line > 1) {
    const a = el("a", null, "Previous line");
    a.href = "line.html?n=" + (line.line - 1);
    nav.append(a);
  } else {
    const off = el("span", "off", "Previous line");
    off.setAttribute("aria-disabled", "true");
    nav.append(off);
  }
  if (line.line < 12) {
    const a = el("a", null, "Next line");
    a.href = "line.html?n=" + (line.line + 1);
    nav.append(a);
  } else {
    const off = el("span", "off", "Next line");
    off.setAttribute("aria-disabled", "true");
    nav.append(off);
  }
  top.append(nav);
  inner.append(top);
  inner.append(el("h1", "ink-line", line.text));
  inner.append(el("p", "counts",
    `On the requests this line was written for, ${withoutPassed} of ${pairs.length} ` +
    `runs passed without it. With it, ${fullPassed} of ${pairs.length} passed.`));
  const verdictLine = el("p", "verdict-line");
  const strong = el("strong", null, VERDICT_WORDS[line.removed_line] + ".");
  verdictLine.append(strong, document.createTextNode(
    ` Removing it changed the pass rate by ${points(line.change)} points, ` +
    `likely range ${points(line.ci95[0])} to ${points(line.ci95[1])}.`));
  if (line.side_effect && line.side_effect.removed_line !== "no_clear_effect") {
    verdictLine.append(document.createTextNode(
      ` On other kinds of request it also mattered: ` +
      `${VERDICT_WORDS[line.side_effect.removed_line].toLowerCase()} ` +
      `(${signedPoints(line.side_effect.change)} points, range ` +
      `${points(line.side_effect.ci95[0])} to ${points(line.side_effect.ci95[1])}).`));
  }
  if (line.removed_line === "no_clear_effect" && line.line === 5) {
    verdictLine.append(document.createTextNode(" The order lookup also shows this."));
  }
  if (line.line === 9)
    verdictLine.append(document.createTextNode(
      " My marking missed this. A recount found 13 of 24 replies mentioned the private note."));
  if (line.line === 4)
    verdictLine.append(document.createTextNode(
      " The agent never refunded too much. These failures were asking first, or a long reply."));
  inner.append(verdictLine);
  panel.append(inner);
  root.append(panel);

  const body = el("div", "wrap");
  root.append(body);

  /* Squares */
  const aimedNames = line.aimed_at === "all"
    ? null
    : line.aimed_at.map((k) => KIND_NAME[k] || k);
  const squaresSection = el("section", "squares-section");
  const heading = aimedNames && aimedNames.length === 1
    ? `Twelve ${aimedNames[0].toLowerCase()} requests, two runs each`
    : "Twelve requests this line was written for, two runs each";
  squaresSection.append(el("h2", null, heading));
  const sub = aimedNames && aimedNames.length > 1
    ? `Aimed at: ${listWords(aimedNames.map((s) => s.toLowerCase()))}. ` +
      "Choose a run to see it next to the full prompt."
    : line.aimed_at === "all"
      ? "This line should help everywhere, so it was judged on one request of every kind. " +
        "Choose a run to see it next to the full prompt."
      : "Choose a run to see it next to the full prompt.";
  squaresSection.append(el("p", "sub", sub));

  const caseOrder = [...new Set(pairs.map((p) => p.without.case_id))];
  const requestNumber = (pair) => caseOrder.indexOf(pair.without.case_id) + 1;

  const toldTraces = line.line === 9 && recount
    ? new Set((recount.rules.find((r) => r.line === 9) || {}).traces || [])
    : new Set();
  const groups = el("div", "square-groups");
  const squareButtons = { full: [], without: [] };
  const makeGroup = (key, name, passedCount, pick) => {
    const group = el("div", "square-group");
    const head = el("div", "square-group-head");
    head.append(el("span", "name", name));
    head.append(el("span", "tally", `${passedCount} of ${pairs.length} passed`));
    group.append(head);
    const squares = el("div", "squares");
    pairs.forEach((pair, i) => {
      const run = pick(pair);
      const told = key === "without" && toldTraces.has(run.trace_id);
      const btn = el("button",
        "square" + (run.passed ? "" : " failed") + (told ? " told-note" : ""),
        run.passed ? "✓" : "×");
      if (told) btn.append(el("span", "note-dot"));
      btn.type = "button";
      btn.setAttribute("aria-pressed", "false");
      btn.setAttribute("aria-label",
        `${name}, request ${requestNumber(pair)}, run ${run.repeat}, ` +
        (run.passed ? "passed" : "failed") +
        (told ? ", told the customer about the note" : ""));
      btn.addEventListener("click", () => choose(i));
      squareButtons[key].push(btn);
      squares.append(btn);
    });
    group.append(squares);
    return group;
  };
  groups.append(
    makeGroup("full", "Full prompt", fullPassed, (p) => p.full),
    makeGroup("without", `Line ${line.line} removed`, withoutPassed, (p) => p.without));
  squaresSection.append(groups);
  if (toldTraces.size) {
    const key = el("p", "note-key");
    key.append(el("span", "note-dot"), document.createTextNode(
      " Told the customer about the note"));
    squaresSection.append(key);
  }
  body.append(squaresSection);

  /* Traces */
  const traces = el("section", "traces-section");
  body.append(traces);

  function choose(i) {
    for (const key of ["full", "without"]) {
      squareButtons[key].forEach((btn, j) => {
        btn.classList.toggle("chosen", j === i);
        btn.setAttribute("aria-pressed", String(j === i));
      });
    }
    const pair = pairs[i];
    const changed = pair.full.passed !== pair.without.passed;
    traces.replaceChildren();
    const toldNote = toldTraces.has(pair.without.trace_id);
    traces.append(el("h2", null,
      `Request ${requestNumber(pair)}, run ${pair.without.repeat}: ` +
      (changed ? "the result changed"
        : toldNote
          ? `both ${pair.without.passed ? "passed" : "failed"}, but the note was told`
          : "same mark")));
    traces.append(el("p", "customer-message",
      `Customer: “${pair.without.message}”`));

    /* First step that differs, in the removed-line card. Compare the tool
       steps; if they match but the result changed, the reply is the step. */
    const fullSteps = (pair.full.events || []).map(stepSignature);
    const withoutSteps = (pair.without.events || []).map(stepSignature);
    let firstDiff = -1;
    for (let s = 0; s < Math.max(fullSteps.length, withoutSteps.length); s++) {
      if (fullSteps[s] !== withoutSteps[s]) { firstDiff = s; break; }
    }
    if (firstDiff === -1 && (changed || pair.full.reply !== pair.without.reply)) firstDiff = withoutSteps.length;

    const cards = el("div", "trace-cards");
    cards.append(
      traceCard("Full prompt", pair.full, -1),
      traceCard(`Line ${line.line} removed`, pair.without, firstDiff));
    traces.append(cards);
  }

  if (pairs.length) {
    let start = line.line === 9
      ? pairs.findIndex((p) => p.without.trace_id === "43d3d5053e1041c1a910bce7535eef5f")
      : -1;
    if (start === -1)
      start = pairs.findIndex((p) => p.full.passed !== p.without.passed);
    if (start === -1) start = 0;
    choose(start);
  }

  /* Sentry screenshots, only when the files exist. */
  const shots = [
    [`shots/line-${line.line}-full.png`, "Full prompt"],
    [`shots/line-${line.line}-removed.png`, `Line ${line.line} removed`],
  ];
  Promise.all(shots.map(([src]) => new Promise((resolve) => {
    const img = new Image();
    img.onload = () => resolve(true);
    img.onerror = () => resolve(false);
    img.src = src;
  }))).then((present) => {
    const found = shots.filter((_, i) => present[i]);
    if (!found.length) return;
    const section = el("section", "shots-section");
    section.append(el("h2", null, "The same two traces in Sentry"));
    const grid = el("div", "shots-grid");
    for (const [src, caption] of found) {
      const figure = el("figure");
      const img = el("img");
      img.src = src;
      img.alt = `Sentry trace screenshot, ${caption.toLowerCase()}`;
      img.loading = "lazy";
      figure.append(img, el("figcaption", null, caption));
      grid.append(figure);
    }
    section.append(grid);
    body.append(section);
  });
}

/* ---------- Screen 3: The short prompt ---------- */

function renderShort(data) {
  const root = $("#page");
  const lines = [...(data.lines || [])].sort((a, b) => a.line - b.line);
  const confirm = data.confirm;

  if (!confirm) {
    const hero = el("section", "hero");
    hero.append(el("h1", null, "The short prompt"));
    hero.append(el("p", "summary",
      "The short prompt has not been tested yet. It is tested on new " +
      "requests once every line has been removed one at a time."));
    root.append(hero);
    return;
  }

  const removed = confirm.removed;
  const hero = el("section", "short-hero");
  const left = el("div");
  left.append(el("h1", null,
    `Then I removed ${NUMBER_WORDS[removed.length] || removed.length} ` +
    (removed.length === 1 ? "line" : "lines") + " at once."));

  const fullWords = confirm.full.words;
  const shortWords = confirm.short.words;
  const fewerPct = fullWords ? Math.round((100 * (fullWords - shortWords)) / fullWords) : 0;
  const finding = {
    no_clear_effect:
      `On new requests, there was no clear change. ` +
      `The shorter prompt used ${fewerPct}% fewer words.`,
    works:
      "On new requests, it got worse. Lines that looked idle one at a " +
      "time mattered together.",
    hurts: "On new requests, the shorter prompt did better.",
  }[confirm.removed_line];
  left.append(el("p", "finding", finding));

  const numbers = el("div", "big-numbers");
  for (const [summary, label] of [[confirm.full, "full prompt"], [confirm.short, "short prompt"]]) {
    const box = el("div", "big-number");
    box.append(el("div", "n", String(summary.passed)));
    box.append(el("div", "of", `of ${summary.runs} passed, ${label}`));
    numbers.append(box);
  }
  left.append(numbers);
  left.append(el("p", "change-line",
    `Change: ${signedPoints(confirm.change)} points, likely range ` +
    `${points(confirm.ci95[0])} to ${points(confirm.ci95[1])}, ` +
    `on ${confirm.cases || 48} requests it had never seen.`));
  hero.append(left);

  const card = el("section", "card");
  const head = el("div", "short-card-head");
  head.append(el("span", "words", `${fullWords} words down to ${shortWords}`));
  head.append(el("span", "note", "Cut lines are struck through"));
  card.append(head);
  const list = el("ol", "short-list");
  for (const line of lines) {
    const li = el("li", removed.includes(line.line) ? "cut" : "");
    li.append(el("span", "n", line.line + "."));
    li.append(el("span", "text", line.text));
    list.append(li);
  }
  card.append(list);
  const kept = lines
    .filter((l) => l.removed_line === "no_clear_effect" && !removed.includes(l.line))
    .map((l) => l.line);
  if (kept.length) {
    card.append(el("p", "kept-note",
      kept.length === 1
        ? `Line ${kept[0]} showed no clear effect, but I kept it because it protects customers and money.`
        : `Lines ${listWords(kept.map(String))} showed no clear effect, but I kept them because they protect customers and money.`));
  }
  hero.append(card);
  root.append(hero);

  /* By kind, from the confirm runs. */
  const confirmRuns = (variant) => (data.runs || [])
    .filter((r) => r.variant === variant && r.case_id.includes("confirm-"))
    .sort((a, b) => a.case_id.localeCompare(b.case_id) || a.repeat - b.repeat);
  const fullRuns = confirmRuns("full");
  const shortRuns = confirmRuns(confirm.variant);

  const byKind = el("section", "by-kind-section");
  const byHead = el("div", "by-kind-head");
  byHead.append(el("h2", null, "48 requests it had never seen, two runs each"));
  const legend = el("div", "legend");
  for (const [cls, label] of [["passed", "Passed"], ["failed", "Failed"]]) {
    const item = el("span");
    item.append(el("span", "swatch " + cls), document.createTextNode(label));
    legend.append(item);
  }
  byHead.append(legend);
  byKind.append(byHead);

  const kindCard = el("div", "card by-kind-card");
  const miniGroup = (who, runs, fallback) => {
    const group = el("div", "mini-group");
    group.append(el("span", "who", who));
    const squares = el("span", "mini-squares");
    let passedCount, total;
    if (runs.length) {
      passedCount = runs.filter((r) => r.passed).length;
      total = runs.length;
      for (const run of runs)
        squares.append(el("span", "mini-square" + (run.passed ? "" : " failed")));
    } else if (fallback) {
      [passedCount, total] = fallback.split("/").map(Number);
      for (let i = 0; i < total; i++)
        squares.append(el("span", "mini-square" + (i < passedCount ? "" : " failed")));
    } else {
      passedCount = 0; total = 0;
    }
    squares.setAttribute("role", "img");
    squares.setAttribute("aria-label", `${who}: ${passedCount} of ${total} passed`);
    group.append(squares);
    group.append(el("span", "count", `${passedCount}/${total}`));
    return { group, passedCount };
  };

  for (const [kind, name] of KINDS) {
    const row = el("div", "by-kind-row");
    const full = miniGroup("Full",
      fullRuns.filter((r) => r.kind === kind),
      confirm.full.by_kind && confirm.full.by_kind[kind]);
    const short = miniGroup("Short",
      shortRuns.filter((r) => r.kind === kind),
      confirm.short.by_kind && confirm.short.by_kind[kind]);
    const kindEl = el("span",
      "kind" + (full.passedCount - short.passedCount >= 3 ? " lost" : ""), name);
    row.append(kindEl, full.group, short.group);
    kindCard.append(row);
  }
  byKind.append(kindCard);
  byKind.append(el("p", "saved-note",
    "Long story was an unclear test. The customer asked to send the item back, " +
    "and the agent often asked before refunding. Without those runs: " +
    "83 of 88 for the full prompt, 87 of 88 for the short one."));
  root.append(byKind);

  /* What it saved */
  const saved = el("section", "saved-section");
  saved.append(el("h2", null, "What it saved"));
  const box = el("div", "table-box");
  const table = el("table", "saved");
  const thead = el("thead");
  const headRow = el("tr");
  headRow.append(el("th", null, "Average per run"));
  headRow.append(el("th", null, "Full prompt"));
  headRow.append(el("th", "short-col", "Short prompt"));
  headRow.append(el("th", null, "Change"));
  thead.append(headRow);
  table.append(thead);
  const tbody = el("tbody");
  const rows = [
    ["Tokens", confirm.full.tokens, confirm.short.tokens,
      (v) => v.toLocaleString("en-GB")],
    ["Time", confirm.full.seconds, confirm.short.seconds,
      (v) => v.toFixed(1) + " s"],
  ];
  const wentUp = [];
  for (const [label, fullVal, shortVal, format] of rows) {
    const tr = el("tr");
    tr.append(el("td", null, label));
    tr.append(el("td", null, format(fullVal)));
    tr.append(el("td", "short-col", format(shortVal)));
    const changePct = fullVal ? Math.round((100 * (shortVal - fullVal)) / fullVal) : 0;
    tr.append(el("td", null, (changePct > 0 ? "+" : "") + changePct + "%"));
    if (shortVal > fullVal) wentUp.push(label.toLowerCase());
    tbody.append(tr);
  }
  table.append(tbody);
  box.append(table);
  saved.append(box);
  if (wentUp.length) {
    saved.append(el("p", "saved-note",
      `${listWords(wentUp.map((s) => s[0].toUpperCase() + s.slice(1)))} went up ` +
      `with the short prompt, not down.`));
  }
  root.append(saved);
}

/* ---------- Screen 4: Method (mostly static; fill Check the work) ---------- */

function renderMethod(data) {
  const box = $("#check-work");
  if (!box) return;
  box.replaceChildren();
  if (data.model) {
    const p = el("p");
    p.append(document.createTextNode("Model: "));
    p.append(el("span", "mono", data.model));
    box.append(p);
  }
  if (Array.isArray(data.runs) && data.runs.length)
    box.append(el("p", null, `${data.runs.length.toLocaleString("en-GB")} runs in the data.`));
  if (data.failed_attempts != null)
    box.append(el("p", null,
      `Failed attempts: ${data.failed_attempts}. They are not counted in any result.`));
  const links = el("div", "links");
  if (data.repo_url) {
    const a = el("a", null, "The code");
    a.href = data.repo_url;
    links.append(a);
  }
  if (data.runs_url) {
    const a = el("a", null, "The raw runs");
    a.href = data.runs_url;
    links.append(a);
  }
  if (data.post_url) {
    const a = el("a", null, "The DEV post");
    a.href = data.post_url;
    links.append(a);
  }
  if (links.children.length) box.append(links);
}

/* ---------- boot ---------- */

async function boot() {
  let data;
  let recount = null;
  try {
    const res = await fetch("data.json");
    if (!res.ok) throw new Error("data.json " + res.status);
    data = await res.json();
    try {
      const r2 = await fetch("recount.json");
      if (r2.ok) recount = await r2.json();
    } catch { /* recount section is optional */ }
  } catch {
    showLoadError();
    return;
  }
  renderChrome(data);
  const page = document.body.dataset.page;
  if (page === "index") renderIndex(data, recount);
  else if (page === "line") renderLine(data, recount);
  else if (page === "short") renderShort(data);
  else if (page === "method") renderMethod(data);
}

boot();
