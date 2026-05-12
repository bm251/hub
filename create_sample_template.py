"""
Script to create a sample Surat Tugas DOCX template for testing.
Run: python create_sample_template.py
"""
from docx import Document
from docx.shared import Pt, Cm, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
import os

def create_surat_tugas_template():
    doc = Document()

    # Page margins
    for section in doc.sections:
        section.top_margin = Cm(2)
        section.bottom_margin = Cm(2)
        section.left_margin = Cm(3)
        section.right_margin = Cm(2)

    # Header - Kop Surat
    header = doc.add_paragraph()
    header.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = header.add_run('PEMERINTAH KOTA SURAKARTA')
    run.bold = True
    run.font.size = Pt(14)

    sub_header = doc.add_paragraph()
    sub_header.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = sub_header.add_run('DINAS PENDIDIKAN DAN KEBUDAYAAN')
    run.bold = True
    run.font.size = Pt(16)

    address = doc.add_paragraph()
    address.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = address.add_run('Jl. Contoh No. 123, Kota Surakarta')
    run.font.size = Pt(10)

    # Separator line
    doc.add_paragraph('_' * 70)

    # Title
    title = doc.add_paragraph()
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = title.add_run('SURAT TUGAS')
    run.bold = True
    run.font.size = Pt(14)
    run.underline = True

    # Nomor Surat
    nomor = doc.add_paragraph()
    nomor.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = nomor.add_run('Nomor: {{nomor_surat}}')
    run.font.size = Pt(11)

    doc.add_paragraph()  # spacer

    # Body
    body1 = doc.add_paragraph()
    run = body1.add_run('Yang bertanda tangan di bawah ini:')
    run.font.size = Pt(11)

    # Penandatangan info (table)
    table1 = doc.add_table(rows=3, cols=2)
    table1.columns[0].width = Cm(4)
    table1.columns[1].width = Cm(12)

    cells = [
        ('Nama', '{{nama_pejabat}}'),
        ('NIP', '{{nip_pejabat}}'),
        ('Jabatan', '{{jabatan_pejabat}}'),
    ]
    for i, (label, value) in enumerate(cells):
        table1.rows[i].cells[0].text = label
        table1.rows[i].cells[1].text = f': {value}'

    doc.add_paragraph()

    body2 = doc.add_paragraph()
    run = body2.add_run('Dengan ini menugaskan kepada:')
    run.font.size = Pt(11)

    # Yang ditugaskan (table)
    table2 = doc.add_table(rows=4, cols=2)
    table2.columns[0].width = Cm(4)
    table2.columns[1].width = Cm(12)

    cells2 = [
        ('Nama', '{{nama}}'),
        ('NIP', '{{nip}}'),
        ('Pangkat/Gol', '{{pangkat}}'),
        ('Jabatan', '{{jabatan}}'),
    ]
    for i, (label, value) in enumerate(cells2):
        table2.rows[i].cells[0].text = label
        table2.rows[i].cells[1].text = f': {value}'

    doc.add_paragraph()

    # Untuk
    body3 = doc.add_paragraph()
    run = body3.add_run('Untuk: {{tujuan_tugas}}')
    run.font.size = Pt(11)

    body4 = doc.add_paragraph()
    run = body4.add_run('Tempat: {{tempat_tugas}}')
    run.font.size = Pt(11)

    body5 = doc.add_paragraph()
    run = body5.add_run('Tanggal: {{tanggal_mulai}} s/d {{tanggal_selesai}}')
    run.font.size = Pt(11)

    doc.add_paragraph()

    body6 = doc.add_paragraph()
    run = body6.add_run('Demikian Surat Tugas ini dibuat untuk dilaksanakan dengan penuh tanggung jawab.')
    run.font.size = Pt(11)

    doc.add_paragraph()
    doc.add_paragraph()

    # Tanda tangan section
    ttd = doc.add_paragraph()
    ttd.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    run = ttd.add_run('{{kota}}, {{tanggal_surat}}')
    run.font.size = Pt(11)

    jabatan_ttd = doc.add_paragraph()
    jabatan_ttd.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    run = jabatan_ttd.add_run('{{jabatan_pejabat}}')
    run.font.size = Pt(11)

    # Space for signature
    doc.add_paragraph()
    doc.add_paragraph()

    nama_ttd = doc.add_paragraph()
    nama_ttd.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    run = nama_ttd.add_run('{{nama_pejabat}}')
    run.bold = True
    run.underline = True
    run.font.size = Pt(11)

    nip_ttd = doc.add_paragraph()
    nip_ttd.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    run = nip_ttd.add_run('NIP. {{nip_pejabat}}')
    run.font.size = Pt(11)

    # Save
    output_dir = os.path.join(os.path.dirname(__file__), 'sample_templates')
    os.makedirs(output_dir, exist_ok=True)
    output_path = os.path.join(output_dir, 'template_surat_tugas.docx')
    doc.save(output_path)
    print(f'Template saved to: {output_path}')
    return output_path


if __name__ == '__main__':
    create_surat_tugas_template()
    print('Done!')
