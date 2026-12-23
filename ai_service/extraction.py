"""Extract supported formats without writing user files or following their content."""
from io import BytesIO
from pathlib import PurePath
import unicodedata
from zipfile import ZipFile
from docx import Document
from pypdf import PdfReader
from ai_service.config import settings
from ai_service.schemas import ExtractionResponse


class ExtractionError(ValueError):
    pass


def extract(filename, data):
    if not data:
        raise ExtractionError('The file is empty. Upload a document containing readable text.')
    if len(data) > settings.uploads['max_bytes']:
        raise ExtractionError('File exceeds the configured 50 MB upload limit.')
    extension = PurePath(filename or '').suffix.lower()
    pages = 1
    try:
        if extension == '.pdf':
            if not data.startswith(b'%PDF-'):
                raise ExtractionError('This file is not a valid PDF.')
            reader = PdfReader(BytesIO(data), strict=False)
            if reader.is_encrypted:
                raise ExtractionError('Encrypted PDFs are unsupported. Upload an unencrypted copy.')
            pages = len(reader.pages)
            if pages > settings.limits['max_pdf_pages']:
                raise ExtractionError('PDF exceeds the configured page limit.')
            parts, length = [], 0
            for page in reader.pages:
                text = page.extract_text() or ''
                length += len(text)
                if length > settings.limits['max_extracted_chars']:
                    raise ExtractionError('Extracted text exceeds the configured character limit.')
                parts.append(text)
            text = '\n'.join(parts)
        elif extension == '.docx':
            with ZipFile(BytesIO(data)) as archive:
                entries = archive.infolist()
                if len(entries) > settings.limits['max_zip_entries'] or sum(e.file_size for e in entries) > settings.limits['max_docx_expanded_bytes']:
                    raise ExtractionError('DOCX expanded contents exceed the configured safety limit.')
                if 'word/document.xml' not in archive.namelist():
                    raise ExtractionError('This file is not a valid DOCX document.')
                if any(e.flag_bits & 1 for e in entries):
                    raise ExtractionError('Encrypted DOCX files are unsupported.')
            document = Document(BytesIO(data))
            # iter_inner_content preserves paragraph/table ordering.
            from docx.text.paragraph import Paragraph
            parts = []
            for block in document.iter_inner_content():
                if isinstance(block, Paragraph):
                    parts.append(block.text)
                else:
                    parts.extend('\t'.join(cell.text for cell in row.cells) for row in block.rows)
            text = '\n'.join(parts)
            pages = None  # Requires a layout engine; do not invent a DOCX page count.
        elif extension in ('.txt', '.md', '.py'):
            if data.startswith((b'\xff\xfe', b'\xfe\xff')):
                text = data.decode('utf-16')
            else:
                text = data.decode('utf-8-sig')
            if any(unicodedata.category(c) == 'Cc' and c not in '\n\r\t\f' for c in text):
                raise ExtractionError('File contains binary/control data. Upload UTF-8 or BOM-marked UTF-16 text.')
        elif extension == '.doc':
            raise ExtractionError('Legacy DOC is unsupported. Convert it to DOCX or a text-based PDF first.')
        else:
            raise ExtractionError('Unsupported format. Use PDF, DOCX, TXT, MD or PY.')
    except ExtractionError:
        raise
    except Exception:
        # Parser messages may include uploaded content. Return a fixed safe error.
        raise ExtractionError('File is unreadable or malformed. Use an unencrypted, supported document with extractable text.') from None
    text = text.replace('\r\n', '\n').replace('\r', '\n').strip()
    if not text or not any(c.isalnum() for c in text):
        raise ExtractionError('No readable text found. Scanned/image-only PDFs require OCR before upload.')
    if len(text) > settings.limits['max_extracted_chars']:
        raise ExtractionError('Extracted text exceeds the configured character limit.')
    return ExtractionResponse(text=text, pages=pages, chars=len(text))
