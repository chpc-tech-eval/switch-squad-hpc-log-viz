# Switch Squad final submission

**Team:** Switch Squad · **Institution:** Tshwane University of Technology.

**Authors:** Edwin Ngobeni; Jurry Tsoka; Tsholofelo Mokapu; Katleho Tsotetsi.

The final format confirmed on 24 November 2026 is one technical paper of
2–5 pages and one A0 poster per team, published in the team's public GitHub
repository by **Friday, 4 December 2026**.

| Deliverable | Editable source | Export |
|---|---|---|
| Technical paper | [Paper source](../scripts/build_paper.py); [Markdown](../docs/technical-paper.md); [figures](../docs/assets/) | [Four-page A4 PDF](technical-paper.pdf) |
| A0 portrait poster | [Poster source](../scripts/build_poster.py); saved SQL evidence and figures | [841 × 1189 mm PDF](poster.pdf) |
| Supporting presentation | [Slide generator](../scripts/build_materials.py); [Markdown](slides.md) | [PDF](slides.pdf); [PowerPoint](slides.pptx) |
| Development journal | [Markdown](journal.md) | [PDF](journal.pdf); [HTML](journal.html) |
| Demonstration | [Public guide](demo.md) | [Actual dashboard screenshots](assets/) |
| Validation | [Current and historical export checks](../docs/evidence/materials-validation.md) | [Machine-readable checks](../docs/evidence/material-exports.json) |

The technical paper is a report of methods, results and limitations, separate
from the journal. Both primary PDFs include all four authors and the institution.
Figures are regenerated from `docs/evidence/analysis.json`, rather than new
measurements. Recorded implementation tests remain dated historical evidence.

## Rebuild

From the repository root, after creating the Python environment described in
[setup](../docs/setup.md):

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt -r requirements-materials.txt
.\.venv\Scripts\python.exe -m scripts.build_materials
```

Linux/macOS use `.venv/bin/python` in place of the Windows executable.
Chrome must be installed for slide/journal export. Set `BROWSER_CHANNEL=msedge`
for installed Edge. Set `BROWSER_CHANNEL=chromium` after
`python -m playwright install chromium` to use Playwright's Chromium.

No running database or Grafana is needed to rebuild the saved-evidence documents.
The build produces paper and poster PDFs, figure PNG/PDF files, editable paper
and slide Markdown, slide HTML/PDF/PPTX, journal HTML/PDF and preview images.
Edit `scripts/build_paper.py` for paper prose, `scripts/build_poster.py` for poster
layout/prose and `submission/journal.md` for the journal. Generated Markdown
figures resolve under `docs/assets/`.

The individual commands `python -m scripts.build_poster` and
`python -m scripts.build_paper` rebuild the primary documents; build the poster
first if both outputs are absent. The complete command above handles the order.

[Workflow instructions](../docs/workflow.md) reproduce the underlying pipeline.
The [deployment description](../docs/deployment.md) explains the Windows host,
Linux containers, service network and database connections.
