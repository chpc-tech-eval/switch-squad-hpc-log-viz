"""Validate final PDF dimensions, author text, links and presentation contents."""
import json
import re
from pathlib import Path
from urllib.parse import unquote, urlsplit
from zipfile import ZipFile

import fitz
from pptx import Presentation

ROOT = Path(__file__).resolve().parents[1]
AUTHORS = ['Edwin Ngobeni', 'Jurry Tsoka', 'Tsholofelo Mokapu', 'Katleho Tsotetsi']


def main():
    results = {}
    for name in ['technical-paper', 'poster', 'slides', 'journal']:
        path = ROOT / 'submission' / f'{name}.pdf'
        with fitz.open(path) as document:
            text = '\n'.join(page.get_text() for page in document)
            assert all(page.get_text().strip() for page in document), path
            width = document[0].rect.width * 25.4 / 72
            height = document[0].rect.height * 25.4 / 72
            if name == 'poster':
                assert len(document) == 1
                assert abs(width - 841) < .02 and abs(height - 1189) < .02
            if name == 'technical-paper':
                assert 2 <= len(document) <= 5
                assert all(abs(page.rect.width * 25.4 / 72 - 210) < .1 and
                           abs(page.rect.height * 25.4 / 72 - 297) < .1 for page in document)
            if name in ['technical-paper', 'poster']:
                for phrase in AUTHORS + ['Tshwane University of Technology', '903,522', '70.97%', '98.63%']:
                    assert phrase in text, (name, phrase)
            # Check extracted text stays inside the actual PDF canvas.
            for number, page in enumerate(document, 1):
                for block in page.get_text('blocks'):
                    assert fitz.Rect(-1, -1, page.rect.width + 1, page.rect.height + 1).contains(fitz.Rect(block[:4])), (name, number, block[:4])
            results[name] = {'pages': len(document), 'width_mm': round(width, 3),
                             'height_mm': round(height, 3), 'text_present': True}

    figures = sorted((ROOT / 'docs/assets').glob('*.pdf'))
    assert figures, 'No source figure PDFs found'
    for path in figures:
        with fitz.open(path) as document:
            for number, page in enumerate(document, 1):
                # Unclipped extraction retains title bounds outside the figure canvas.
                for block in page.get_text('blocks', clip=fitz.INFINITE_RECT()):
                    canvas = fitz.Rect(-1, -1, page.rect.width + 1, page.rect.height + 1)
                    assert canvas.contains(fitz.Rect(block[:4])), (path.name, number, block[:4])
    results['source_figures_checked'] = len(figures)

    presentation = Presentation(ROOT / 'submission/slides.pptx')
    assert len(presentation.slides) == results['slides']['pages']
    with ZipFile(ROOT / 'submission/slides.pptx') as archive:
        assert not any(name.startswith('ppt/notesSlides/notesSlide') and name.endswith('.xml')
                       for name in archive.namelist()), 'Unexpected embedded speaker notes'
    # Check local Markdown links and figure references in the changed public sources.
    checked = 0
    for rel in ['README.md', 'submission/README.md', 'submission/demo.md',
                'submission/journal.md', 'docs/requirements.md', 'docs/technical-paper.md']:
        path = ROOT / rel
        for target in re.findall(r'\]\(([^\s)]+)\)', path.read_text(encoding='utf-8')):
            parts = urlsplit(target)
            if parts.scheme or target.startswith('#'):
                continue
            resolved = (path.parent / unquote(parts.path)).resolve()
            assert resolved.exists(), (rel, target)
            checked += 1
    results['local_links_checked'] = checked
    results['speaker_notes_present'] = False
    print(json.dumps(results, indent=2))


if __name__ == '__main__':
    main()
