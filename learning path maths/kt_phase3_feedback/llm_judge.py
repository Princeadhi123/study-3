"""LLM-as-a-judge for the Stage 2 educator review, asked exactly as educators were.

Each judge model receives, as text, what the hosted educator app
(educator_study_app.py, packet v7, protocol v5) shows a reviewer for one case,
in the same order and with the same wording, labels, help texts and options
taken from educator_study_rubric.py:

  intro -> case label and tier -> assessment evidence (all 40 items)
  -> assessment results -> Draft A and Draft B in full -> three ratings per
  draft -> overall preference -> worked-review comparison per item (with
  optional flags) -> practice evaluation (focus, item choice, difficulty)
  -> worked-example selection (keep or replace; KT estimate numbers hidden,
  as in the current app) -> optional note.

The content graph module is asked once per model (--graph), as in the app.
Answers use the educators' answer keys and pass the same validation
(validate_answers / validate_graph_answers). Draft order is counterbalanced
with the educators' side_order() rule, reviewer code "judge:<model>".

Calls go through the repository's Snowflake connection (.env). Output, kept
out of Git with the educator data:
  educator_review_results/llm_judge_<model>.json
Re-running skips cases already judged.

    python llm_judge.py --model claude-opus-5-5 --dry-run --cases 3
    python llm_judge.py --model claude-opus-5-5 --cases 1-32 --graph
"""

import argparse
import hashlib
import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import educator_study_rubric as R
from educator_study_store import side_order

HERE = Path(__file__).resolve().parent
DEFAULT_PACKET = HERE / "artifacts" / "stage2_educator_packet_v7.json"
OUT_DIR = HERE / "educator_review_results"
PROMPT_VERSION = "llm_judge_mirror_app_v2"
MAX_TOKENS = 12000
SHOW_WORKED_EXAMPLE_ESTIMATES = False   # as in the current educator app

PERSONA = ("You are an experienced mathematics educator taking part in a research "
           "study as an expert reviewer. You are using the same review instrument as "
           "the other educator reviewers. Answer every question with your own "
           "professional judgment.")


def reviewer_code(model: str) -> str:
    return f"judge:{model}"


def _opts(options) -> str:
    return "; ".join(f'"{value}" = {label}' for value, label in options)


def _fmt(value) -> str:
    return f"{value:.3f}" if isinstance(value, (int, float)) else str(value)


# ------------------------------------------------------------------ case text
def _evidence(case: dict) -> str:
    lines = ["## Assessment evidence (all 40 items)", "Topic totals:"]
    lines += [f"- {t['label']}: {t['correct']} / {t['out_of']}" for t in case.get("topics") or []]
    lines += ["Subtopic totals:"]
    lines += [f"- {s['label']}: {s['correct']} / {s['out_of']}" for s in case.get("subtopics") or []]
    lines += ["Items (Item | Prompt | Options | Selected | Keyed | Correct | Topic | Subtopic):"]
    for r in case.get("responses") or []:
        lines.append(f"{r['position']} | {r.get('prompt')} | {' / '.join(map(str, r.get('options') or []))} | "
                     f"{r.get('selected')} | {r.get('correct_answer')} | {'yes' if r.get('correct') else 'no'} | "
                     f"{r.get('topic')} | {r.get('subtopic')}")
    return "\n".join(lines)


def _results(case: dict) -> str:
    total = case.get("total") or {}
    lines = ["## End feedback | question-first", "### Your assessment results",
             f"Overall: {total.get('correct')} of {total.get('out_of')} correct on this assessment.",
             "Topic results for this assessment (Topic | Result | What this topic covers):"]
    lines += [f"- {t['label']} | {t['correct']} of {t['out_of']} correct | {t.get('description') or ''}"
              for t in case.get("topics") or []]
    return "\n".join(lines)


def _card(card: dict) -> str:
    heading = card.get("heading") or f"Worked review example — item {card.get('position')}"
    lines = [f"#### {heading}", str(card.get("prompt") or "")]
    lines += [f"- {o}" for o in card.get("options") or []]
    lines.append(f"Your selected answer: {card.get('selected')}")
    if card.get("socratic_prompt"):
        lines += ["Think first:", card["socratic_prompt"]]
    if card.get("option_contrast"):
        lines += ["Point to consider:", card["option_contrast"]]
    for n, hint in enumerate(card.get("progressive_hints") or [], 1):
        lines.append(f"[Show hint {n}] {hint}")
    steps = card.get("steps") or []
    lines.append("[Reveal answer and worked steps]" if steps else "[Reveal recorded correct answer]")
    lines.append(f"Correct answer: {card.get('correct_answer')}")
    lines += [f"{n}. {s}" for n, s in enumerate(steps, 1)]
    if card.get("reasoning_question"):
        lines.append(f"Explain your reasoning: {card['reasoning_question']}")
    return "\n".join(lines)


def _practice_item(item: dict) -> str:
    lines = [f"#### {item.get('heading') or 'Practice activity'}"]
    if item.get("relationship"):
        lines.append(item["relationship"])
    if item.get("message") and not (item.get("status") == "selected" and item.get("relationship")):
        lines.append(item["message"])
    for key in ("skill", "prompt"):
        if item.get(key):
            lines.append(str(item[key]))
    lines += [f"- {o}" for o in item.get("options") or []]
    if item.get("instruction"):
        lines.append(item["instruction"])
    if item.get("key_answer"):
        lines.append(f"Keyed answer: {item['key_answer']} (shown for educator review; learners do not see it)")
    return "\n".join(lines)


def _draft(draft: dict) -> str:
    parts = [f"#### {s.get('title', '')}\n{s.get('text', '')}" for s in draft.get("sections") or []]
    cards = draft.get("cards") or []
    if cards:
        parts += [_card(c) for c in cards]
        parts.append("(Explain your approach first. Use a hint if needed, then reveal the worked explanation.)")
    else:
        parts.append("(No worked-example cards in this draft.)")
    practice = draft.get("practice") or []
    parts += [_practice_item(p) for p in practice] or ["(No separate practice in this draft.)"]
    if cards:
        parts.append("(English display wording is a draft translation; original text is preserved.)")
    return "\n\n".join(parts)


def _pool_item(c: dict, selected: bool) -> str:
    band = "In band (0.40–0.80 target)" if c.get("in_band") else "Outside band (excluded by policy)"
    return (f"[{'System selection' if selected else 'Candidate'}] {c.get('subtopic') or ''} | "
            f"KT estimate {_fmt(c.get('estimate'))} | {band}\n"
            f"  {c.get('prompt') or ''}\n  Options: {' / '.join(map(str, c.get('options') or []))}\n"
            f"  Keyed answer: {c.get('key_answer') or ''} (learners do not see it)")


def _kt_item(row: dict, estimate, selected: bool) -> str:
    title = (f"[KT selection] Item {row.get('position')}" if selected
             else f"[Alternative — item {row.get('position')}]")
    est = f" | KT estimate {_fmt(estimate)}" if SHOW_WORKED_EXAMPLE_ESTIMATES else ""
    return (f"{title}{est} | Selected: {row.get('selected')}\n  {row.get('prompt') or ''}\n"
            f"  Options: {' / '.join(map(str, row.get('options') or []))}\n"
            f"  Learner selected: {row.get('selected')} · Keyed answer: {row.get('correct_answer')}")


# ------------------------------------------------------------- case questions
def build_case(case: dict, model: str):
    """Return (prompt, json schema, (mode shown as A, mode shown as B), keymap)."""
    order = side_order(reviewer_code(model), case["priority"])
    q, props = [], {}
    n = [0]

    def ask(text, schema):
        n[0] += 1
        qid = f"q{n[0]:02d}"
        q.append(f"{qid}. {text}")
        props[qid] = schema
        return qid

    enum = lambda values: {"type": "string", "enum": list(values)}
    keymap = {}   # qid -> educator answer key (or ("flags", key))

    q.append("### Rate Draft A and Draft B (rate each on its own merits before choosing)")
    for side in ("a", "b"):
        for f in R.END_FIELDS:
            qid = ask(f"Draft {side.upper()} — {f.label}. {f.help} Options: {_opts(f.options)}",
                      enum(v for v, _ in f.options))
            keymap[qid] = f"end.{side}.{f.id}"
    q.append("### Draft comparison\n" + R.SECTION_TEXT["pair"])
    for f in R.PAIR_FIELDS:
        qid = ask(f"{f.label} {f.help} Options: {_opts(f.options)}", enum(v for v, _ in f.options))
        keymap[qid] = f"pair.{f.id}"

    positions = R.card_positions(case)
    if positions:
        q.append("### Worked review comparison\n" + R.SECTION_TEXT["card"])
        for p in positions:
            qid = ask(f"Worked review — item {p}: Which draft's worked review is more useful for this learner? "
                      f"Consider the guiding question, the hints, and the worked steps as a whole. "
                      f"Options: {_opts(R.CARD_PREF_OPTIONS)}", enum(v for v, _ in R.CARD_PREF_OPTIONS))
            keymap[qid] = R.card_pref_key(p)
            qid = ask(f"Worked review — item {p}: Optional problem flags (leave empty when both are acceptable). "
                      f"A list chosen from: {_opts(R.CARD_FLAG_OPTIONS)}",
                      {"type": "array", "items": enum(v for v, _ in R.CARD_FLAG_OPTIONS)})
            keymap[qid] = ("flags", R.card_flags_key(p))

    practice_text = []
    entries = R.evaluated_practice_entries(case)
    if entries:
        q.append("### Practice evaluation\n" + R.SECTION_TEXT["practice"])
        for e in entries:
            cands = e.get("candidates") or []
            sel = next((i for i, c in enumerate(cands) if c.get("selected")), None)
            block = [f"#### {e.get('heading') or 'Practice activity'}"]
            if sel is not None:
                block.append(_pool_item(cands[sel], True))
            else:
                block.append("System decision: no practice item was selected — every candidate fell outside the target band.")
            alts = [(i, c) for i, c in enumerate(cands) if not c.get("selected")]
            if alts:
                block.append("Candidates the system scored:" if sel is None else "Candidates not selected:")
                block += [f"(use_{i}) " + _pool_item(c, False) for i, c in alts]
            elif sel is None:
                block.append("No practice candidates were available for this focus.")
            practice_text.append("\n".join(block))
            qid = ask(f"[{e.get('heading')}] Is {e.get('topic') or 'this focus'} an appropriate practice focus "
                      f"for this learner? Options: {_opts(R.PRACTICE_FOCUS_OPTIONS)}",
                      enum(v for v, _ in R.PRACTICE_FOCUS_OPTIONS))
            keymap[qid] = R.practice_focus_key(e)
            picks = R.practice_pick_options(e)
            if picks:
                labels = {}
                if "keep" in picks and sel is not None:
                    labels["keep"] = "Keep the system selection — " + (cands[sel].get("prompt") or "")
                for i, c in enumerate(cands):
                    if not c.get("selected"):
                        labels[f"use_{i}"] = "Use instead: " + (c.get("prompt") or "")
                labels["none"] = R.PRACTICE_NONE_LABEL
                labels["defer"] = R.KT_DEFER_LABEL
                ordered = ([v for v in ("keep",) if v in picks]
                           + sorted((v for v in picks if v.startswith("use_")), key=lambda v: int(v[4:]))
                           + [v for v in ("none", "defer") if v in picks])
                qid = ask(f"[{e.get('heading')}] Which practice item would you use for this learner? "
                          f"Options: {_opts((v, labels[v]) for v in ordered)}", enum(ordered))
                keymap[qid] = R.practice_pick_key(e)
            if e.get("prompt"):
                qid = ask(f"[{e.get('heading')}] How well does this item's difficulty fit this learner? "
                          f"Options: {_opts(R.PRACTICE_DIFFICULTY_OPTIONS)}",
                          enum(v for v, _ in R.PRACTICE_DIFFICULTY_OPTIONS))
                keymap[qid] = R.practice_difficulty_key(e)

    kt_text = []
    if case.get("kt"):
        q.append("### Worked-example selection\n" + R.SECTION_TEXT["kt"]
                 + ("" if SHOW_WORKED_EXAMPLE_ESTIMATES else "\nKT estimate numbers are not shown in this section."))
        by_pos = {r["position"]: r for r in case["responses"]}
        for e in case["kt"]:
            selected = e.get("selected_position")
            cands = sorted(e.get("candidates") or [], key=lambda c: c["position"])
            block = [f"#### {e.get('subtopic')}"]
            if selected in by_pos:
                prob = next((c["probability"] for c in cands if c["position"] == selected), None)
                block.append(_kt_item(by_pos[selected], prob, True))
            alts = [c for c in cands if c["position"] != selected]
            if alts:
                block.append("Alternatives:")
                block += [_kt_item(by_pos[c["position"]], c.get("probability"), False)
                          for c in alts if c["position"] in by_pos]
            kt_text.append("\n".join(block))
            options = ([str(selected)] if selected is not None else []) + \
                      [str(c["position"]) for c in alts] + ["none", "defer"]
            labels = {str(selected): f"Keep item {selected} (KT selection)"}
            labels.update({str(c["position"]): f"Use item {c['position']} instead" for c in alts})
            labels["none"], labels["defer"] = R.KT_NONE_LABEL, R.KT_DEFER_LABEL
            qid = ask(f"[{e.get('subtopic')}] Would you use the same worked example? "
                      f"Options: {_opts((v, labels[v]) for v in options)}", enum(options))
            keymap[qid] = R.kt_choice_key(e)

    q.append("### Note")
    qid = ask(f"{R.NOTE_LABEL} (Optional: an empty string is allowed; at most a few sentences.)",
              {"type": "string"})
    keymap[qid] = "note"

    prompt = "\n\n".join([
        PERSONA,
        "## Instructions shown to every reviewer\n" + "\n".join(f"- {line}" for line in R.INTRO),
        f"## Case: {case.get('label')}\nTier: {case.get('tier')}",
        _evidence(case),
        _results(case),
        R.SECTION_TEXT["end"] + "\nWorked reviews are compared side by side further down; you may want to "
        "read them before finalising these ratings.",
        "=== DRAFT A ===\n" + _draft(case["end"][order[0]]),
        "=== DRAFT B ===\n" + _draft(case["end"][order[1]]),
        ("## Practice evaluation material\n" + "\n\n".join(practice_text)) if practice_text else "",
        ("## Worked-example selection material\n" + "\n\n".join(kt_text)) if kt_text else "",
        "## Questions (answer every question; use exactly one of the listed option values)\n" + "\n".join(q),
        "Answer with one JSON object whose keys are the question ids (q01, q02, ...). Output the JSON object only.",
    ])
    schema = {"type": "object", "additionalProperties": False,
              "required": list(props), "properties": props}
    return prompt, schema, order, keymap


def to_answers(reply: dict, keymap: dict, case: dict) -> dict:
    answers = {}
    for qid, key in keymap.items():
        value = reply.get(qid)
        if isinstance(key, tuple):
            if value:
                answers[key[1]] = sorted(set(value))
        elif key == "note":
            if str(value or "").strip():
                answers["note"] = str(value).strip()[:3000]
        else:
            answers[key] = value
    R.validate_answers(answers, case)
    return answers


# ---------------------------------------------------------------- graph module
def build_graph(graph: dict):
    q, props, keymap, n = [], {}, {}, [0]

    def ask(text, schema, key):
        n[0] += 1
        qid = f"q{n[0]:02d}"
        q.append(f"{qid}. {text}")
        props[qid], keymap[qid] = schema, key

    blocks = ["## Item groupings"]
    for g in graph["groups"]:
        rows = "\n".join(f"  {i['position']} | {i['prompt']} | {' / '.join(map(str, i['options']))} | {i['correct_answer']}"
                         for i in g["items"])
        blocks.append(f"### {g['subtopic']}\nTopic: {g['topic']}\n  Item | Prompt | Options | Keyed\n{rows}")
        ask(f"Do these items belong together under {g['subtopic']}? Options: {_opts(R.GRAPH_GROUP_OPTIONS)}",
            {"type": "string", "enum": [v for v, _ in R.GRAPH_GROUP_OPTIONS]}, R.graph_group_key(g))
        ask(f"[{g['subtopic']}] Flag items that do not belong (optional; a list of item numbers as strings, "
            f"empty when none). Allowed: {', '.join(str(i['position']) for i in g['items'])}",
            {"type": "array", "items": {"type": "string", "enum": [str(i["position"]) for i in g["items"]]}},
            ("flags", R.graph_flag_key(g)))
    blocks.append("## Proposed support links\nRead each as: the first concept supports learning or performing "
                  "the second. These links are drafts pending review, not verified prerequisites.")
    for link in graph["links"]:
        blocks.append(f"### {link['source_label']} → {link['target_label']}\n"
                      f"Rationale recorded in the graph: {link['rationale']}")
        ask(f"{link['source_label']} → {link['target_label']}: Is this support relation pedagogically sensible? "
            f"Options: {_opts(R.GRAPH_LINK_OPTIONS)}",
            {"type": "string", "enum": [v for v, _ in R.GRAPH_LINK_OPTIONS]}, R.graph_link_key(link))
    ask(f"{R.GRAPH_NOTE_LABEL} (Optional: an empty string is allowed.)", {"type": "string"}, R.GRAPH_NOTE_KEY)
    prompt = "\n\n".join([
        PERSONA,
        "## Instructions shown to every reviewer\n" + "\n".join(f"- {line}" for line in R.INTRO),
        "## Content graph review\n" + R.SECTION_TEXT["graph"],
        "\n\n".join(blocks),
        "## Questions (answer every question; use exactly the listed values)\n" + "\n".join(q),
        "Answer with one JSON object whose keys are the question ids. Output the JSON object only.",
    ])
    return prompt, {"type": "object", "additionalProperties": False,
                    "required": list(props), "properties": props}, keymap


def graph_answers(reply: dict, keymap: dict, graph: dict) -> dict:
    answers = {}
    for qid, key in keymap.items():
        value = reply.get(qid)
        if isinstance(key, tuple):
            if value:
                answers[key[1]] = sorted(set(value), key=int)
        elif key == R.GRAPH_NOTE_KEY:
            if str(value or "").strip():
                answers[key] = str(value).strip()[:3000]
        else:
            answers[key] = value
    R.validate_graph_answers(answers, graph)
    return answers


# ------------------------------------------------------------------- running
def _parse_cases(spec: str, cases: list[dict]) -> list[dict]:
    wanted = set()
    for part in spec.split(","):
        lo, _, hi = part.partition("-")
        wanted |= set(range(int(lo), int(hi or lo) + 1))
    return [c for c in sorted(cases, key=lambda c: c["priority"]) if c["priority"] in wanted]


def _generator(model: str):
    from aitta_generator import DEFAULT_ENV_PATH, _read_root_env
    from snowflake_generator import _CONFIG_ERROR, _ENV_KEYS, SnowflakeGenerator
    values = _read_root_env(DEFAULT_ENV_PATH, _ENV_KEYS, _CONFIG_ERROR)
    values.update({k: os.environ[k] for k in _ENV_KEYS if k in os.environ})
    return SnowflakeGenerator(values.get("SNOWFLAKE_PAT", ""), values.get("SNOWFLAKE_ACCOUNT_HOST", ""), model,
                              warehouse=values.get("SNOWFLAKE_WAREHOUSE", "COMPUTE_WH"),
                              role=values.get("SNOWFLAKE_ROLE"), timeout=900)


def _call(generator, model, prompt, schema, attempts=2):
    body = {"model": model, "max_tokens": MAX_TOKENS,
            "messages": [{"role": "user", "content": prompt}],
            "response_format": {"type": "json", "schema": schema}}
    last = None
    for _ in range(attempts):
        try:
            reply = generator._request(body)
            return reply, json.loads(reply["choices"][0]["message"]["content"])
        except Exception as exc:  # retried once, then reported
            last = exc
    raise last


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--model", required=True)
    ap.add_argument("--cases", default="1-32", help="e.g. 1-32 or 2,5,9; empty string for none")
    ap.add_argument("--graph", action="store_true", help="also ask the one-time graph module")
    ap.add_argument("--packet", type=Path, default=DEFAULT_PACKET)
    ap.add_argument("--out", type=Path)
    ap.add_argument("--dry-run", action="store_true", help="print the first prompt; no model call")
    args = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")

    packet = json.loads(args.packet.read_text(encoding="utf-8"))
    cases = _parse_cases(args.cases, packet["cases"]) if args.cases else []
    if args.dry_run:
        prompt, schema, order, _ = build_case(cases[0], args.model) if cases else (*build_graph(packet["graph_review"])[:2], None, None)
        print(prompt)
        print(f"\n[A = {order}; about {len(prompt) // 4} prompt tokens; {len(schema['properties'])} questions]")
        return

    out = args.out or OUT_DIR / f"llm_judge_{args.model}.json"
    out.parent.mkdir(exist_ok=True)
    result = (json.loads(out.read_text(encoding="utf-8")) if out.exists() else {
        "packet_id": packet["packet_id"], "protocol": packet["protocol"],
        "reviewer_code": reviewer_code(args.model), "model": args.model,
        "prompt_version": PROMPT_VERSION, "worked_example_estimates_shown": SHOW_WORKED_EXAMPLE_ESTIMATES,
        "rubric_sha256": hashlib.sha256(Path(R.__file__).read_bytes()).hexdigest(),
        "responses": []})
    if result["packet_id"] != packet["packet_id"] or result["model"] != args.model \
            or result.get("prompt_version") != PROMPT_VERSION:
        sys.exit(f"{out} belongs to another packet, model or prompt version")
    done = {r["case_id"] for r in result["responses"]}
    generator = _generator(args.model)

    def save():
        result["responses"].sort(key=lambda r: r["priority"])
        out.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")

    jobs = [("case", c) for c in cases if c["id"] not in done]
    if args.graph and R.GRAPH_CASE_ID not in done:
        jobs.append(("graph", None))
    for kind, case in jobs:
        start = time.monotonic()
        label = "graph" if kind == "graph" else f"case {case['priority']:02d}"
        try:
            if kind == "graph":
                prompt, schema, keymap = build_graph(packet["graph_review"])
                reply, parsed = _call(generator, args.model, prompt, schema)
                answers = graph_answers(parsed, keymap, packet["graph_review"])
                entry = {"case_id": R.GRAPH_CASE_ID, "priority": 0}
            else:
                prompt, schema, order, keymap = build_case(case, args.model)
                reply, parsed = _call(generator, args.model, prompt, schema)
                answers = to_answers(parsed, keymap, case)
                entry = {"case_id": case["id"], "priority": case["priority"],
                         "side_order": {"a": order[0], "b": order[1]}}
        except Exception as exc:
            cause = exc.__cause__ or exc.__context__ or exc
            print(f"{label}: FAILED ({type(exc).__name__}: {exc}; cause: {type(cause).__name__}: {str(cause)[:200]})",
                  flush=True)
            continue
        entry.update({"answers": answers, "saved_at": datetime.now(timezone.utc).isoformat(),
                      "seconds": round(time.monotonic() - start, 1),
                      "usage": reply.get("usage"), "served_model": reply.get("model")})
        result["responses"].append(entry)
        save()
        print(f"{label}: ok ({entry['seconds']}s, {len(answers)} answers)", flush=True)
    print(f"{len(result['responses'])} saved -> {out}")


if __name__ == "__main__":
    main()
