"""Private read-only reviewer app for the Stage 2 educator study.

Run: streamlit run educator_study_app.py
The app renders saved draft feedback from a generated packet and stores
rubric responses.

* Local mode (no secrets configured): reviewers pick their name from a list
  and responses go to a SQLite file outside the git checkout. No network
  calls.
* Hosted mode (Streamlit Community Cloud): ``.streamlit/secrets.toml`` (or
  the Cloud "Secrets" box) supplies ``database_url`` (Supabase Postgres),
  ``[reviewer_codes]`` (one access code per reviewer) and ``admins``
  (reviewers who may download everyone's responses). See
  HOSTED_DEPLOYMENT.md.
"""

import hashlib
import hmac
import json
import os
import re
from html import escape
from pathlib import Path

import streamlit as st

import educator_study_rubric as rubric_module
from educator_study_rubric import (
    CARD_FLAG_OPTIONS,
    CARD_PREF_OPTIONS,
    END_FIELDS,
    GRAPH_CASE_ID,
    GRAPH_GROUP_OPTIONS,
    GRAPH_LINK_OPTIONS,
    GRAPH_NOTE_KEY,
    GRAPH_NOTE_LABEL,
    INTRO,
    KT_DEFER_LABEL,
    KT_NONE_LABEL,
    NOTE_LABEL,
    PAIR_FIELDS,
    PRACTICE_DIFFICULTY_OPTIONS,
    PRACTICE_NONE_LABEL,
    PRACTICE_FOCUS_OPTIONS,
    PROTOCOL,
    SECTION_TEXT,
    card_flags_key,
    card_positions,
    card_pref_key,
    case_complete,
    evaluated_practice_entries,
    graph_complete,
    graph_flag_key,
    graph_group_key,
    graph_link_key,
    kt_choice_key,
    practice_difficulty_key,
    practice_focus_key,
    practice_pick_key,
    practice_pick_options,
    validate_answers,
    validate_graph_answers,
)
from educator_study_store import (
    DATABASE_URL_ENV,
    DB_ENV,
    DEFAULT_DB,
    REVIEWERS,
    STORE_ERRORS,
    ResponseStore,
    open_store,
    side_order,
)

HERE = Path(__file__).resolve().parent
DEFAULT_PACKET = HERE / "artifacts" / "stage2_educator_packet_v7.json"
PACKET_ENV = "STUDY3_EDUCATOR_PACKET"

ANSWER_FIELD_KEYS = (
    [f"end.{side}.{field.id}" for side in ("a", "b") for field in END_FIELDS]
    + [f"pair.{field.id}" for field in PAIR_FIELDS]
)

# Blind re-rating of the worked-example choice (KT estimates hidden). Saved
# under case id RERATE_PREFIX + case id, so original answers are untouched.
RERATE_PREFIX = "rerate::"
RERATE_KT_TEXT = (
    "Knowledge Tracing estimates are hidden in this re-rating. For each focus, "
    "would you keep the system's item or use another? Only items with a "
    "checked solution are listed. The recorded response does not reveal the "
    "learner's reasoning.")

_MD_SPECIALS = re.compile(r"([\\`*_{}\[\]()#+.!|<>~-])")


def _esc(text) -> str:
    """Escape markdown so packet strings render as plain text."""
    return _MD_SPECIALS.sub(r"\\\1", str(text))


def _body(text: str) -> None:
    st.markdown(_esc(text).replace('\n', '  \n'))


def _html_text(value) -> str:
    return escape(str(value)).replace("\n", "<br>")


def _details(label: str, content: str) -> str:
    return f"<details><summary>{escape(label)}</summary>{content}</details>"


def _load_packet(path: Path) -> dict:
    packet = json.loads(Path(path).read_text(encoding="utf-8"))
    if packet.get("protocol") != PROTOCOL:
        raise ValueError(
            f"packet protocol {packet.get('protocol')!r} does not match "
            f"rubric protocol {PROTOCOL!r}")
    rubric_sha = hashlib.sha256(
        Path(rubric_module.__file__).read_text(
            encoding="utf-8").encode("utf-8")).hexdigest()
    if packet.get("rubric_sha256") != rubric_sha:
        raise ValueError(
            "packet rubric_sha256 does not match the installed "
            "educator_study_rubric.py; rebuild the packet or use the "
            "matching dataset")
    cases = packet.get("cases")
    if not isinstance(cases, list) or not cases:
        raise ValueError("packet contains no cases")
    if not packet.get("packet_id"):
        raise ValueError("packet has no packet_id")
    return packet


def _joined(values) -> str:
    return " / ".join(str(value) for value in values)


def _fmt_estimate(value) -> str:
    return f"{value:.3f}" if isinstance(value, (int, float)) else str(value)


def _response_rows(responses) -> list[dict]:
    return [{
        "Item": entry.get("position"),
        "Prompt": entry.get("prompt"),
        "Options": _joined(entry.get("options") or []),
        "Selected": entry.get("selected"),
        "Keyed": entry.get("correct_answer"),
        "Correct": "yes" if entry.get("correct") else "no",
        "Topic": entry.get("topic"),
        "Subtopic": entry.get("subtopic"),
    } for entry in responses]


def _render_options(options) -> None:
    items = list(options or [])
    if not items:
        return
    st.markdown("\n".join(f"- {_esc(option)}" for option in items))


def _render_question(row: dict, estimate=None) -> None:
    _body(row.get("prompt") or "")
    for option in row.get("options") or []:
        st.text(f"    option: {option}")
    st.text(f"Learner selected: {row.get('selected')} · "
            f"Keyed answer: {row.get('correct_answer')}")
    if estimate is not None:
        st.text(f"Knowledge Tracing estimate: {_fmt_estimate(estimate)}")


def _render_item_options(row: dict, highlight=None, color="#3d9df3") -> None:
    """Options as compact visual chips, highlighting the learner selection."""
    marked = row.get("selected") if highlight is None else highlight
    chips = "".join(
        f"<span style='display:inline-block;padding:0.15rem 0.55rem;"
        f"margin:0.12rem 0.25rem 0.12rem 0;border:1px solid "
        f"{color if option == marked else '#4d5561'};"
        f"border-radius:999px;background:"
        f"{color + '2e' if option == marked else 'transparent'}"
        f"'>{_html_text(option)}</span>"
        for option in row.get("options") or [])
    st.html(f"<div>{chips}</div>")


def _render_pool_item(candidate: dict, selected: bool) -> None:
    """Compact card for one practice candidate: keyed answer is highlighted."""
    with st.container(border=True):
        top = st.columns((3.1, 1.35, 1.6))
        with top[0]:
            if selected:
                st.markdown("**System selection**")
            else:
                st.markdown("**Candidate**")
            if candidate.get("subtopic"):
                st.caption(_esc(candidate["subtopic"]))
        with top[1]:
            st.metric("KT estimate", _fmt_estimate(candidate.get("estimate")))
        with top[2]:
            if candidate.get("in_band"):
                st.markdown("**In band**")
                st.caption("0.40–0.80 target")
            else:
                st.markdown("Outside band")
                st.caption("excluded by policy")
        st.markdown(f"**{_esc(candidate.get('prompt') or '')}**")
        _render_item_options(candidate, highlight=candidate.get("key_answer"),
                             color="#34a853")
        st.caption(f"Keyed answer: {_esc(candidate.get('key_answer') or '')} "
                   "(highlighted; learners do not see it)")


def _render_kt_item(row: dict, estimate, selected: bool,
                    show_estimate: bool = True) -> None:
    """Compact candidate card for the worked-item comparison."""
    with st.container(border=True):
        top = st.columns((3.1, 1.35, 1.2) if show_estimate else (3.1, 1.2))
        with top[0]:
            if selected:
                st.markdown("**KT selection**")
                st.caption(f"Item {row.get('position')}")
            else:
                st.markdown(f"**Alternative — item {_esc(row.get('position'))}**")
        if show_estimate:
            with top[1]:
                st.metric("KT estimate",
                          _fmt_estimate(estimate) if estimate is not None else "—")
        with top[-1]:
            st.metric("Selected", row.get("selected"))
        st.markdown(f"**{_esc(row.get('prompt') or '')}**")
        _render_item_options(row)
        st.caption(f"Learner selected: {row.get('selected')} · "
                   f"Keyed answer: {row.get('correct_answer')}")


def _render_card(card: dict) -> None:
    with st.container(border=True):
        heading = card.get("heading") or (
            f"Worked review example \u2014 item {card.get('position')}")
        st.markdown(f"#### {_esc(heading)}")
        _body(card.get("prompt") or "")
        _render_options(card.get("options") or [])
        st.text(f"Your selected answer: {card.get('selected')}")
        if card.get("socratic_prompt"):
            st.markdown("**Think first**")
            _body(card["socratic_prompt"])
        if card.get("option_contrast"):
            st.markdown("**Point to consider**")
            _body(card["option_contrast"])
        hints = card.get("progressive_hints") or []
        hint_html = ""
        for number, text in reversed(list(enumerate(hints, 1))):
            hint_html = _details(
                f"Show hint {number}",
                f"<p>{_html_text(text)}</p>{hint_html}")
        steps = card.get("steps") or []
        solution_label = ("Reveal answer and worked steps" if steps
                          else "Reveal recorded correct answer")
        inner = (f"<p>Correct answer: "
                 f"{_html_text(card.get('correct_answer'))}</p>")
        if steps:
            inner += ("<ol>" + "".join(
                f"<li>{_html_text(step)}</li>" for step in steps) + "</ol>")
        if card.get("reasoning_question"):
            inner += (f"<p>Explain your reasoning: "
                      f"{_html_text(card['reasoning_question'])}</p>")
        solution_html = _details(solution_label, inner)
        st.html(hint_html + solution_html)


def _render_practice(item: dict) -> None:
    st.markdown(f"#### {_esc(item.get('heading') or 'Practice activity')}")
    if item.get("relationship"):
        _body(item["relationship"])
    if item.get("message") and not (
            item.get("status") == "selected" and item.get("relationship")):
        _body(item["message"])
    if item.get("skill"):
        st.caption(_esc(item["skill"]))
    if item.get("prompt"):
        _body(item["prompt"])
    _render_options(item.get("options") or [])
    if item.get("instruction"):
        _body(item["instruction"])
    if item.get("key_answer"):
        st.caption(f"Keyed answer: {_esc(item['key_answer'])} "
                   "(shown for educator review; learners do not see it)")


def _render_draft(draft: dict, include_cards: bool = True) -> None:
    for section in draft.get("sections") or []:
        st.markdown(f"#### {_esc(section.get('title', ''))}")
        _body(section.get("text", ""))
    cards = draft.get("cards") or []
    if include_cards and cards:
        for card in cards:
            _render_card(card)
        st.caption("Explain your approach first. Use a hint if needed, "
                   "then reveal the worked explanation.")
    elif cards:
        st.caption("This draft's worked reviews are shown side by side in "
                   "the comparison section below.")
    else:
        st.caption("No worked-example cards in this draft.")
    practice = draft.get("practice") or []
    if practice:
        for item in practice:
            _render_practice(item)
    else:
        st.caption("No separate practice in this draft.")
    if cards:
        st.caption("English display wording is a draft translation; "
                   "original text is preserved.")


def _render_assessment_results(case: dict) -> None:
    st.markdown("#### Your assessment results")
    total = case.get("total") or {}
    st.markdown(f"**Overall: {_esc(total.get('correct'))} of "
                f"{_esc(total.get('out_of'))} correct on this "
                f"assessment.**")
    st.markdown("**Topic results for this assessment**")
    rows = case.get("topics") or []
    if rows:
        table_rows = [{
            "Topic": row.get("label"),
            "Result": f"{row.get('correct')} of {row.get('out_of')} correct",
            "What this topic covers": row.get("description"),
        } for row in rows]
        st.table(table_rows, border="horizontal", width="stretch")


def _render_evidence(case: dict, ns: str) -> None:
    topic_rows = [{"Topic": row.get("label"),
                   "Correct": row.get("correct"),
                   "Out of": row.get("out_of")}
                  for row in case.get("topics") or []]
    subtopic_rows = [{"Subtopic": row.get("label"),
                      "Correct": row.get("correct"),
                      "Out of": row.get("out_of")}
                     for row in case.get("subtopics") or []]
    responses = case.get("responses") or []
    with st.expander("Assessment evidence (all 40 items)"):
        if topic_rows:
            st.caption("Topic totals")
            st.dataframe(topic_rows, hide_index=True, width="stretch")
        if subtopic_rows:
            st.caption("Subtopic totals")
            st.dataframe(subtopic_rows, hide_index=True, width="stretch")
        st.dataframe(_response_rows(responses),
                     hide_index=True, width="stretch")
        position = st.selectbox(
            "Read a full assessment question",
            options=[row["position"] for row in responses],
            index=None,
            format_func=lambda p: f"Item {p}",
            key=f"{ns}::evidence_item",
        )
        if position is not None:
            row = next(r for r in responses
                       if r["position"] == position)
            _render_question(row)


def _save_answers(store: ResponseStore, packet_id: str, reviewer_code: str,
                  case: dict, updated: dict) -> None:
    try:
        validate_answers(updated, case)
    except ValueError as exc:
        st.error(f"Not saved: {exc}")
        return
    try:
        store.save(packet_id, reviewer_code, case["id"], case["priority"],
                   updated)
    except STORE_ERRORS as exc:
        st.error(f"Could not save your responses: {exc}")
        return
    st.rerun()


def _field_widget(ns: str, answer_key: str, field, saved_answers: dict) -> None:
    key = f"{ns}::{answer_key}"
    saved = saved_answers.get(answer_key)
    if key not in st.session_state and saved not in (None, ""):
        st.session_state[key] = saved
    if field.options:
        labels = dict(field.options)
        st.selectbox(
            field.label,
            options=[value for value, _ in field.options],
            index=None,
            format_func=lambda value, mapping=labels: mapping.get(value, value),
            help=field.help,
            key=key,
        )
    else:
        st.text_area(field.label, help=field.help, max_chars=3000, key=key)


def _kt_choice_options(entry: dict) -> list[str]:
    selected = entry.get("selected_position")
    alternatives = sorted(c["position"] for c in entry.get("candidates") or []
                          if c["position"] != selected)
    options = [str(selected)] if selected is not None else []
    return options + [str(p) for p in alternatives] + ["none", "defer"]


def _render_kt_review(case: dict, ns: str, saved_answers: dict,
                      show_estimates: bool = True) -> None:
    entries = case.get("kt") or []
    if not entries:
        st.caption("No worked example was selected for this case.")
        return
    st.subheader("Worked-example selection")
    st.caption(SECTION_TEXT["kt"] if show_estimates else RERATE_KT_TEXT)
    by_position = {row["position"]: row for row in case["responses"]}
    for entry in entries:
        st.markdown(f"**{_esc(entry.get('subtopic'))}**")
        selected = entry.get("selected_position")
        candidates = sorted(entry.get("candidates") or [],
                            key=lambda c: c["position"])
        selected_row = by_position.get(selected)
        selected_candidate = next(
            (c for c in candidates if c["position"] == selected), None)
        if selected_row is not None:
            _render_kt_item(selected_row,
                            (selected_candidate or {}).get("probability"), True,
                            show_estimates)
        alternative_candidates = [c for c in candidates if c["position"] != selected]
        if alternative_candidates:
            st.caption("Alternatives")
            for index in range(0, len(alternative_candidates), 2):
                columns = st.columns(2)
                for column, candidate in zip(columns, alternative_candidates[index:index + 2]):
                    with column:
                        row = by_position.get(candidate["position"])
                        if row is not None:
                            _render_kt_item(row, candidate.get("probability"),
                                            False, show_estimates)
        answer_key = kt_choice_key(entry)
        key = f"{ns}::{answer_key}"
        alternatives = sorted(c["position"] for c in candidates
                              if c["position"] != selected)
        options = _kt_choice_options(entry)
        saved = saved_answers.get(answer_key)
        if key not in st.session_state and saved in options:
            st.session_state[key] = saved
        labels = {str(selected): f"Keep item {selected} (KT selection)"}
        labels.update({str(p): f"Use item {p} instead"
                       for p in alternatives})
        labels["none"] = KT_NONE_LABEL
        labels["defer"] = KT_DEFER_LABEL
        st.selectbox(
            "Would you use the same worked example?",
            options=options,
            index=None,
            format_func=lambda value, m=labels: m.get(value, value),
            key=key,
        )


def _restore_widget(ns: str, answer_key: str, saved_answers: dict) -> str:
    key = f"{ns}::{answer_key}"
    saved = saved_answers.get(answer_key)
    if key not in st.session_state and saved not in (None, "", []):
        st.session_state[key] = saved
    return key


def _render_card_comparison(case: dict, ns: str, saved_answers: dict,
                            order) -> None:
    positions = card_positions(case)
    if not positions:
        return
    st.subheader("Worked review comparison")
    st.caption(SECTION_TEXT["card"])
    st.caption("These are the same worked reviews as inside the drafts "
               "above, placed side by side here so you can compare them "
               "directly.")
    cards = {mode: {card["position"]: card
                    for card in case["end"][mode].get("cards") or []}
             for mode in ("deterministic", "hosted")}
    by_side = {"a": order[0], "b": order[1]}
    pref_labels = dict(CARD_PREF_OPTIONS)
    flag_labels = dict(CARD_FLAG_OPTIONS)
    for position in positions:
        with st.container(border=True):
            st.markdown(f"**Worked review \u2014 item {position}**")
            col_a, col_b = st.columns(2)
            for column, side in ((col_a, "a"), (col_b, "b")):
                with column:
                    st.markdown(f"*Draft {side.upper()}*")
                    card = cards[by_side[side]].get(position)
                    if card is not None:
                        _render_card(card)
            key = _restore_widget(ns, card_pref_key(position), saved_answers)
            st.selectbox(
                "Which draft's worked review is more useful for this learner?",
                options=[value for value, _ in CARD_PREF_OPTIONS],
                index=None,
                format_func=lambda value, m=pref_labels: m.get(value, value),
                help="Consider the guiding question, the hints, and the worked "
                     "steps as a whole.",
                key=key,
            )
            fkey = _restore_widget(ns, card_flags_key(position), saved_answers)
            st.multiselect(
                "Optional problem flags (leave empty when both are acceptable)",
                options=[value for value, _ in CARD_FLAG_OPTIONS],
                format_func=lambda value, m=flag_labels: m.get(value, value),
                key=fkey,
            )


def _render_practice_review(case: dict, ns: str, saved_answers: dict) -> None:
    entries = evaluated_practice_entries(case)
    if not entries:
        return
    st.subheader("Practice evaluation")
    st.caption(SECTION_TEXT["practice"])
    focus_labels = dict(PRACTICE_FOCUS_OPTIONS)
    difficulty_labels = dict(PRACTICE_DIFFICULTY_OPTIONS)
    for entry in entries:
        with st.container(border=True):
            st.markdown(f"**{_esc(entry.get('heading') or 'Practice activity')}**")
            candidates = entry.get("candidates") or []
            selected_index = next((i for i, c in enumerate(candidates) if c.get("selected")), None)
            if selected_index is not None:
                _render_pool_item(candidates[selected_index], True)
            else:
                st.caption("System decision: no practice item was selected — "
                           "every candidate fell outside the target band.")
            alternatives = [(i, c) for i, c in enumerate(candidates) if not c.get("selected")]
            if alternatives:
                st.caption("Candidates the system scored" if selected_index is None
                           else "Candidates not selected")
                for row in range(0, len(alternatives), 2):
                    columns = st.columns(2)
                    for column, (_, candidate) in zip(columns, alternatives[row:row + 2]):
                        with column:
                            _render_pool_item(candidate, False)
            elif selected_index is None:
                st.caption("No practice candidates were available for this focus.")
            key = _restore_widget(ns, practice_focus_key(entry), saved_answers)
            st.selectbox(
                f"Is {entry.get('topic') or 'this focus'} an appropriate "
                "practice focus for this learner?",
                options=[value for value, _ in PRACTICE_FOCUS_OPTIONS],
                index=None,
                format_func=lambda value, m=focus_labels: m.get(value, value),
                key=key,
            )
            picks = practice_pick_options(entry)
            if picks:
                labels = {}
                if "keep" in picks and selected_index is not None:
                    labels["keep"] = ("Keep the system selection — "
                                      + (candidates[selected_index].get("prompt") or ""))
                for index, candidate in enumerate(candidates):
                    if not candidate.get("selected"):
                        labels[f"use_{index}"] = ("Use instead: "
                                                  + (candidate.get("prompt") or ""))
                labels["none"] = PRACTICE_NONE_LABEL
                labels["defer"] = KT_DEFER_LABEL
                ordered = ([value for value in ("keep",) if value in picks]
                           + sorted(v for v in picks if v.startswith("use_"))
                           + [value for value in ("none", "defer") if value in picks])
                pkey = _restore_widget(ns, practice_pick_key(entry), saved_answers)
                st.selectbox(
                    "Which practice item would you use for this learner?",
                    options=ordered,
                    index=None,
                    format_func=lambda value, m=labels: m.get(value, value),
                    key=pkey,
                )
            if entry.get("prompt"):
                dkey = _restore_widget(ns, practice_difficulty_key(entry), saved_answers)
                st.selectbox(
                    "How well does this item's difficulty fit this learner?",
                    options=[value for value, _ in PRACTICE_DIFFICULTY_OPTIONS],
                    index=None,
                    format_func=lambda value, m=difficulty_labels: m.get(value, value),
                    key=dkey,
                )


def _collect_answers(ns: str, case: dict) -> dict:
    answer_keys = list(ANSWER_FIELD_KEYS) + ["note"]
    answer_keys += [kt_choice_key(entry) for entry in case["kt"]]
    for position in card_positions(case):
        answer_keys += [card_pref_key(position), card_flags_key(position)]
    for entry in evaluated_practice_entries(case):
        answer_keys.append(practice_focus_key(entry))
        if practice_pick_options(entry):
            answer_keys.append(practice_pick_key(entry))
        if entry.get("prompt"):
            answer_keys.append(practice_difficulty_key(entry))
    answers = {}
    for answer_key in answer_keys:
        value = st.session_state.get(f"{ns}::{answer_key}")
        if value:
            answers[answer_key] = value
    return answers



def _render_form(case: dict, ns: str, saved_answers: dict, order) -> bool:
    with st.form(key=f"form::{ns}"):
        st.caption(SECTION_TEXT["end"])
        st.info("Partial progress is allowed. Press **Save responses and keep "
                "progress** at the bottom before changing tabs or closing "
                "the browser. Worked reviews are compared side by side further "
                "down; you may want to read them before finalising these ratings.")
        col_a, col_b = st.columns(2)
        for column, side, mode in (
                (col_a, "a", order[0]), (col_b, "b", order[1])):
            with column:
                with st.container(border=True):
                    st.markdown(f"### Draft {side.upper()}")
                    _render_draft(case["end"][mode], include_cards=True)
                st.markdown(f"**Rate Draft {side.upper()}**")
                for field in END_FIELDS:
                    _field_widget(ns, f"end.{side}.{field.id}",
                                  field, saved_answers)
        st.markdown("**Draft comparison**")
        st.caption(SECTION_TEXT["pair"])
        for field in PAIR_FIELDS:
            _field_widget(ns, f"pair.{field.id}", field, saved_answers)
        _render_card_comparison(case, ns, saved_answers, order)
        _render_practice_review(case, ns, saved_answers)
        _render_kt_review(case, ns, saved_answers)
        note_key = f"{ns}::note"
        saved_note = saved_answers.get("note")
        if note_key not in st.session_state and saved_note:
            st.session_state[note_key] = saved_note
        st.text_area(NOTE_LABEL, max_chars=3000, key=note_key)
        st.caption("Answers are saved only when you press "
                   "\u201cSave responses\u201d. Switching tabs discards "
                   "unsubmitted changes.")
        return st.form_submit_button("Save responses and keep progress")


def _render_case(case: dict, store: ResponseStore, packet_id: str,
                 reviewer_code: str, saved: dict) -> None:
    ns = f"{packet_id}::{reviewer_code}::{case['id']}"
    payload = saved.get(case["id"])
    if payload is None:
        st.caption("Not saved yet.")
    elif case_complete(payload["answers"], case):
        st.caption(f"Saved \u00b7 {payload.get('saved_at', '')}")
    else:
        st.caption(f"Saved partial \u00b7 {payload.get('saved_at', '')}")
    st.markdown(f"### {_esc(case.get('label'))}")
    st.caption(f"Tier: {_esc(case.get('tier'))}")
    _render_evidence(case, ns)
    st.subheader("End feedback | question-first")
    _render_assessment_results(case)
    order = side_order(reviewer_code, case["priority"])
    answers = payload["answers"] if payload else {}
    if _render_form(case, ns, answers, order):
        updated = _collect_answers(ns, case)
        if updated:
            _save_answers(store, packet_id, reviewer_code, case, updated)
        else:
            st.warning("Nothing to save yet: answer at least one question "
                       "before saving. Empty saves are not recorded.")


def _collect_graph_answers(ns: str, graph_review: dict) -> dict:
    answer_keys = [GRAPH_NOTE_KEY]
    for group in graph_review["groups"]:
        answer_keys += [graph_group_key(group), graph_flag_key(group)]
    answer_keys += [graph_link_key(link) for link in graph_review["links"]]
    answers = {}
    for answer_key in answer_keys:
        value = st.session_state.get(f"{ns}::{answer_key}")
        if value:
            answers[answer_key] = value
    return answers


def _render_graph_review(graph_review: dict, store: ResponseStore,
                         packet_id: str, reviewer_code: str,
                         payload: dict) -> None:
    ns = f"{packet_id}::{reviewer_code}::{GRAPH_CASE_ID}"
    saved_answers = payload["answers"] if payload else {}
    if payload is None:
        st.caption("Not saved yet.")
    elif graph_complete(saved_answers, graph_review):
        st.caption(f"Saved \u00b7 {payload.get('saved_at', '')}")
    else:
        st.caption(f"Saved partial \u00b7 {payload.get('saved_at', '')}")
    st.markdown("### Content graph review")
    st.caption(SECTION_TEXT["graph"])
    group_labels = dict(GRAPH_GROUP_OPTIONS)
    link_labels = dict(GRAPH_LINK_OPTIONS)
    with st.form(key=f"form::{ns}"):
        st.markdown("**Item groupings**")
        for group in graph_review["groups"]:
            with st.container(border=True):
                st.markdown(f"**{_esc(group['subtopic'])}**")
                st.caption(f"Topic: {_esc(group['topic'])}")
                rows = [{"Item": item["position"], "Prompt": item["prompt"],
                         "Options": _joined(item["options"]),
                         "Keyed": item["correct_answer"]}
                        for item in group["items"]]
                st.dataframe(rows, hide_index=True, width="stretch")
                key = _restore_widget(ns, graph_group_key(group), saved_answers)
                st.selectbox(
                    f"Do these items belong together under "
                    f"{group['subtopic']}?",
                    options=[value for value, _ in GRAPH_GROUP_OPTIONS],
                    index=None,
                    format_func=lambda value, m=group_labels: m.get(value, value),
                    key=key,
                )
                fkey = _restore_widget(ns, graph_flag_key(group), saved_answers)
                st.multiselect(
                    "Flag items that do not belong (optional)",
                    options=[str(item["position"]) for item in group["items"]],
                    format_func=lambda value: f"Item {value}",
                    key=fkey,
                )
        st.markdown("**Proposed support links**")
        st.caption("Read each as: the first concept supports learning or "
                   "performing the second. These links are drafts pending "
                   "review, not verified prerequisites.")
        for link in graph_review["links"]:
            with st.container(border=True):
                st.markdown(f"**{_esc(link['source_label'])} \u2192 "
                            f"{_esc(link['target_label'])}**")
                st.caption(f"Rationale recorded in the graph: "
                           f"{_esc(link['rationale'])}")
                key = _restore_widget(ns, graph_link_key(link), saved_answers)
                st.selectbox(
                    "Is this support relation pedagogically sensible?",
                    options=[value for value, _ in GRAPH_LINK_OPTIONS],
                    index=None,
                    format_func=lambda value, m=link_labels: m.get(value, value),
                    key=key,
                )
        note_key = _restore_widget(ns, GRAPH_NOTE_KEY, saved_answers)
        st.text_area(GRAPH_NOTE_LABEL, max_chars=3000, key=note_key)
        submitted = st.form_submit_button("Save graph review")
    if submitted:
        updated = _collect_graph_answers(ns, graph_review)
        if not updated:
            st.warning("Nothing to save yet: answer at least one question "
                       "before saving. Empty saves are not recorded.")
            return
        try:
            validate_graph_answers(updated, graph_review)
        except ValueError as exc:
            st.error(f"Not saved: {exc}")
            return
        try:
            store.save(packet_id, reviewer_code, GRAPH_CASE_ID, 0, updated)
        except STORE_ERRORS as exc:
            st.error(f"Could not save your responses: {exc}")
            return
        st.rerun()


def _secrets() -> dict:
    """Streamlit secrets as a plain dict; empty when none are configured."""
    try:
        return st.secrets.to_dict()
    except FileNotFoundError:  # no secrets.toml: local mode
        return {}


def _access_codes(secrets: dict) -> dict[str, str]:
    """Reviewer name -> access code from ``[reviewer_codes]`` in secrets.

    Names must be exact REVIEWERS entries because draft order is
    counterbalanced by name; a typo would silently change it.
    """
    codes = secrets.get("reviewer_codes") or {}
    unknown = sorted(set(codes) - set(REVIEWERS))
    if unknown:
        raise ValueError(
            f"[reviewer_codes] has unknown names {unknown}; "
            f"use exactly {list(REVIEWERS)}")
    return {name: str(value).strip() for name, value in codes.items()
            if str(value).strip()}


def _match_code(codes: dict[str, str], entered: str) -> str | None:
    entered_bytes = entered.strip().encode("utf-8")
    match = None
    for name, value in codes.items():
        # Compare against every code so timing does not reveal matches.
        if hmac.compare_digest(value.encode("utf-8"), entered_bytes):
            match = name
    return match


def _sign_in(codes: dict[str, str]) -> str:
    """Access-code sign-in; returns the reviewer name or '' if signed out."""
    name = st.session_state.get("signed_in_reviewer", "")
    if name in codes:
        st.sidebar.markdown(f"Signed in as **{_esc(name)}**")
        if st.sidebar.button("Sign out"):
            st.session_state.pop("signed_in_reviewer", None)
            st.rerun()
        return name
    with st.sidebar.form("sign_in"):
        entered = st.text_input("Your access code", type="password")
        submitted = st.form_submit_button("Sign in")
    if submitted:
        match = _match_code(codes, entered) if entered.strip() else None
        if match:
            st.session_state["signed_in_reviewer"] = match
            st.rerun()
        st.sidebar.error("That access code was not recognised.")
    return ""


@st.cache_resource(show_spinner=False)
def _cached_store(database_url: str, sqlite_path: str):
    return open_store(database_url or None, Path(sqlite_path))


def _researcher_export(store, packet: dict) -> None:
    all_rows = store.load_all(packet["packet_id"])
    export = {
        "packet_id": packet["packet_id"],
        "protocol": packet["protocol"],
        "reviewers": {
            reviewer: sorted(rows.values(), key=lambda row: row["priority"])
            for reviewer, rows in sorted(all_rows.items())
        },
    }
    with st.sidebar.expander("Researcher export"):
        for reviewer, rows in export["reviewers"].items():
            st.text(f"{reviewer}: {len(rows)} saved")
        st.download_button(
            "Download all reviewers' responses",
            data=json.dumps(export, indent=2, ensure_ascii=False),
            file_name=f"{packet['packet_id'][:12]}_all_responses.json",
            mime="application/json",
            on_click="ignore",
        )


def _render_rerate(packet: dict, store, reviewer_code: str,
                   saved: dict) -> None:
    """Worked-example choice only, estimates hidden, for cases already done."""
    packet_id = packet["packet_id"]
    cases = [case for case in sorted(packet["cases"],
                                     key=lambda c: c["priority"])
             if saved.get(case["id"]) and case.get("kt")]
    st.header("Worked-example re-rating (estimates hidden)")
    st.markdown(
        "For each case below, answer only **\"Would you use the same worked "
        "example?\"**. The Knowledge Tracing estimates are hidden. Please "
        "decide afresh rather than trying to recall your earlier answer. Your "
        "original answers are kept unchanged. Press **Save re-rating** on "
        "each case; the app then moves to the next one.")
    if not cases:
        st.info("There are no cases to re-rate.")
        return
    done = {case["id"] for case in cases
            if saved.get(RERATE_PREFIX + case["id"])}
    st.sidebar.text(f"Re-rated: {len(done)}/{len(cases)} cases")
    labels = [f"{case['priority']:02d}" for case in cases]
    by_label = dict(zip(labels, cases))
    pick_key = f"rerate_pick::{packet_id}::{reviewer_code}"
    next_key = f"rerate_next::{packet_id}::{reviewer_code}"
    if st.session_state.get(next_key) in labels:
        st.session_state[pick_key] = st.session_state.pop(next_key)
    if st.session_state.get(pick_key) not in labels:
        st.session_state[pick_key] = next(
            (label for label in labels if by_label[label]["id"] not in done),
            labels[0])
    st.sidebar.selectbox(
        "Case to re-rate", options=labels, key=pick_key,
        format_func=lambda value: (
            f"{value} | {by_label[value].get('label', '')}"
            + (" \u2713" if by_label[value]["id"] in done else "")))
    if len(done) == len(cases):
        st.success("All cases are re-rated. Thank you! You can still revise "
                   "any case from the sidebar.")
    case = by_label[st.session_state[pick_key]]
    rerate_id = RERATE_PREFIX + case["id"]
    ns = f"{packet_id}::{reviewer_code}::{rerate_id}"
    payload = saved.get(rerate_id)
    st.caption(f"Re-rated \u00b7 {payload['saved_at']}" if payload
               else "Not re-rated yet.")
    st.markdown(f"### {case['priority']:02d} | {_esc(case.get('label'))}")
    _render_evidence(case, ns)
    _render_assessment_results(case)
    with st.form(key=f"form::{ns}"):
        _render_kt_review(case, ns, payload["answers"] if payload else {},
                          show_estimates=False)
        submitted = st.form_submit_button("Save re-rating")
    if not submitted:
        return
    answers = {}
    for entry in case["kt"]:
        value = st.session_state.get(f"{ns}::{kt_choice_key(entry)}")
        if value in _kt_choice_options(entry):
            answers[kt_choice_key(entry)] = value
    if len(answers) != len(case["kt"]):
        st.warning("Please answer every worked-example question in this "
                   "case before saving.")
        return
    try:
        store.save(packet_id, reviewer_code, rerate_id, case["priority"],
                   answers)
    except STORE_ERRORS as exc:
        st.error(f"Could not save your re-rating: {exc}")
        return
    remaining = [label for label in labels
                 if by_label[label]["id"] not in done | {case["id"]}]
    if remaining:
        st.session_state[next_key] = remaining[0]
    st.rerun()


def main() -> None:
    st.set_page_config(page_title="Educator study review", layout="wide")
    st.title("Study 3 | Educator review")

    packet_path = Path(os.environ.get(PACKET_ENV, DEFAULT_PACKET))
    try:
        packet = _load_packet(packet_path)
    except (OSError, ValueError) as exc:
        st.error(f"Cannot load the educator study packet: {exc}")
        st.stop()
        return

    packet_id = packet["packet_id"]
    cases = packet["cases"]
    titles = {f"{case['priority']:02d}": case.get("label", "")
              for case in cases}
    titles["Graph"] = "Content graph review (once per reviewer)"

    secrets = _secrets()
    try:
        codes = _access_codes(secrets)
    except ValueError as exc:
        st.error(f"Reviewer sign-in is misconfigured: {exc}")
        st.stop()
        return
    if codes:
        code = _sign_in(codes)
        st.sidebar.caption(
            "Progress is saved online under your name. Sign in with the "
            "same code on any computer to resume; press Save responses "
            "and keep progress before leaving a case.")
        start_hint = "Enter your access code in the sidebar to begin."
    else:
        st.sidebar.selectbox(
            "Reviewer",
            options=REVIEWERS,
            index=None,
            placeholder="Select reviewer",
            key="reviewer_name",
        )
        code = (st.session_state.get("reviewer_name") or "").strip()
        st.sidebar.caption(
            "Progress is stored under the selected name. To resume later, "
            "select the same name; press Save responses and keep progress before leaving a case.")
        start_hint = "Select your reviewer name in the sidebar to begin."
    with st.expander("How to review", expanded=code not in REVIEWERS):
        for line in INTRO:
            st.markdown(_esc(line))
    if code not in REVIEWERS:
        st.info(start_hint)
        st.stop()
        return

    database_url = (os.environ.get(DATABASE_URL_ENV)
                    or str(secrets.get("database_url") or ""))
    db_path = Path(os.environ.get(DB_ENV, DEFAULT_DB))
    try:
        store = _cached_store(database_url, str(db_path))
        saved = store.load(packet_id, code)
    except (ValueError, RuntimeError, *STORE_ERRORS) as exc:
        st.error(f"Cannot open the response database: {exc}")
        st.stop()
        return
    if code in (secrets.get("rerate_reviewers") or []):
        _render_rerate(packet, store, code, saved)
        return
    complete = sum(
        1 for case in cases
        if saved.get(case["id"])
        and case_complete(saved[case["id"]]["answers"], case))
    case_saves = sum(1 for case in cases if saved.get(case["id"]))
    st.sidebar.text(f"{case_saves}/{len(cases)} cases saved \u00b7 "
                    f"{complete} complete")
    graph_payload = saved.get(GRAPH_CASE_ID)
    graph_status = ("complete" if graph_payload
                    and graph_complete(graph_payload["answers"], packet["graph_review"])
                    else "partial" if graph_payload else "not started")
    st.sidebar.text(f"Graph review: {graph_status}")

    labels = [f"{case['priority']:02d}" for case in cases] + ["Graph"]
    tab_key = f"tabs::{packet_id}::{code}"
    jump_key = f"jump::{packet_id}::{code}"

    def _jump_to_tab() -> None:
        st.session_state[tab_key] = st.session_state[jump_key]

    first_open = next(
        (f"{case['priority']:02d}" for case in cases
         if not (saved.get(case["id"])
                 and case_complete(saved[case["id"]]["answers"], case))),
        labels[-1])
    current = st.session_state.get(tab_key)
    if current in labels:
        st.session_state[jump_key] = current
    elif jump_key not in st.session_state:
        st.session_state[jump_key] = first_open
    st.sidebar.selectbox(
        "Jump to case",
        options=labels,
        format_func=lambda value: f"{value} | {titles.get(value, '')}",
        key=jump_key,
        on_change=_jump_to_tab,
    )

    with st.sidebar.expander("Case index"):
        index_rows = []
        for case in cases:
            payload = saved.get(case["id"])
            status = ("complete" if payload
                      and case_complete(payload["answers"], case)
                      else "partial" if payload else "")
            index_rows.append({
                "Case": f"{case['priority']:02d}",
                "Title": case.get("label", ""),
                "Tier": case.get("tier", ""),
                "Saved": status,
            })
        st.dataframe(index_rows, hide_index=True, width="stretch")

    if not codes:
        # Offline (zip) mode only: reviewers email this file back. Hosted
        # responses are already in the database, so no export is needed.
        export = {
            "packet_id": packet_id,
            "protocol": packet["protocol"],
            "reviewer_code": code,
            "responses": sorted(saved.values(),
                                key=lambda row: row["priority"]),
        }
        st.sidebar.download_button(
            "Download responses JSON",
            data=json.dumps(export, indent=2, ensure_ascii=False),
            file_name=f"{packet_id[:12]}_{code}_responses.json",
            mime="application/json",
            on_click="ignore",
        )
        st.sidebar.caption("Export includes saved responses for this packet "
                           "and reviewer code only.")
    if code in (secrets.get("admins") or []):
        try:
            _researcher_export(store, packet)
        except STORE_ERRORS as exc:
            st.sidebar.error(f"Researcher export failed: {exc}")

    tabs = st.tabs(labels, key=tab_key, on_change="rerun")
    for tab, case in zip(tabs, cases + [None]):
        if tab.open:
            with tab:
                if case is None:
                    _render_graph_review(packet["graph_review"], store,
                                         packet_id, code, graph_payload)
                else:
                    _render_case(case, store, packet_id, code, saved)


main()
