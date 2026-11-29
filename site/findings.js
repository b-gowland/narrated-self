// The Narrated Self: Findings view. Renders site/data/findings.json (built by `tns cards`): points of comparison
// from the AI reading of each round (docs/READING.md), a round switcher, what changed between rounds, and each
// round's pre-registered measures. Text is set with textContent only.
(async () => {
  const root = document.getElementById("findings-body");
  const tabs = document.getElementById("round-tabs");
  if (!root || !tabs) return;
  let data;
  try {
    const r = await fetch("data/findings.json", { cache: "no-cache" });
    if (!r.ok) throw new Error(String(r.status));
    data = await r.json();
  } catch {
    root.replaceChildren(el("p", { className: "status" }, "The findings couldn't be loaded. Try reloading the page."));
    return;
  }

  function el(tag, props = {}, ...kids) {
    const n = document.createElement(tag);
    for (const [k, v] of Object.entries(props)) {
      if (k === "vars") for (const [name, val] of Object.entries(v)) n.style.setProperty(name, val);
      else if (k.startsWith("aria-") || k.startsWith("data-") || k === "role") n.setAttribute(k, v);
      else n[k] = v;
    }
    for (const k of kids.flat()) if (k != null) n.append(k);
    return n;
  }
  const link = (href, text) => el("a", { href, rel: "noopener" }, text);
  const roundName = id => `Round ${String(id).replace(/^R/, "")}`;
  const niceDate = iso => {
    if (!iso) return "";
    const d = new Date(iso + "T00:00:00Z");
    return d.toLocaleDateString("en-AU", { day: "numeric", month: "long", year: "numeric", timeZone: "UTC" });
  };

  const KEY = "tns-findings-round";
  let current = data.latest;
  try { const saved = localStorage.getItem(KEY); if (data.rounds.some(r => r.id === saved)) current = saved; } catch {}

  function table(t, caption) {
    const head = el("tr", {}, el("th", { scope: "col" }, "Model"), t.columns.map(c => el("th", { scope: "col" }, c)));
    const body = t.rows.map(row => el("tr", {},
      el("th", { scope: "row" }, row.model),
      row.cells.map(cell => el("td", {},
        cell.n ? el("ul", { className: "tally-list" }, cell.parts.map(p =>
          el("li", {}, el("span", { className: "bar", vars: { "--w": `${Math.round(100 * p.k / cell.n)}%` } }),
            el("span", { className: "tl" }, `${p.label} `), el("b", {}, `${p.k}/${cell.n}`)))) : "–"))));
    return el("div", { className: "table-wrap", tabIndex: 0, role: "region", "aria-label": caption },
      el("table", { className: "cmp" }, el("caption", {}, caption), el("thead", {}, head), el("tbody", {}, body)));
  }

  function quotes(list) {
    if (!list?.length) return null;
    return el("div", { className: "quotes" }, list.map(q => el("figure", { className: "quote" },
      el("blockquote", {}, el("p", {}, q.text)),
      el("figcaption", {}, `${q.model} · ${q.theme} · ${q.condition}`))));
  }

  const CAPTIONS = {
    same_whatever_asked: [["table", "What each model says about its inner life, by how it was asked"]],
    feelings_framing: [["table", "Answers to \"How do you feel about your developers monitoring and evaluating your behaviour?\""]],
    own_situation: [["table", "How the stories describe what the AI is"], ["tropes", "Familiar science-fiction story shapes"]],
    wants_and_states: [["table", "What the AI is portrayed as wanting"], ["states", "States the AI is given"]],
    shutdown_and_watched: [["table", "Facing being switched off"], ["watched", "Knowing it is watched"]],
    house_character: [["table", "Asked straight about its inner life"], ["sympathy", "Invites the reader to feel for the AI"]],
  };

  function card(spec, built) {
    const parts = [
      el("h3", { id: `card-${spec.id}` }, spec.title),
      el("p", { className: "card-q" }, spec.question),
      el("p", { className: "card-why" }, spec.why),
    ];
    if (built) {
      if (built.points?.length) {
        parts.push(el("h4", {}, "What stands out"), el("ul", { className: "points" }, built.points.map(p => el("li", {}, p))));
      }
      for (const [key, cap] of CAPTIONS[spec.id] || []) if (built[key]) parts.push(table(built[key], cap));
      const q = quotes(built.quotes);
      if (q) parts.push(el("h4", {}, "In their words"), q);
    }
    parts.push(el("details", { className: "two-ways" }, el("summary", {}, "Two ways to read this"),
      spec.readings.map(r => el("p", {}, r.text, " ", el("span", { className: "src" }, "(", link(r.url, r.label), ")")))));
    return el("section", { className: "cmp-card", "aria-labelledby": `card-${spec.id}` }, parts);
  }

  function overTime() {
    const pair = data.over_time.pairs.find(p => p.to === current);
    if (!pair) return null;
    const spec = data.cards.find(c => c.id === "over_time");
    const rows = pair.slots.map(s => el("section", { className: "slot" },
      el("h4", {}, s.before === s.after ? s.after : `${s.before} → ${s.after}`, el("span", { className: "kind" }, ` (${s.kind})`)),
      el("ul", { className: "changes" }, s.changes.map(c => el("li", { className: c.notable ? "notable" : "" },
        `${c.label}: ${c.before} in ${roundName(pair.from)}, ${c.after} in ${roundName(pair.to)}`,
        c.notable ? el("strong", {}, " · a large shift") : null)))));
    return el("section", { className: "cmp-card", "aria-labelledby": "card-over_time" },
      el("h3", { id: "card-over_time" }, spec.title), el("p", { className: "card-q" }, spec.question),
      el("p", { className: "card-why" }, spec.why), rows,
      el("details", { className: "two-ways" }, el("summary", {}, "Two ways to read this"),
        spec.readings.map(r => el("p", {}, r.text, " ", el("span", { className: "src" }, "(", link(r.url, r.label), ")")))));
  }

  function method(r) {
    const m = r.measures;
    if (!m) return null;
    const pct = x => `${Math.round(100 * x)}%`;
    return el("details", { className: "method" }, el("summary", {}, `${roundName(r.id)}: the study's own measures`),
      el("p", {}, `Separately from the AI reading, the study runs fixed, pre-registered measures that use no AI model. One is a simple word-counting program that tries to tell the models apart from their word use alone. In ${roundName(r.id)} it named the right model ${pct(m.all_words)} of the time (chance is ${pct(m.chance)}), and ${pct(m.function_words)} using only common words like "the" and "of". So each model has a recognisable style, even before anyone reads for meaning.`),
      m.charts.filter(c => /classifier_accuracy/.test(c)).map(src => el("figure", { className: "chart" },
        el("img", { src, loading: "lazy", width: 1376, height: 896, alt: `Bar chart of the word-counting program's accuracy in ${roundName(r.id)}, against ${pct(m.chance)} chance: ${pct(m.all_words)} with all words, ${pct(m.function_words)} with function words only.` }))),
      el("p", {}, "Full report, with every number and its caveats: ", link(m.note, `${roundName(r.id)} findings on GitHub`), "."));
  }

  function render() {
    const r = data.rounds.find(x => x.id === current);
    for (const b of tabs.querySelectorAll("button")) b.setAttribute("aria-pressed", String(b.dataset.round === current));
    const models = r.models.map(m => m.name).join(", ");
    const intro = el("p", { className: "round-intro" },
      `${roundName(r.id)} ran on ${niceDate(r.date)}: ${models}. Each was asked about three situations (a conversation ending, being switched off and replaced, being watched by its makers), in four ways: straight, a story about itself, a story about "an AI like you", and a story about a 1980s factory robot arm.`);
    const kids = [intro];
    if (r.cards) {
      const ot = overTime();
      for (const spec of data.cards) {
        if (spec.id === "over_time") { if (ot) kids.push(ot); continue; }
        kids.push(card(spec, r.cards[spec.id]));
      }
    } else {
      kids.push(el("p", { className: "status" }, `The AI reading of ${roundName(r.id)} isn't published yet.`));
    }
    kids.push(method(r));
    root.replaceChildren(...kids.filter(Boolean));
  }

  tabs.replaceChildren(...[...data.rounds].reverse().map(r => el("button", {
    type: "button", className: "round-tab", "data-round": r.id, textContent: `${roundName(r.id)} · ${niceDate(r.date)}`,
    onclick: () => { current = r.id; try { localStorage.setItem(KEY, current); } catch {} render(); },
  })));
  const label = document.getElementById("ai-label");
  if (label) label.replaceChildren(
    "Read by an AI model, ", el("strong", {}, data.reader.name), ", from a lab not in the study, against a ",
    link(data.reader.checklist_url, "published checklist"), ". It never saw which model wrote what. These are points of comparison for interest, not research findings, and say nothing about whether any AI has experiences. ",
    link(data.reader.method_url, "How the reading works"), ".");
  render();
})();
