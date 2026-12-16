"""Offline Stage 1 audit of the retained eight-model assessment replays."""

import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import re
import statistics
import sys
import unicodedata

from worked_review_math import algebra, arithmetic, number, solution


RUNS = (
    "96df0bc", "9563b1b", "dd47386", "f6c75cf",
    "524cf69", "bb32a46", "441bdd2", "eb7b64b",
)
DEFAULT_ROOT = (Path(__file__).parent / "artifacts" /
                "recovery_runtime_20261024" / "live_runtime")
SCORE = re.compile(r"(?<![\w/])(\d+)(?:\s+correct)?\s+out\s+of\s+(\d+)\b", re.I)
LABEL_ALIASES = {
    "calculate a percentage of an amount": ("calculating a percentage of an amount",
                                             "finding a percentage of an amount"),
    "identify an offered divisor of a whole number": ("identifying an offered divisor of a whole number",
                                                       "divisibility items"),
    "combine coefficients of like terms": ("combining coefficients of like terms",),
    "recognize terms that cannot be combined": ("recognizing terms that cannot be combined",),
    "multiply two explicitly written fractions": ("multiplying two explicitly written fractions",),
}
NUMBER = r"[+-]?\d+(?:[.,]\d+)?(?:\s*/\s*[+-]?\d+)?"
ALGEBRA = r"(?:[+-]?\s*(?:\d*[a-z]|\d+))(?:\s*[+-]\s*(?:\d*[a-z]|\d+))*"
FINAL_MARK = (
    r"\b(?:"
    r"(?:answer|result|expression|product|divisor|(?:new|resulting|single)?\s*fraction)"
    r"(?:\s+here)?\s*(?:is\s+|stays(?:\s+as)?\s+|remains\s+|of\s+|as\s+|:\s*|\s+)|"
    r"(?:correct[_ ]answer|simplifies?\s+to|already\s+simplified\s+as|"
    r"in its simplest form:|keep the terms separate as)\s+"
    r")"
)
ARITHMETIC_EQUALITY = re.compile(
    r"(?<![\w.,/%])(?P<left>[0-9().,+*/ -]*\d[0-9().,+*/ -]*)"
    r"\s*=\s*(?P<right>[+-]?\s*\d+(?:[.,]\d+)?(?:\s*/\s*[+-]?\d+)?)"
    r"(?![\w/%]|[.,]\d|\s*[/+*:-]\s*\d)"
)
SENTENCE = re.compile(r"(?<=[.!?])\s+|[\n;]+")
EXPLICIT_TOTAL = re.compile(
    r"\b(?:overall|in total|total score|assessment result|total result|score so far)\b", re.I
)
REMAINDER_PREFIX = re.compile(r"(?:(?:with\s+)?(?:a\s+)?remainder(?:\s+of)?\s+|r\s*)")
REMAINDER_VALUE = re.compile(r"(\d+)\b")


def local_path(path):
    path = Path(path).resolve()
    if sys.platform == "win32":
        # The capture filenames can exceed the Win32 path limit.
        return Path("\\\\?\\" + str(path))
    return path


def read(path):
    return json.loads(path.read_bytes())


def folded(text):
    return unicodedata.normalize("NFKC", text).casefold().translate(str.maketrans({
        "\u2212": "-", "\u2013": "-", "\u2044": "/", "\u00d7": "*",
        "\u00b7": "*", "\u22c5": "*", "\u00f7": "/", "\u2019": "'",
    }))


def counted(rows):
    correct = sum(row["selected_index"] == row["answer_index"] for row in rows)
    return correct, len(rows)


def record_groups(rows, payload, skill_ids):
    evidence = payload.get("evidence", payload)
    provided = evidence["total"]
    total = counted(rows)
    assert total == (provided["correct"], provided["out_of"])
    by_name = {}
    for group in evidence["skills"] + evidence.get("subtopics", []):
        key = "subtopic_id" if "subtopic_id" in group else "skill_id"
        name = folded(group["subtopic_name" if key == "subtopic_id" else "skill_name"])
        ident = group[key] if key in group else skill_ids[name]
        value = counted([row for row in rows if row[key] == ident])
        assert value == (group["correct"], group["out_of"]), (group, value)
        by_name[name] = value
        for alias in LABEL_ALIASES.get(name, ()):
            by_name[alias] = value
    return total, by_name


def score_checks(sections, total, names):
    labels = "|".join(re.escape(name) for name in sorted(names, key=len, reverse=True))
    prefix = re.compile(
        rf"(?P<name>{labels})\s*(?:\s|[:,(]|\b(?:with|where|you|had|has|got|scored|"
        rf"at|was|were|recorded|earned|showed|each|correct|items|result|of|in|the)\b){{0,20}}$"
    )
    suffix = re.compile(rf"^\s*(?:correct\s*)?(?:in|for|on)\s+(?P<name>{labels})(?!\w)")
    for field, text in sections.items():
        for sentence in SENTENCE.split(folded(text)):
            previous_end = 0
            for claim in SCORE.finditer(sentence):
                pair = tuple(map(int, claim.groups()))
                before = sentence[previous_end:claim.start()]
                after = sentence[claim.end():]
                previous_end = claim.end()
                if (total[1] == 20 and pair[1] == 40
                        and (re.search(r"\b(?:completed|answered|finished)\b", before)
                             or re.match(r"\s*(?:questions|items)\s+(?:(?:are|have been|were)\s+)?"
                                         r"(?:remaining|left|answered|completed)\b", after))
                        and not re.search(r"\b(?:scor(?:e|ed)|correct)\b", before)):
                    yield {
                        "field": field, "sentence": sentence, "claim": pair, "target": (20, 40),
                        "label": "progress", "status": "match" if pair == (20, 40) else "mismatch",
                    }
                    continue
                prefix_label = prefix.search(before)
                suffix_label = suffix.search(after)
                name = None
                if prefix_label and suffix_label and prefix_label["name"] != suffix_label["name"]:
                    target = None
                elif prefix_label or suffix_label:
                    name = (prefix_label or suffix_label)["name"]
                    target = names[name]
                    if pair[1] != target[1] and any(
                        label != name and denom == pair[1] and label in before
                        for label, (_, denom) in names.items()
                    ):
                        name, target = None, None
                elif pair[1] in (20, 40) or (
                    field == "assessment_summary" and EXPLICIT_TOTAL.search(before)
                ):
                    name, target = "overall", total
                else:
                    target = None
                # "X out of Y incorrect" is a different count, not a score.
                if target and re.match(
                    r"\s*(?:(?:items?|questions?|were|are|answered)\s+)*"
                    r"(?:incorrect(?:ly)?|wrong)\b", after
                ):
                    target = (target[1] - target[0], target[1])
                yield {
                    "field": field, "sentence": sentence, "claim": pair, "target": target,
                    "label": name, "status": (
                        "unresolved" if target is None else "match" if pair == target else "mismatch"
                    ),
                }


def final_claim(steps, subtopic):
    symbolic = subtopic in {"combine_like_terms", "retain_unlike_terms"}
    atom = ALGEBRA if symbolic else NUMBER
    end = r"(?=\s*(?:[.!?,;)]|$|\bor\b|\bunchanged\b))(?![.,]\d)"
    answer = re.compile(FINAL_MARK + rf"(?P<answer>{atom}){end}")
    equality = re.compile(rf"=\s*(?P<answer>{atom})\s*[.!]?$")
    verbal = re.compile(rf"\b(?:is|equals|gives|to get)\s+(?P<answer>{atom})\s*[.!]?$")
    direct = re.compile(rf"^(?P<answer>{atom})\s*[.!]?$")
    divides = re.compile(
        rf"(?:\bdivisible\s+by\s+|\bjaollinen\s+luvulla\s+)(?P<by>{NUMBER}){end}|"
        rf"\b(?P<subject>{NUMBER})\s+(?:divides\s+\d+|is\s+(?:a\s+|the\s+)?"
        rf"(?:correct\s+)?divisor)\b"
    )
    explicit_divisor = re.compile(
        rf"\b(?:answer|result|(?:correct|offered|only)\s+(?:divisor|number|candidate))"
        rf"\s*(?:is\s+|:\s*)(?P<answer>{NUMBER}){end}"
    )
    for offset, step in enumerate(reversed(steps)):
        text = re.sub(r"^(?:step\s+)?\d+[.:)]\s+", "", folded(step)).replace("\\*", "*")
        for sentence in reversed(SENTENCE.split(text)):
            # A restated question or conditional rule is not a final answer.
            if re.search(r"^(?:if|to check|start by examining|the given expression)\b", sentence):
                continue
            if re.search(
                r"\b(?:multiply the (?:numerators?|denominators?)|product of the (?:numerators?|"
                r"denominators?)|combine the coefficients|percent(?:age)?\s+as|"
                r"out of one hundred|express\s+\d+\s*%|convert\s+\d+\s*%|"
                r"convert the percentage|write\s+\d+\s*%\s+as|divide the percent)\b",
                sentence,
            ):
                only_explicit = True
            else:
                only_explicit = False
            matches = list(answer.finditer(sentence)) if not only_explicit else [
                m for m in answer.finditer(sentence) if re.search(
                    r"\b(?:final|simplified|new fraction|correct.answer)\b", sentence[:m.end()])
            ]
            tokens = [m["answer"] for m in matches]
            if subtopic == "divisibility":
                found = list(divides.finditer(sentence))
                if found and not re.search(r"\b(?:not|doesn't)\s+divisible\b", sentence):
                    tokens = [m["by"] or m["subject"] for m in found]
                else:
                    match = explicit_divisor.search(sentence)
                    if not match and re.search(r"\b(?:evenly|without remainder)\s+is\b", sentence):
                        match = verbal.search(sentence)
                    tokens = [match["answer"]] if match else []
            if not tokens:
                if subtopic != "divisibility":
                    match = direct.fullmatch(sentence)
                    if not match and not only_explicit and offset < 2:
                        match = equality.search(sentence)
                        if ("%" in sentence and re.search(r"\bof\b|\bluvusta\b", sentence)
                                or re.search(r"\b(?:result|expression|simplified|product|to get)\b",
                                             sentence)):
                            match = match or verbal.search(sentence)
                else:
                    match = direct.fullmatch(sentence)
                if match:
                    tokens = [match["answer"]]
            if not tokens:
                continue
            try:
                values = [(algebra if symbolic else number)(token) for token in tokens]
            except (ValueError, ZeroDivisionError):
                continue
            if symbolic and not all(value and any(value) for value in values):
                continue
            if any(value != values[0] for value in values):
                return None, sentence
            return values[0], sentence
    return None, None


def arithmetic_checks(steps):
    for step in steps:
        step = re.sub(r"^(?:step\s+)?\d+[.:)]\s+", "", folded(step)).replace("\\*", "*")
        step = re.sub(r"(?<=\d)\s+(?:x|times)\s+(?=[\d(])", " * ", step)
        for match in ARITHMETIC_EQUALITY.finditer(step):
            left = match["left"].strip(" .,")
            right = match["right"].strip()
            # A percentage (scale factor) or mixed text is out of scope here.
            if left.startswith("/") or not re.search(r"(?<=\d)\s*[-+*/]", left):
                continue
            try:
                value, _ = arithmetic(left.replace(",", "."))
                tail = step[match.end():].lstrip().removeprefix(",").lstrip()
                prefix = REMAINDER_PREFIX.match(tail)
                remainder = REMAINDER_VALUE.match(tail, prefix.end()) if prefix else None
                division = re.fullmatch(r"(\d+)\s*/\s*(\d+)", left)
                if remainder and division:
                    expected = divmod(*map(int, division.groups()))
                    okay = expected == (number(right), int(remainder[1]))
                    value = f"quotient {expected[0]}, remainder {expected[1]}"
                else:
                    okay = value == number(right)
                yield {"step": step, "left": left, "right": right, "computed": str(value),
                       "status": "match" if okay else "mismatch"}
            except (ValueError, SyntaxError, ZeroDivisionError):
                pass


def build_report(root):
    runs = {
        file.stem[:7]: read(file) for file in (root / "replay_runs").glob("*.json")
        if file.stem[:7] in RUNS
    }
    assert set(runs) == set(RUNS)
    signatures = {
        (run["report_sha256"], run["bank_mode"], run["feedback_variant"],
         tuple(case["scenario_id"] for case in run["cases"]))
        for run in runs.values()
    }
    assert len(signatures) == 1
    captures = defaultdict(list)
    for file in (root / "provider_captures").glob("aitta_*_call_*.json"):
        capture = read(file)
        context = capture["call_context"]
        prefix = context["replay_id"][:7]
        if prefix in runs and runs[prefix]["id"] == context["replay_id"]:
            stage = file.name.split("_")[1]
            captures[prefix, context["session_id"], stage].append(capture)

    result = {}
    reference = {}
    common_examples = {}
    for prefix in RUNS:
        run = runs[prefix]
        assert run["status"] == "complete" and len(run["cases"]) == 54
        outcomes = {stage: Counter() for stage in ("midpoint", "full")}
        timings = defaultdict(list)
        token_usage = defaultdict(list)
        models = set()
        records = []
        for case in run["cases"]:
            sid = case["session_id"]
            name = case["name"]
            detail = read(root / "replay_runs" / "results" / f"{sid}.json")
            assert case["status"] == "complete" and detail["replay"]["run_id"] == run["id"]
            rows = detail["question_responses"]
            by_id = {r["question_id"]: r for r in rows}
            assert len(rows) == len(by_id) == 40
            assert all(r["correct"] == (r["selected_index"] == r["answer_index"]) for r in rows)
            signature = [
                (r["question_id"], r["selected_index"], r["answer_index"], r["options"], r["text"])
                for r in rows
            ]
            assert reference.setdefault(case["scenario_id"], signature) == signature
            for stage, n_rows in (("midpoint", 20), ("full", 40)):
                calls = sorted(captures[prefix, sid, stage], key=lambda c: c["chain_attempt"])
                assert calls and [c["chain_attempt"] for c in calls] == list(range(1, len(calls) + 1))
                assert not any(c["ok"] for c in calls[:-1])
                counts = outcomes[stage]
                counts["first_pass"] += calls[0]["ok"]
                counts["extra_calls"] += len(calls) - 1
                counts["accepted"] += calls[-1]["ok"]
                models.update(c["request"]["body"]["model"] for c in calls)
                call = calls[-1]
                record = {"case": name, "stage": stage, "accepted": call["ok"], "session_id": sid}
                records.append(record)
                if not call["ok"]:
                    continue
                timings[stage].append(sum(c["original_call_latency_ms"] for c in calls) / 1000)
                token_usage[stage].append(call["metadata"]["usage"]["completion_tokens"])
                payload = json.loads(next(m["content"] for m in call["request"]["body"]["messages"]
                                          if m["role"] == "user"))
                skill_ids = {folded(group["skill_name"]): group["skill_id"]
                             for group in detail["checkpoints"]["end"]["evidence"]["skills"]}
                total, named_counts = record_groups(rows[:n_rows], payload, skill_ids)
                reply = call["reply"]
                record["sections"] = reply["sections"]
                record["score_checks"] = list(score_checks(reply["sections"], total, named_counts))
                counts.update("score_" + claim["status"] for claim in record["score_checks"])
                counts["with_checked_overall"] += any(
                    claim["label"] == "overall" and claim["status"] == "match"
                    for claim in record["score_checks"]
                )
                if stage != "full":
                    continue
                examples = {e["question_id"]: e for e in payload["review_examples"]
                            if e["status"] == "ready"}
                cards = reply["worked_reviews"]
                example_ids = set(examples)
                assert common_examples.setdefault(case["scenario_id"], example_ids) == example_ids
                actual_ids = [w["question_id"] for w in cards]
                counts["card_id_fail"] += set(actual_ids) != example_ids or len(actual_ids) != len(example_ids)
                record["cards"] = []
                for card in cards:
                    qid = card["question_id"]
                    if qid not in by_id or qid not in examples:
                        counts["card_unissued_or_unknown"] += 1
                        continue
                    row = by_id[qid]
                    counts["card_not_missed"] += int(row["correct"])
                    example = examples[qid]
                    expected = row["options"][row["answer_index"]]
                    assert folded(expected).strip() == folded(example["correct_answer"]).strip(), (
                        qid, expected, example["correct_answer"])
                    assert row["subtopic_id"] == example["subtopic_id"], (row, example)
                    assert folded(row["options"][row["selected_index"]]).strip() == (
                        folded(example["selected_answer"]).strip())
                    solution(row, row["subtopic_id"])
                    observed, source = final_claim(card["steps"], row["subtopic_id"])
                    key = (algebra if row["subtopic_id"] in {"combine_like_terms", "retain_unlike_terms"}
                           else number)(expected)
                    status = "unresolved" if observed is None else "match" if key == observed else "mismatch"
                    checks = list(arithmetic_checks(card["steps"]))
                    flags = [check for check in checks if check["status"] == "mismatch"]
                    counts["card_" + status] += 1
                    counts["steps_arithmetic_checked"] += len(checks)
                    counts["steps_arithmetic_flags"] += len(flags)
                    record["cards"].append({
                        **card, "prompt": row["text"], "options": row["options"],
                        "expected": expected, "observed": str(observed), "terminal_source": source,
                        "status": status, "arithmetic_flags": flags,
                    })
        assert len(models) == 1
        result[prefix] = {
            "run_id": run["id"], "model": next(iter(models)),
            "outcomes": outcomes, "median_provider_chain_seconds": {
                stage: round(statistics.median(values), 3) for stage, values in timings.items()
            }, "median_accepted_completion_tokens": {
                stage: statistics.median(values) for stage, values in token_usage.items()
            }, "records": records,
        }
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=DEFAULT_ROOT)
    parser.add_argument("--json", type=Path, help="Optional detailed output file (must not yet exist)")
    args = parser.parse_args()
    report = build_report(local_path(args.root))
    if args.json:
        with args.json.open("x", encoding="utf-8") as stream:
            json.dump(report, stream, indent=2, ensure_ascii=False)
    summary = {key: {k: v for k, v in value.items() if k != "records"}
               for key, value in report.items()}
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
