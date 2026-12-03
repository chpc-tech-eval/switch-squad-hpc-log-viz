"""Export editable poster/slides and PDFs from verified project evidence."""
import html
import json
import os
import re
from pathlib import Path
import subprocess

from playwright.sync_api import sync_playwright
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.util import Inches, Pt
from pypdf import PdfReader

from scripts.project import ROOT

OUT = ROOT / "submission"
ESC = html.escape
INK = "113C42"
GREEN = "14786B"


def journal():
    """The development record is an editable source, independent of delivery plans."""
    assert (OUT / "journal.md").is_file()


def poster(summary):
    from scripts.build_poster import main as build_poster
    from scripts.build_paper import main as build_paper
    build_poster()
    build_paper()


def slides():
    return [
        ("From cluster logs\nto evidence", ["Switch Squad · SCC 2026", "A reproducible historical HPC dashboard", "Edwin Ngobeni; Jurry Tsoka; Tsholofelo Mokapu; Katleho Tsotetsi", "Tshwane University of Technology"], None,
         ""),
        ("Start with what the data supports", ["3,169 files; 917,919 nonblank source rows", "January 2017 to October 2025; roughly five-minute observations", "Reported CPU, node counts and aggregate job-state counts", "No node IDs, memory, job arrivals or completions"], None,
         ""),
        ("One traceable pipeline", ["Validate both log formats; preserve NULLs", "Deduplicate identical rows; quarantine every conflicting timestamp", "Store accepted rows; analyse with SQL; explore in Grafana"], "assets/pipeline.svg",
         ""),
        ("Where the services run", ["Windows: browser and optional Python tools", "Linux containers: Grafana, TimescaleDB and optional Python runner", "Browser → localhost:3000 → Grafana", "Grafana and runner → db:5432; Windows loader → localhost:5433", "Grafana reads with a restricted account; database data persists in a volume"], None,
         ""),
        ("Quality is part of the result", ["903,522 accepted snapshots", "12,489 extra identical duplicates", "937 conflicting timestamps → 1,907 quarantined variants", "1 rejected row; row accounting passes", "9,084 missing CPU values; 212 reported CPU values above 100%"], None,
         ""),
        ("Explore the working dashboard", ["Absolute date range + hour/day/week buckets", "CPU, job backlog, nodes and observation coverage", "Actual Grafana screenshot · 16 November 2026"], "assets/dashboard-overview.png",
         ""),
        ("Observed findings, with context", ["70.97% mean reported CPU, across 894,438 CPU-present snapshots", "98.63% highest daily mean with ≥200 CPU samples: 26 June 2025", "2,536 maximum observed queued-job count", "Largest accepted-snapshot gap: 4 days, 5 minutes", "Snapshot-weighted results; changing capacity limits comparisons"], None,
         ""),
        ("Trust comes from comparison", ["All 903,522 rows and all 12 database fields match the clean CSV", "Repeat import: 0 inserted; 903,522 identical rows skipped", "43 tests + 13 subtests pass with real TimescaleDB", "36 panel-query checks; Chrome UI and bucket-click checks", "Linux tooling container independently verifies the stored data"], None,
         ""),
        ("An honest boundary", ["CPU percentage semantics and source timezone remain unconfirmed", "No per-node usage, memory, throughput or individual wait time", "Missing buckets stay empty; no artificial snapshot records", "Mentor accepted the container deployment and alternative metrics on 17 November"], None,
         ""),
        ("A closer historical view", ["26 June 2025; one-hour buckets", "Reported CPU and job-count series", "Date filters and observation coverage", "Actual historical dashboard screenshot"], "assets/dashboard-filtered.png",
         ""),
        ("What we accomplished", ["Raw logs → validated storage → supported analysis → interactive dashboard", "Reproducible Linux/Windows workflow and real-database tests", "Evidence-backed poster, journal, slides and demo guide", "Future work: confirm source semantics and extend job/node records", "Repository: github.com/chpc-tech-eval/switch-squad-hpc-log-viz"], None,
         ""),
    ]


def build_slides():
    deck = slides()
    markdown = ["# Switch Squad presentation", "", "Project presentation source.", ""]
    sections = []
    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)

    def textbox(slide, x, y, w, h, text, size, color=INK, bold=False):
        box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
        frame = box.text_frame
        frame.word_wrap = True
        for number, line in enumerate(text.split("\n")):
            paragraph = frame.paragraphs[0] if number == 0 else frame.add_paragraph()
            paragraph.text = line
            paragraph.font.name = "Arial"
            paragraph.font.size = Pt(size)
            paragraph.font.bold = bold
            paragraph.font.color.rgb = RGBColor.from_string(color)
            paragraph.space_after = Pt(15)

    for index, (title, bullets, image, notes) in enumerate(deck, 1):
        markdown += [f"## {index}. {title.replace(chr(10), ' ')}", ""]
        markdown += ["- " + bullet for bullet in bullets] + [""]
        slide = prs.slides.add_slide(prs.slide_layouts[6])
        slide.background.fill.solid()
        slide.background.fill.fore_color.rgb = RGBColor.from_string("FAFCF9")
        textbox(slide, .55, .25, 12, .4, "SWITCH SQUAD  /  SCC 2026", 13, GREEN, True)
        textbox(slide, .55, .9, 12, 1.7 if index == 1 else 1.0, title, 42 if index == 1 else 32, bold=True)
        if image and image.endswith(".png"):
            textbox(slide, .55, 2.0, 4.0, 4.7, "\n".join(bullets), 22)
            from PIL import Image
            with Image.open(OUT / image) as source:
                width, height = source.size
            scale = min(7.8 / width, 4.7 / height)
            slide.shapes.add_picture(str(OUT / image), Inches(4.8), Inches(2), width=Inches(width * scale))
        elif image:
            textbox(slide, .55, 2.0, 12, 2.3, "\n".join(bullets), 24)
            # Editable native PowerPoint diagram, matching the supplied SVG.
            for number, label in enumerate(["Raw archive", "Clean + explain", "TimescaleDB", "SQL analysis", "Grafana"]):
                shape = slide.shapes.add_shape(5, Inches(.6 + number * 2.55), Inches(4.65), Inches(2.25), Inches(1.15))
                shape.fill.solid()
                shape.fill.fore_color.rgb = RGBColor.from_string(INK)
                shape.line.fill.background()
                shape.text_frame.text = label
                p = shape.text_frame.paragraphs[0]
                p.font.size = Pt(19)
                p.font.color.rgb = RGBColor(255, 255, 255)
        else:
            textbox(slide, .55, 2.7 if index == 1 else 2, 12.0, 4.1 if index == 1 else 4.6, "\n".join(bullets), 24 if index == 1 else 25)
        textbox(slide, .55, 7.05, 12, .3, f"Source: repository evidence · 16 Nov 2026     |     {index:02d} / {len(deck):02d}", 10, GREEN)
        image_html = f'<img src="{image}" alt="Verified system screenshot or pipeline">' if image else ""
        sections.append(f'<section class="slide"><header>SWITCH SQUAD / SCC 2026</header><h1>{ESC(title).replace(chr(10), "<br>")}</h1><div class="content {"with-image" if image else ""}"><ul>{"".join("<li>" + ESC(bullet) + "</li>" for bullet in bullets)}</ul>{image_html}</div><footer>Repository evidence · 16 November 2026 <span>{index:02d} / {len(deck):02d}</span></footer></section>')
    prs.save(str(OUT / "slides.pptx"))
    (OUT / "slides.md").write_text("\n".join(markdown), encoding="utf-8")
    slide_html = """<!doctype html><html lang="en"><meta charset="utf-8"><title>Switch Squad slides</title><style>
@page {size:13.333in 7.5in; margin:0} *{box-sizing:border-box} body{margin:0;font-family:Arial,sans-serif;color:#113c42;background:#fafcf9}
.slide{width:13.333in;height:7.5in;padding:.4in .55in;position:relative;break-after:page;overflow:hidden}
header{font-size:13pt;color:#14786b;letter-spacing:2px;font-weight:bold} h1{font-size:34pt;margin:.3in 0 .3in;line-height:1.1}
.content{font-size:24pt;line-height:1.3}ul{margin:0;padding-left:.3in}li{margin-bottom:.16in}.with-image{display:grid;grid-template-columns:3.9in 7.7in;gap:.45in;font-size:20pt}.with-image img{width:100%;max-height:4.7in;object-fit:contain;object-position:top}
footer{position:absolute;bottom:.25in;left:.55in;right:.55in;font-size:10pt;color:#14786b}footer span{float:right}
</style>""" + "".join(sections) + "</html>"
    (OUT / "slides.html").write_text(slide_html, encoding="utf-8")


def export():
    # Render the simple source structure without hiding or rewriting entries.
    journal_text = (OUT / "journal.md").read_text(encoding="utf-8")
    rendered = []
    in_table = False
    def inline(text):
        return re.sub(r'\[([^\]]+)\]\(([^)]+)\)', r'<a href="\2">\1</a>', ESC(text))
    for line in journal_text.splitlines():
        if line.startswith("|"):
            if line.startswith("|---"):
                continue
            if not in_table:
                rendered.append("<table>")
                in_table = True
            cells = line.strip("|").split("|")
            rendered.append("<tr>" + "".join("<td>" + inline(cell.strip()) + "</td>" for cell in cells) + "</tr>")
            continue
        if in_table:
            rendered.append("</table>")
            in_table = False
        if line.startswith("## "):
            rendered.append("<h2>" + ESC(line[3:]) + "</h2>")
        elif line.startswith("# "):
            rendered.append("<h1>" + ESC(line[2:]) + "</h1>")
        elif line.strip():
            rendered.append("<p>" + inline(line) + "</p>")
    if in_table:
        rendered.append("</table>")
    journal_html = '<!doctype html><html lang="en"><meta charset="utf-8"><title>Switch Squad journal</title><style>@page{size:A4;margin:18mm}body{font:11pt Arial;line-height:1.5;color:#113c42}h2{break-after:avoid}table{border-collapse:collapse;font-size:9pt;width:100%}td{padding:5px;border-bottom:1px solid #a1b9af}tr{break-inside:avoid}p{orphans:3;widows:3}</style>' + "".join(rendered) + '</html>'
    (OUT / "journal.html").write_text(journal_html, encoding="utf-8")
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel=os.getenv("BROWSER_CHANNEL", "chrome"), headless=True)
        page = browser.new_page(viewport={"width": 1500, "height": 1100}, device_scale_factor=1)
        import fitz
        evidence = {}
        for name in ("poster", "technical-paper"):
            document = fitz.open(OUT / f"{name}.pdf")
            if name == "poster":
                document[0].get_pixmap(matrix=fitz.Matrix(.5, .5)).save(OUT / "assets/poster-preview.png")
            else:
                document[0].get_pixmap(matrix=fitz.Matrix(1, 1)).save(OUT / "assets/paper-preview.png")
            evidence[name] = {"pdf_pages": len(document),
                              "page_width_points": document[0].rect.width,
                              "page_height_points": document[0].rect.height,
                              "pdf_bytes": (OUT / f"{name}.pdf").stat().st_size}
            document.close()
        for name in ("slides", "journal"):
            page.goto((OUT / f"{name}.html").as_uri(), wait_until="networkidle")
            assert page.locator("img").evaluate_all("images => images.every(i => i.complete && i.naturalWidth > 0)"), f"Missing image in {name}"
            if name == "slides":
                overflow = page.locator(".slide").evaluate_all("els => els.map((e,i) => ({slide:i+1,height:e.clientHeight, content:e.scrollHeight})).filter(e => e.content > e.height)")
                assert not overflow, overflow
                page.locator(".slide").first.screenshot(path=str(OUT / "assets/slides-preview.png"))
            page.pdf(path=str(OUT / f"{name}.pdf"), print_background=True, prefer_css_page_size=True)
            pdf = PdfReader(OUT / f"{name}.pdf")
            if name == "slides":
                assert len(pdf.pages) == len(slides())
            assert all((item.extract_text() or "").strip() for item in pdf.pages)
            evidence[name] = {"pdf_bytes": (OUT / f"{name}.pdf").stat().st_size,
                              "pdf_pages": len(pdf.pages), "linked_images_loaded": True,
                              "page_width_points": float(pdf.pages[0].mediabox.width),
                              "page_height_points": float(pdf.pages[0].mediabox.height)}
        browser.close()
    (ROOT / "docs/evidence/material-exports.json").write_text(json.dumps(evidence, indent=2) + "\n")
    print(json.dumps(evidence, indent=2))


def main():
    summary = json.loads((ROOT / "docs/evidence/analysis.json").read_text())["summary"][0]
    assert summary["snapshots"] == 903522
    assert summary["cpu_samples"] == 894438 and summary["missing_cpu_samples"] == 9084
    assert summary["max_queued_jobs"] == 2536 and round(float(summary["mean_reported_cpu_percent"]), 2) == 70.97
    journal()
    poster(summary)
    build_slides()
    export()


if __name__ == "__main__":
    main()
