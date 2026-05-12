import re
import os
import io
import copy
from docx import Document
from docx.shared import Inches, Cm
from docx.enum.table import WD_TABLE_ALIGNMENT
from openpyxl import load_workbook


def find_field_value(data, candidates, default=''):
    """
    Cari nilai dari data dict berdasarkan beberapa kemungkinan nama field.
    Mencari exact match dulu, lalu partial match (mengandung keyword).

    Args:
        data: dict data placeholder
        candidates: list of possible key names (prioritas tinggi ke rendah)
        default: nilai default jika tidak ditemukan

    Returns:
        Nilai field yang ditemukan, atau default
    """
    # Exact match first
    for key in candidates:
        if key in data and data[key]:
            return data[key]

    # Partial match: cari key yang mengandung salah satu candidate
    data_lower = {k.lower(): (k, v) for k, v in data.items()}
    for candidate in candidates:
        for key_lower, (orig_key, value) in data_lower.items():
            if candidate in key_lower and value:
                return value

    return default


def extract_metadata_from_data(data, template_name=''):
    """
    Extract metadata (nomor surat, perihal, nama penerima, dll)
    dari data dict, mencoba berbagai kemungkinan nama field.
    """
    doc_number = find_field_value(data, [
        'nomor_surat', 'no_surat', 'nomor', 'no', 'nosurat',
        'nomer_surat', 'nomer', 'number'
    ])
    title = find_field_value(data, [
        'perihal', 'judul', 'hal', 'subjek', 'subject',
        'tentang', 'mengenai', 'keperluan'
    ], default=template_name)
    recipient = find_field_value(data, [
        'nama', 'nama_penerima', 'penerima', 'kepada',
        'yth', 'nama_pegawai', 'nama_karyawan'
    ])
    recipient_pos = find_field_value(data, [
        'jabatan', 'jabatan_penerima', 'posisi',
        'jabatan_pegawai', 'golongan'
    ])
    doc_date_str = find_field_value(data, [
        'tanggal_surat', 'tanggal', 'tgl_surat', 'tgl',
        'date', 'tgl_terbit'
    ])
    return doc_number, title, recipient, recipient_pos, doc_date_str



def extract_placeholders(docx_file):
    """
    Extract all {{placeholder}} from a DOCX file.
    Scans paragraphs, tables, headers, and footers.
    Returns a sorted list of unique placeholder names.
    """
    placeholders = set()
    pattern = re.compile(r'\{\{(\w+)\}\}')

    doc = Document(docx_file)

    # Scan paragraphs
    for paragraph in doc.paragraphs:
        # Check the full paragraph text (runs might split placeholders)
        full_text = paragraph.text
        matches = pattern.findall(full_text)
        placeholders.update(matches)

        # Also check individual runs
        for run in paragraph.runs:
            matches = pattern.findall(run.text)
            placeholders.update(matches)

    # Scan tables
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                for paragraph in cell.paragraphs:
                    full_text = paragraph.text
                    matches = pattern.findall(full_text)
                    placeholders.update(matches)

    # Scan headers and footers
    for section in doc.sections:
        for header_footer in [section.header, section.footer]:
            if header_footer:
                for paragraph in header_footer.paragraphs:
                    matches = pattern.findall(paragraph.text)
                    placeholders.update(matches)

    return sorted(list(placeholders))


def _replace_text_in_paragraph(paragraph, data):
    """
    Replace {{placeholder}} in a paragraph while preserving formatting.
    Handles cases where placeholder text is split across multiple runs.
    """
    full_text = paragraph.text
    pattern = re.compile(r'\{\{(\w+)\}\}')

    if not pattern.search(full_text):
        return

    # Strategy: rebuild runs with replaced text
    # First, try simple run-by-run replacement
    for run in paragraph.runs:
        for key, value in data.items():
            placeholder = '{{' + key + '}}'
            if placeholder in run.text:
                run.text = run.text.replace(placeholder, str(value))

    # Check if there are still unreplaced placeholders (split across runs)
    full_text_after = paragraph.text
    if pattern.search(full_text_after):
        # Merge all runs, replace, then set to first run
        merged = ''.join(run.text for run in paragraph.runs)
        for key, value in data.items():
            placeholder = '{{' + key + '}}'
            merged = merged.replace(placeholder, str(value))

        # Clear all runs except first, set merged text to first
        if paragraph.runs:
            paragraph.runs[0].text = merged
            for run in paragraph.runs[1:]:
                run.text = ''


def generate_document_kolektif(template_path, data, signature=None):
    """
    Generate a document by replacing placeholders and dynamically inserting
    a table for the list of peserta where {{peserta}} or {{tabel}} is found.
    """
    doc = Document(template_path)

    # 1. Standard text replacements
    for paragraph in doc.paragraphs:
        _replace_text_in_paragraph(paragraph, data)
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                for paragraph in cell.paragraphs:
                    _replace_text_in_paragraph(paragraph, data)
    for section in doc.sections:
        for header_footer in [section.header, section.footer]:
            if header_footer:
                for paragraph in header_footer.paragraphs:
                    _replace_text_in_paragraph(paragraph, data)

    # 2. Signature replacement
    if signature and signature.image:
        for paragraph in doc.paragraphs:
            if '{{tanda_tangan}}' in paragraph.text:
                paragraph.clear()
                run = paragraph.add_run()
                run.add_picture(signature.image.path, width=Cm(4))
                break
        for table in doc.tables:
            for row in table.rows:
                for cell in row.cells:
                    for paragraph in cell.paragraphs:
                        if '{{tanda_tangan}}' in paragraph.text:
                            paragraph.clear()
                            run = paragraph.add_run()
                            run.add_picture(signature.image.path, width=Cm(4))

    # 3. Dynamic table insertion for 'peserta'
    peserta_list = data.get('peserta', [])
    if peserta_list:
        target_paragraph = None
        # Find the paragraph containing the placeholder
        for p in doc.paragraphs:
            if '{{peserta}}' in p.text.lower() or '{{tabel}}' in p.text.lower() or '{{table}}' in p.text.lower():
                target_paragraph = p
                break
        
        if target_paragraph:
            # Create table
            # We use python-docx's private _element to insert a table AFTER the target paragraph
            table = doc.add_table(rows=1, cols=3)
            table.style = 'Table Grid'
            
            # Move the table directly after the target paragraph
            target_paragraph._p.addnext(table._tbl)
            
            # Disable autofit to enforce column widths
            table.autofit = False
            
            # Center the table
            table.alignment = WD_TABLE_ALIGNMENT.CENTER
            
            # Setup Header
            hdr_cells = table.rows[0].cells
            hdr_cells[0].text = 'No'
            hdr_cells[1].text = 'Nama Peserta'
            hdr_cells[2].text = 'NIK / NIP'
            
            # Setup widths (1cm, 8cm, 5cm)
            hdr_cells[0].width = Cm(1)
            hdr_cells[1].width = Cm(8)
            hdr_cells[2].width = Cm(5)

            # Add data rows
            for p_data in peserta_list:
                row_cells = table.add_row().cells
                row_cells[0].text = str(p_data.get('no', ''))
                row_cells[1].text = str(p_data.get('nama', ''))
                row_cells[2].text = str(p_data.get('nik', ''))
                
                # Apply width to data rows as well
                row_cells[0].width = Cm(1)
                row_cells[1].width = Cm(8)
                row_cells[2].width = Cm(5)

            # Clear the placeholder text
            target_paragraph.clear()

    output = io.BytesIO()
    doc.save(output)
    output.seek(0)
    return output



def generate_document(template_path, data, signature=None):
    """
    Generate a document by replacing placeholders in a DOCX template.

    Args:
        template_path: Path to the template DOCX file
        data: Dict mapping placeholder names to values
        signature: Optional Signature model instance

    Returns:
        BytesIO object containing the generated DOCX
    """
    doc = Document(template_path)

    # Replace in paragraphs
    for paragraph in doc.paragraphs:
        _replace_text_in_paragraph(paragraph, data)

    # Replace in tables
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                for paragraph in cell.paragraphs:
                    _replace_text_in_paragraph(paragraph, data)

    # Replace in headers and footers
    for section in doc.sections:
        for header_footer in [section.header, section.footer]:
            if header_footer:
                for paragraph in header_footer.paragraphs:
                    _replace_text_in_paragraph(paragraph, data)

    # Insert signature image if placeholder {{tanda_tangan}} exists and signature provided
    if signature and signature.image:
        for paragraph in doc.paragraphs:
            if '{{tanda_tangan}}' in paragraph.text:
                paragraph.clear()
                run = paragraph.add_run()
                run.add_picture(signature.image.path, width=Cm(4))
                break

        # Also check tables for signature placeholder
        for table in doc.tables:
            for row in table.rows:
                for cell in row.cells:
                    for paragraph in cell.paragraphs:
                        if '{{tanda_tangan}}' in paragraph.text:
                            paragraph.clear()
                            run = paragraph.add_run()
                            run.add_picture(signature.image.path, width=Cm(4))

    # Save to BytesIO
    output = io.BytesIO()
    doc.save(output)
    output.seek(0)
    return output


def parse_excel(excel_file, expected_placeholders=None):
    """
    Parse an Excel file and return a list of dicts.
    Each row becomes a dict mapping column headers to cell values.

    Args:
        excel_file: File object or path to Excel file
        expected_placeholders: Optional list of expected placeholder names

    Returns:
        Tuple of (data_list, errors)
        - data_list: List of dicts, one per row
        - errors: List of error messages (if any)
    """
    errors = []
    data_list = []

    try:
        wb = load_workbook(excel_file, read_only=True, data_only=True)
        ws = wb.active

        # Get headers from first row
        headers = []
        for cell in next(ws.iter_rows(min_row=1, max_row=1)):
            val = str(cell.value).strip() if cell.value else ''
            headers.append(val)

        if not headers or all(h == '' for h in headers):
            errors.append('Baris pertama Excel harus berisi header kolom (nama placeholder).')
            return data_list, errors

        # Check for expected placeholders
        if expected_placeholders:
            missing = set(expected_placeholders) - set(headers)
            if missing:
                errors.append(
                    f'Kolom berikut tidak ditemukan di Excel: {", ".join(sorted(missing))}. '
                    f'Header yang tersedia: {", ".join(headers)}'
                )

        # Parse data rows
        for row_idx, row in enumerate(ws.iter_rows(min_row=2), start=2):
            row_data = {}
            is_empty = True
            for col_idx, cell in enumerate(row):
                if col_idx < len(headers) and headers[col_idx]:
                    value = str(cell.value).strip() if cell.value is not None else ''
                    row_data[headers[col_idx]] = value
                    if value:
                        is_empty = False

            if not is_empty:
                data_list.append(row_data)

        wb.close()

        if not data_list:
            errors.append('Tidak ada data ditemukan di Excel (hanya header tanpa data).')

    except Exception as e:
        errors.append(f'Error membaca file Excel: {str(e)}')

    return data_list, errors


def convert_docx_to_pdf(docx_path):
    """
    Convert a DOCX file to PDF.
    Tries docx2pdf (MS Word) first, then LibreOffice as fallback.

    Args:
        docx_path: Path to the DOCX file

    Returns:
        Path to the generated PDF file, or None if conversion failed
    """
    import tempfile
    import subprocess

    pdf_path = os.path.splitext(docx_path)[0] + '.pdf'

    # Method 1: docx2pdf (uses Microsoft Word on Windows)
    try:
        from docx2pdf import convert
        convert(docx_path, pdf_path)
        if os.path.exists(pdf_path):
            return pdf_path
    except Exception:
        pass

    # Method 2: LibreOffice headless
    try:
        output_dir = os.path.dirname(docx_path)
        result = subprocess.run(
            ['soffice', '--headless', '--convert-to', 'pdf',
             '--outdir', output_dir, docx_path],
            capture_output=True, text=True, timeout=60
        )
        if result.returncode == 0 and os.path.exists(pdf_path):
            return pdf_path
    except (FileNotFoundError, subprocess.TimeoutExpired):
        pass

    return None
