from docx import Document

def create_sample_kolektif():
    doc = Document()
    
    doc.add_heading('SURAT TUGAS KOLEKTIF', 0)
    
    p = doc.add_paragraph('Nomor: {{nomor_surat}}\n')
    p.add_run('Yang bertanda tangan di bawah ini menugaskan kepada nama-nama berikut:')
    
    doc.add_paragraph('\n{{peserta}}\n')
    
    doc.add_paragraph('\nUntuk mengikuti kegiatan: {{kegiatan}} pada tanggal {{tanggal_kegiatan}}.')
    doc.add_paragraph('Demikian surat tugas ini dibuat agar dilaksanakan sebaik-baiknya.')
    
    doc.add_paragraph('\n\n\n{{tanda_tangan}}')
    
    import os
    output_dir = os.path.join(os.path.dirname(__file__), 'sample_templates')
    os.makedirs(output_dir, exist_ok=True)
    output_path = os.path.join(output_dir, 'template_surat_kolektif.docx')
    doc.save(output_path)
    print(f'Template kolektif saved to: {output_path}')

if __name__ == '__main__':
    create_sample_kolektif()
