# Zotero import instructions — RESEARCH_DIRECTION.md, section 2

This folder was generated offline from `RESEARCH_DIRECTION.md` (section 2,
"What the literature actually establishes") only. No network access was used
and nothing was written to any Zotero library.

## Files

- `research_direction.ris` — 46 RIS records, one per paper/source, in source order.
- `identifiers.txt` — 31 canonical identifiers (published DOI preferred over arXiv), one per line, directly pasteable.
- `source_entries.tsv` — audit table of every extracted entry (category, label, URL, DOI, identifier).
- `IMPORT_INSTRUCTIONS.md` — this file.

## Choose ONE of the two workflows below

### A. Quick placeholder import (fast, incomplete metadata)

`File > Import > A file (BibTeX, RIS, Zotero RDF, etc.)` and choose
`research_direction.ris`, into a new collection if offered. This creates
**incomplete research placeholders, not a submission-ready bibliography**.
Records contain the descriptive link label as the title, the URL (published
DOI preferred when an alternate existed), a parsed DOI only where one was
actually present in the source link, keywords, and notes carrying the row
context and limitations. Authors, years, and venues were deliberately **not**
guessed; every record is tagged `needs-metadata-verification`. The "Learning
from Learners workshop" entry is a website lead (TY ELEC), not a paper.

### B. Full-citation workflow (preferred)

1. Create a fresh collection (e.g. "research-direction-section-2").
2. Use **Add Item(s) by Identifier** (the wand icon) and paste the entire
   contents of `identifiers.txt`. Zotero creates **new items** with complete
   metadata retrieved for each DOI/arXiv ID.
   - The wand does **NOT** update or enrich the imported RIS records — it
     creates separate new items.
   - Lookup may **fail** for identifiers it cannot resolve; note any failures
     and handle those sources manually.
   - Retrieved metadata can **differ from the source labels** in the
     spreadsheet (abbreviated titles, preprint vs. published versions);
     verify each against the publisher or repository record before citing.
3. For the remaining sources with no identifier (ACL Anthology, ERIC,
   NeurIPS, PMLR, Zenodo, JLA, AAAI OJS, IJHIT, the workshop website), open
   each URL listed in `source_entries.tsv` and save with the **Zotero
   browser connector**.

### If you intentionally use both methods

Using both A and B on the same collection **creates duplicates** — do not run
them blindly together. If both were used deliberately, open Zotero's
**Duplicate Items** view and merge the pairs. When merging, confirm the RIS
**notes are preserved** (check the merged item's notes and re-add any N1
context notes the merge dropped).

## Merge rules already applied in this export

- "Understanding Teacher Revisions" (arXiv + published chapter DOI) = one record.
- SAKT (arXiv + ERIC index link) = one record.
- "Concept Map and Response Disentanglement" (arXiv + KBS DOI) = one record.
- Rows with distinct papers were split: Li et al. JLA 2025 / An et al. AAAI 2022;
  VisTA / Tutti; the three ViLLE sources.
- "Knowing When to Defer" (PMLR 2026) notes that arXiv:2509.21514 is a
  version of the same work, not a second paper.

## Caution

These records support literature triage only. Export final citations from
publisher records/PDFs after metadata verification, as the source document
itself instructs.
