"""Verify text and location extraction without keeping binary Office fixtures."""

import io
from pathlib import Path
import sys
import tempfile
import unittest
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "only-change" / "scripts"))
try:
    from office_text import read_office
finally:
    sys.path.pop(0)

try:
    from docx import Document
except ImportError:
    Document = None

try:
    from pptx import Presentation
except ImportError:
    Presentation = None

try:
    from openpyxl import Workbook
except ImportError:
    Workbook = None


def save_and_read(document, suffix):
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / ("sample" + suffix)
        document.save(str(path))
        return read_office(path.read_bytes(), path.suffix)


class OfficeRoundTripTests(unittest.TestCase):
    @unittest.skipUnless(Document, "requires python-docx")
    def test_word_runs_table_header_and_footer(self):
        document = Document()
        document.sections[0].header.paragraphs[0].text = "Page header"
        document.sections[0].footer.paragraphs[0].text = "Page footer"
        paragraph = document.add_paragraph("Climate ")
        paragraph.add_run("assignment").bold = True
        paragraph.add_run("\t1\n2")
        table = document.add_table(rows=1, cols=2)
        table.cell(0, 0).text = "Color"
        table.cell(0, 1).text = "Blue"
        self.assertEqual(save_and_read(document, ".docx"), {
            "body": "Climate assignment\t1\n2\nColor\nBlue",
            "header1": "Page header",
            "footer1": "Page footer",
        })

    @unittest.skipUnless(Presentation, "requires python-pptx")
    def test_powerpoint_keeps_speaker_notes_with_their_slides(self):
        deck = Presentation()
        for title in ("Bird", "City skyline"):
            slide = deck.slides.add_slide(deck.slide_layouts[6])
            box = slide.shapes.add_textbox(0, 0, 3000000, 2000000)
            box.text = title + "\vSoft break\nNext paragraph"
            slide.notes_slide.notes_text_frame.text = "Speaker note " + title
        result = save_and_read(deck, ".pptx")
        self.assertEqual(list(result), ["slide 1", "notes 1", "slide 2", "notes 2"])
        for number, title in enumerate(("Bird", "City skyline"), 1):
            self.assertEqual(result[f"slide {number}"], title + "\nSoft break\nNext paragraph")
            self.assertEqual(result[f"notes {number}"].strip(), "Speaker note " + title)

    @unittest.skipUnless(Workbook, "requires openpyxl")
    def test_excel_cells_on_different_sheets_and_formula_source(self):
        workbook = Workbook()
        sheet = workbook.active
        sheet.title = "Assignments"
        sheet["A2"] = "Assignment 3"
        sheet["B2"] = 0
        sheet["C2"] = False
        sheet["D2"] = "=B2*2"
        workbook.create_sheet("Extra page")["A2"] = "Line 1\nLine 2"
        self.assertEqual(list(save_and_read(workbook, ".xlsx").items()), [
            ("Assignments!A2", "Assignment 3"),
            ("Assignments!B2", "0"),
            ("Assignments!C2", "0"),
            ("Assignments!D2", "=B2*2"),
            ("Extra page!A2", "Line 1\nLine 2"),
        ])


def archive_bytes(parts):
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        for path, data in parts.items():
            archive.writestr(path, data)
    return buffer.getvalue()


class OfficeValidationTests(unittest.TestCase):
    def test_corrupt_archives_and_missing_parts(self):
        for suffix in (".docx", ".pptx", ".xlsx"):
            for blob in (b"not a zip", archive_bytes({})):
                with self.subTest(suffix=suffix, size=len(blob)):
                    with self.assertRaises(ValueError):
                        read_office(blob, suffix)

    def test_malformed_or_empty_word_documents(self):
        for xml in (
            "<document><body>",
            "<document/>",
            "<document><body><p><t>   </t></p></body></document>",
            "<!DOCTYPE document><document><body><p><t>Text</t></p></body></document>",
        ):
            with self.subTest(xml=xml):
                with self.assertRaises(ValueError):
                    read_office(archive_bytes({"word/document.xml": xml}), ".docx")

    def test_ambiguous_or_unsupported_archive_entries(self):
        body = "<document><body><p><t>Readable</t></p></body></document>"
        for extra in ("WORD/Document.xml", "word/vbaProject.bin", "../unexpected.xml"):
            with self.subTest(extra=extra):
                blob = archive_bytes({"word/document.xml": body, extra: b""})
                with self.assertRaises(ValueError):
                    read_office(blob, ".docx")


if __name__ == "__main__":
    unittest.main()
