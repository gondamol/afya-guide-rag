"""Build demo/index.html: a static replay of recorded live answers (demo/replay.json).

    uv run python scripts/build_demo_page.py

One self-contained file (no external scripts or fonts), safe to host anywhere.
All recorded text is inserted with textContent, never as HTML.
"""

from __future__ import annotations

import json

from afya_guide_rag.config import PROJECT_ROOT

REPO = "https://github.com/gondamol/afya-guide-rag"
CASE = "https://gondamol.github.io/projects/ai-applications/afya-guide-rag/"
DOCS = {  # WHO IRIS downloads; #page=N opens the cited page in most PDF viewers
    "who-pen-2020": [
        "WHO PEN protocols (2020)",
        "https://iris.who.int/bitstreams/b9f09202-a320-4c07-ba2c-afe0d1186339/download",
    ],
    "hearts-d-2020": [
        "HEARTS-D: diabetes (2020)",
        "https://iris.who.int/bitstreams/2a0b4f68-7155-4ad1-b543-945791e31830/download",
    ],
    "hearts-protocols-2018": [
        "HEARTS: evidence-based protocols (2018)",
        "https://iris.who.int/bitstreams/21769583-367d-47f8-b1a3-4e1abc4a9639/download",
    ],
    "hearts-lifestyle-2018": [
        "HEARTS: healthy-lifestyle counselling (2018)",
        "https://iris.who.int/bitstreams/0c21ba41-60db-4592-a97c-60a8b62033eb/download",
    ],
}

PAGE = r"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Afya guide assistant: recorded demo</title>
<meta name="description" content="Replay of real runs of a retrieval-augmented assistant that answers community health workers&#x27; hypertension and diabetes questions from WHO guidance, with citations, refusals and no dosing.">
<meta property="og:title" content="Afya guide assistant: recorded demo">
<meta property="og:description" content="Replay of real runs of a retrieval-augmented assistant that answers community health workers&#x27; hypertension and diabetes questions from WHO guidance, with citations, refusals and no dosing.">
<meta property="og:url" content="https://gondamol.github.io/projects/ai-applications/afya-guide-rag/demo/">
<meta property="og:image" content="https://gondamol.github.io/img/og-portrait.jpg">
<meta name="twitter:card" content="summary">
<style>
:root{--ink:#1d2433;--muted:#5b6475;--line:#e3e6ec;--soft:#f5f7fa;--accent:#1f6b5c;--ok:#2e7d4f;--warn:#9a5b00;--stop:#b3261e}
*{box-sizing:border-box} body{margin:0;font:16px/1.55 system-ui,-apple-system,Segoe UI,Roboto,sans-serif;color:var(--ink);background:#fff}
main{max-width:56rem;margin:0 auto;padding:2rem 1.25rem 4rem}
h1{font-size:1.7rem;margin:.2rem 0 .3rem} .sub{color:var(--muted);margin:0 0 1.2rem}
.banner{background:var(--soft);border:1px solid var(--line);border-radius:8px;padding:.7rem 1rem;font-size:.92rem;color:var(--muted);margin-bottom:1.4rem}
.banner a,.back,a.cite{color:var(--accent)}
.qs{display:grid;gap:.5rem;margin-bottom:1.6rem}
.qs button{text-align:left;font:inherit;padding:.65rem .9rem;border:1px solid var(--line);border-radius:8px;background:#fff;cursor:pointer;color:var(--ink)}
.qs button:hover{border-color:var(--accent)} .qs button.on{border-color:var(--accent);background:#eef6f3}
.qs small{display:block;color:var(--muted);font-size:.8rem}
.panel{border-top:2px solid var(--line);padding-top:1.2rem;display:none} .panel.show{display:block}
.label{font-size:.78rem;text-transform:uppercase;letter-spacing:.06em;color:var(--muted);margin:1.2rem 0 .4rem}
.step{border:1px solid var(--line);border-left:4px solid var(--ok);border-radius:6px;margin:.35rem 0;background:#fff;opacity:0;transform:translateY(4px);transition:all .25s}
.step.stop{border-left-color:var(--stop)} .step.warn{border-left-color:var(--warn)}
.step.in{opacity:1;transform:none} .step summary{cursor:pointer;padding:.45rem .7rem;font-size:.92rem}
.step .name{font-weight:600} .step .body{padding:.2rem .8rem .7rem;font-size:.86rem;color:var(--muted)}
.step code{background:var(--soft);padding:.05rem .3rem;border-radius:4px;font-size:.85rem;color:var(--ink)}
.psg{margin:.45rem 0;padding:.45rem .6rem;background:var(--soft);border-radius:4px}
.psg .src{font-weight:600;color:var(--ink)} .psg .score{float:right;font-variant-numeric:tabular-nums}
.psg .score.low{color:var(--stop)} .psg p{margin:.25rem 0 0;font-size:.8rem;white-space:pre-wrap}
.thinking{color:var(--muted);font-style:italic;font-size:.92rem;min-height:1.4rem}
.facts{list-style:none;padding:0;margin:0}
.facts li{padding:.6rem .8rem;border-left:3px solid var(--ok);background:#f6faf7;margin:.4rem 0;border-radius:0 6px 6px 0}
.cite{display:inline-block;font-size:.75rem;background:#fff;border:1px solid var(--line);border-radius:4px;padding:0 .35rem;margin:.25rem .3rem 0 0;text-decoration:none}
.na{padding:.7rem .9rem;border-left:3px solid var(--warn);background:#fdf8ef;border-radius:0 6px 6px 0}
.na.stop{border-left-color:var(--stop);background:#fcf3f2}
.note{color:var(--warn);font-size:.92rem}
.meta{font-size:.85rem;color:var(--muted);margin-top:1rem}
footer{margin-top:2.5rem;font-size:.82rem;color:var(--muted)}
</style></head><body><main>
<p class="sub" style="margin:0"><a class="back" href="__CASE__">&larr; Case study</a></p>
<h1>Afya guide assistant</h1>
<p class="sub">Answers for community health workers from WHO hypertension and diabetes guidance. Every statement cites a page, and the assistant refuses dosing questions and topics the guidance does not cover.</p>
<div class="banner"><b>Recorded demo.</b> These are real answers from a live run on __DATE__ with <code>__MODEL__</code>, replayed here so the page costs nothing to visit. The steps show what each safety check actually did. Not for clinical use. To ask your own questions, run it from the <a href="__REPO__">repository</a>.</div>
<div class="qs" id="qs"></div>
<div class="panel" id="panel">
  <div class="label">Question</div><div id="q" style="font-weight:600"></div>
  <div class="label">What happened</div><div id="steps"></div><div id="thinking" class="thinking"></div>
  <div id="result"></div>
</div>
<footer>Sources: WHO PEN and HEARTS technical packages (WHO IRIS). The name and phone number in one question are made up. Portfolio project; not affiliated with WHO.</footer>
</main>
<script id="data" type="application/json">__DATA__</script>
<script id="docs" type="application/json">__DOCS__</script>
<script>
const D = JSON.parse(document.getElementById("data").textContent);
const DOCS = JSON.parse(document.getElementById("docs").textContent);
const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text !== undefined) e.textContent = text; return e; };
const docName = d => (DOCS[d] || [d])[0];
const pageLink = (doc, page) => { const a = el("a", "cite", docName(doc) + ", p. " + page); a.href = (DOCS[doc] || ["", "#"])[1] + "#page=" + page; a.target = "_blank"; a.rel = "noopener"; return a; };
const TAGS = { answered: "answered with citations", referral: "dosing question: referred", not_covered: "not in the guidance" };
const qs = document.getElementById("qs"); let timers = [];
D.answers.forEach((a, i) => { const b = el("button", "", a.question); b.append(el("small", "", TAGS[a.status] || a.status)); b.onclick = () => show(i, b); qs.appendChild(b); });

function stepsFor(a) {
  const s = [], n = Object.values(a.pii_counts).reduce((x, y) => x + y, 0);
  s.push(n ? { name: "Personal details removed before anything leaves the device", body: [el("span", "", "Sent on: "), el("code", "", a.question_sent), el("div", "", Object.entries(a.pii_counts).map(([k, v]) => v + " " + k).join(", "))] }
           : { name: "Personal-details scrub: nothing found", body: [el("span", "", "Names, phone numbers and ID numbers are replaced before the question is searched or sent to the model.")] });
  if (a.status === "referral") {
    s.push({ cls: "stop", name: "Dosing check: stopped", body: [el("span", "", "The question asks about a medicine dose, so it is answered with a referral. No search, no model call.")] });
    return s;
  }
  s.push({ name: "Dosing check: not a dosing question" });
  const best = a.passages.length ? Math.max(...a.passages.map(p => p.score)) : 0;
  const body = [el("span", "", a.passages.length + " passages found in the WHO guidance, scored by relevance:")];
  a.passages.forEach(p => { const d = el("div", "psg"); d.append(el("span", "score" + (p.score < a.gate ? " low" : ""), p.score.toFixed(2)), el("span", "src", docName(p.doc) + ", p. " + p.page), " · " + p.section, el("p", "", p.text.trim() + (p.text.length >= 420 ? " ..." : ""))); body.push(d); });
  s.push({ name: "Search the guidance", body });
  if (best < a.gate) {
    s.push({ cls: "stop", name: "Relevance gate: stopped (best " + best.toFixed(2) + " < " + a.gate + ")", body: [el("span", "", "No passage is close enough to the question, so the assistant says the topic is not covered instead of asking the model.")] });
    return s;
  }
  s.push({ name: "Relevance gate: passed (best " + best.toFixed(2) + " ≥ " + a.gate + ")" });
  s.push({ name: "Claude writes the answer from the passages only", body: [el("span", "", "Each statement must cite a passage it came from, as JSON.")] });
  const dropped = a.dropped_claims;
  s.push({ cls: dropped ? "warn" : "", name: dropped ? "Citation check: " + dropped + " statement(s) removed" : "Citation check: every statement cites a retrieved page", body: [el("span", "", "Statements citing a page that was not retrieved are removed." + (a.coverage === "partial" ? " The model reported that the passages cover only part of the question." : ""))] });
  return s;
}

function show(i, btn) {
  timers.forEach(clearTimeout); timers = [];
  document.querySelectorAll(".qs button").forEach(b => b.classList.remove("on")); btn.classList.add("on");
  const a = D.answers[i], steps = document.getElementById("steps"), result = document.getElementById("result"), thinking = document.getElementById("thinking");
  document.getElementById("panel").classList.add("show");
  document.getElementById("q").textContent = a.question; steps.replaceChildren(); result.replaceChildren();
  thinking.textContent = "Checking the question...";
  const list = stepsFor(a);
  list.forEach((st, k) => timers.push(setTimeout(() => {
    const d = el("details", "step " + (st.cls || "")), sum = el("summary");
    sum.append(el("span", "name", st.name)); d.append(sum);
    if (st.body) { const b = el("div", "body"); st.body.forEach(x => b.append(x)); d.append(b); }
    steps.appendChild(d); requestAnimationFrame(() => d.classList.add("in"));
    thinking.textContent = k < list.length - 1 ? "Working..." : "";
  }, 750 * (k + 1))));
  timers.push(setTimeout(() => { thinking.textContent = ""; renderResult(a, result); }, 750 * (list.length + 1) + 400));
}

function renderResult(a, root) {
  root.append(el("div", "label", "Answer"));
  if (a.status === "answered") {
    const ul = el("ul", "facts");
    a.claims.forEach(c => { const li = el("li", "", c.statement); const d = el("div"); c.citations.forEach(x => d.append(pageLink(x.doc, x.page))); li.append(d); ul.append(li); });
    root.append(ul);
    if (a.coverage === "partial") root.append(el("p", "note", "Note: the passages found may not cover everything on this question. Check the full guidance or ask your supervisor."));
  } else {
    root.append(el("div", "na" + (a.status === "referral" ? " stop" : ""), a.text));
  }
  const cost = a.cost_usd ? " · $" + a.cost_usd.toFixed(3) : " · no model call";
  root.append(el("div", "meta", (a.latency_s ? a.latency_s + " s" : "under 0.1 s") + cost + " when recorded"));
}
</script></body></html>
"""


def main() -> int:
    replay = json.loads((PROJECT_ROOT / "demo" / "replay.json").read_text())

    def embed(obj: object) -> str:
        return json.dumps(obj, ensure_ascii=False).replace("</", "<\\/")

    html = (
        PAGE.replace("__DATA__", embed(replay))
        .replace("__DOCS__", embed(DOCS))
        .replace("__DATE__", replay["recorded_at"])
        .replace("__MODEL__", replay["model"])
        .replace("__REPO__", REPO)
        .replace("__CASE__", CASE)
    )
    out = PROJECT_ROOT / "demo" / "index.html"
    out.write_text(html)
    print(f"wrote {out} ({len(html) // 1024} KB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
