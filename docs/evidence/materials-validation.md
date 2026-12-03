# Submission export validation

## Historical export check — 20 November 2026

Actual Chrome exports were opened programmatically with pypdf:

| Export | Pages | Size |
|---|---:|---|
| Poster | 1 | A1 portrait, approximately 594 × 841 mm |
| Slides | 11 | 16:9, 960 × 540 PDF points |
| Journal | 4 | A4 |

Every PDF page contains extractable text. All linked screenshot/diagram assets
loaded before export. Browser layout checks found no overflow in the poster or
any slide. Poster and title-slide previews were visually inspected. Editable
PowerPoint reopened successfully with eleven slides and populated speaker notes
in that historical version. Native PowerPoint/LibreOffice rendering was not verified.
The separately generated slide PDF was exported and checked.

The poster PDF uses explicit physical dimensions, rather than relying on a
browser's recognition of the A1 name. Export byte counts and page dimensions are
preserved in [material-exports-2026-11-20.json](material-exports-2026-11-20.json).

The GitHub audit includes all 24 original issue/PR entries, reviews/inline
comments and all three Discussions with their comments/replies. Pagination
indicators confirm no further Discussion pages. Quoted notification email
footers are omitted from the saved public evidence. No new acceptance criteria,
poster template or format rubric were found in the discussion replies available
at the time of that audit. Final submission format was subsequently confirmed
on 24 November 2026.

## Final deliverable checks — 3 December 2026

| Export | Pages | Actual page dimensions |
|---|---:|---|
| Technical paper | 4 | A4, 210 × 297 mm |
| Poster | 1 | A0 portrait, 841 × 1189 mm |
| Supporting slides | 11 | 960 × 540 PDF points |
| Development journal | 3 | Approximately A4 |

The current poster is a newly generated A0 export, not the historical A1 PDF.
The paper is a technical report distinct from the development journal. Both
primary PDFs contain the four required author names, institution and key findings.

Newly executed checks:

- `python -m scripts.build_materials` rebuilt primary PDFs, figures, slides,
  journal and previews from repository sources and saved evidence, without a
  database connection. Figure calculations assert the recorded annual and peak values.
- `python -m scripts.validate_materials` verified PDF page counts, physical
  dimensions, extractable author/key-figure text and on-canvas text bounds;
  checked 43 local Markdown links and found no embedded PPTX speaker-note files.
- Chrome checks confirmed linked images loaded and slide layouts did not overflow.
- Every final PDF page was rendered and visually inspected. Native
  PowerPoint/LibreOffice slide rendering remains unverified; the exported PDF
  and PPTX text/slide count were checked.
- `python -m pytest tests -q`: 41 passed, 2 database tests skipped,
  13 subtests passed. No disposable database DSN was supplied for this local run.
- A fresh export of the staged Git tree, without Git metadata or local-only
  files, rebuilt deleted PDFs successfully using the existing Windows Python
  environment. All four PDF text sequences matched the working exports;
  generated paper/slide Markdown and the two paper figure PNGs matched
  byte-for-byte. The default `python -m pytest -q` in that clean export passed
  41 tests and 13 subtests, with 2 database skips. This was not a fresh
  dependency installation. PDF metadata can change between builds; bytewise
  PDF identity is not claimed.

The 903,522-row/all-12-field equality check, zero-insert repeat import,
43 tests plus 13 subtests with real TimescaleDB, and 36 Grafana query checks
remain recorded November implementation evidence. They were not rerun by the
document build. The new submission workflow checks Linux document reproduction;
the existing pipeline workflow separately exercises real storage and dashboard queries.

Current machine-readable records: [material-exports.json](material-exports.json),
[paper-poster-exports.json](paper-poster-exports.json) and
[poster-analysis.json](poster-analysis.json). Build and validation commands are in
[submission/README.md](../../submission/README.md).

## Utility and figure checks — 3 December 2026

- Local pytest: 47 passed, 2 database tests skipped, 13 subtests passed. New
  inventory cases verify that missing/empty/unreadable input cannot replace
  saved reports and that readable logs still generate results. The audit test
  uses a fixed future clock and mocked Git/HTTP/credential access to verify
  collection time and source-revision metadata without updating historical evidence.
- Fresh environment initialization generated all three required credentials;
  `docker compose --env-file <temporary-file> config --quiet` passed. No database
  service was started for that configuration check. Schema/reader-role setup
  remains covered by the separate pipeline workflow.
- The literal inventory record in `docs/dataset_inventory.md` parsed through
  the canonical parser. All 65 relative Markdown targets across root, docs
  and submission pages resolved locally.
- Rebuilt the annual source figure and technical paper after increasing title
  clearance. The source figure and all four paper pages were rendered for review;
  title placement was visually inspected. `scripts.validate_materials` now also
  checks unclipped text bounds in all five source-figure PDFs.
- The technical paper remains four A4 pages; the poster remains one A0 portrait
  page. Findings and historical source evidence are unchanged.
- A fresh staged-source export rebuilt the documents and passed the expanded
  validator and full local pytest suite (47 passed, 2 skipped, 13 subtests).
  PDF text, generated Markdown and paper PNG figures matched the working
  outputs. It reused the existing Python environment rather than reinstalling
  dependencies. The annual-title blocks now start 8.46 points inside the source
  canvas, compared with −1.77 points before the layout correction.
