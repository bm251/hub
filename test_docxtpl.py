from docxtpl import DocxTemplate

doc = DocxTemplate('D:/tools/dev/surat-generator/sample_templates/template_surat_kolektif_v2.docx')
context = {'peserta': [{'no': '1', 'nama': 'Test', 'nik': '123'}], 'nomor_surat': '01', 'kegiatan': 'X', 'tanggal_kegiatan': 'Y', 'tanda_tangan': ''}
try:
    doc.render(context)
    print("Success")
except Exception as e:
    import traceback
    traceback.print_exc()
    print("\nXML SRC:")
    try:
        print(doc.get_xml()[:2000]) # just peek
    except:
        pass
