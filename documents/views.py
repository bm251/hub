import io
import os
import zipfile
from datetime import date

from django.shortcuts import render, redirect, get_object_or_404
from django.http import HttpResponse, Http404
from django.contrib import messages
from django.core.files.base import ContentFile
from django.core.paginator import Paginator
from django.db.models import Q, Count
from django.db.models.functions import TruncMonth
from django.utils import timezone

from .models import DocumentTemplate, Signature, Archive, BatchGeneration
from .forms import (
    TemplateUploadForm, SignatureForm, ExcelUploadForm, ArchiveSearchForm
)
from .utils import extract_placeholders, generate_document, parse_excel, extract_metadata_from_data, convert_docx_to_pdf, generate_document_kolektif


# ─── Dashboard ──────────────────────────────────────────────────────────────────

def dashboard(request):
    """Dashboard utama dengan statistik."""
    total_templates = DocumentTemplate.objects.filter(is_active=True).count()
    total_archives = Archive.objects.count()
    total_this_month = Archive.objects.filter(
        created_at__year=timezone.now().year,
        created_at__month=timezone.now().month
    ).count()

    recent_archives = Archive.objects.select_related('template')[:5]
    templates = DocumentTemplate.objects.filter(is_active=True)[:6]

    # Monthly stats for chart (last 6 months)
    monthly_stats = (
        Archive.objects
        .annotate(month=TruncMonth('created_at'))
        .values('month')
        .annotate(count=Count('id'))
        .order_by('month')
    )[:6]

    # Category stats
    category_stats = (
        Archive.objects
        .filter(template__isnull=False)
        .values('template__category')
        .annotate(count=Count('id'))
        .order_by('-count')
    )

    context = {
        'total_templates': total_templates,
        'total_archives': total_archives,
        'total_this_month': total_this_month,
        'recent_archives': recent_archives,
        'templates': templates,
        'monthly_stats': list(monthly_stats),
        'category_stats': list(category_stats),
    }
    return render(request, 'documents/dashboard.html', context)


# ─── Template Management ────────────────────────────────────────────────────────

from django.db.models import Q
from django.contrib.auth.decorators import login_required

@login_required
def template_list(request):
    """Daftar semua template."""
    if request.user.role in ['KTU', 'PIMPINAN'] or request.user.is_superuser:
        templates = DocumentTemplate.objects.all()
    else:
        # User biasa hanya melihat template yang memiliki role mereka
        templates = DocumentTemplate.objects.filter(
            allowed_roles__icontains=request.user.role
        )
    return render(request, 'documents/template_list.html', {'templates': templates})


def template_upload(request):
    """Upload template DOCX baru."""
    if request.method == 'POST':
        form = TemplateUploadForm(request.POST, request.FILES)
        if form.is_valid():
            template = form.save(commit=False)
            # Extract placeholders from uploaded DOCX
            try:
                placeholders = extract_placeholders(request.FILES['file'])
                template.placeholders = placeholders
                template.save()
                messages.success(
                    request,
                    f'Template "{template.name}" berhasil diupload! '
                    f'Ditemukan {len(placeholders)} placeholder: {", ".join(placeholders)}'
                )
                return redirect('documents:template_list')
            except Exception as e:
                messages.error(request, f'Error membaca file DOCX: {str(e)}')
    else:
        form = TemplateUploadForm()
    return render(request, 'documents/template_upload.html', {'form': form})


def template_delete(request, pk):
    """Hapus template."""
    template = get_object_or_404(DocumentTemplate, pk=pk)
    if request.method == 'POST':
        name = template.name
        template.delete()
        messages.success(request, f'Template "{name}" berhasil dihapus.')
        return redirect('documents:template_list')
    return render(request, 'documents/template_confirm_delete.html', {'template': template})


# ─── Signature Management ───────────────────────────────────────────────────────

def signature_list(request):
    """Daftar tanda tangan."""
    signatures = Signature.objects.all()
    return render(request, 'documents/signature_list.html', {'signatures': signatures})


def signature_upload(request):
    """Upload tanda tangan baru."""
    if request.method == 'POST':
        form = SignatureForm(request.POST, request.FILES)
        if form.is_valid():
            form.save()
            messages.success(request, 'Tanda tangan berhasil ditambahkan!')
            return redirect('documents:signature_list')
    else:
        form = SignatureForm()
    return render(request, 'documents/signature_upload.html', {'form': form})


def signature_delete(request, pk):
    """Hapus tanda tangan."""
    sig = get_object_or_404(Signature, pk=pk)
    if request.method == 'POST':
        sig.delete()
        messages.success(request, 'Tanda tangan berhasil dihapus.')
        return redirect('documents:signature_list')
    return render(request, 'documents/signature_confirm_delete.html', {'signature': sig})


# ─── Generate Documents ─────────────────────────────────────────────────────────

def generate_single(request, pk):
    """Generate surat satu-per-satu (form manual)."""
    template = get_object_or_404(DocumentTemplate, pk=pk, is_active=True)
    signatures = Signature.objects.filter(is_active=True)

    if request.method == 'POST':
        # Collect form data based on placeholders
        data = {}
        for placeholder in template.placeholders:
            data[placeholder] = request.POST.get(placeholder, '')

        signature_id = request.POST.get('signature')
        signature = None
        if signature_id:
            signature = Signature.objects.filter(pk=signature_id).first()

        try:
            # Generate document
            output = generate_document(template.file.path, data, signature)

            # Determine document metadata
            doc_number, title, recipient, recipient_pos, doc_date_str = \
                extract_metadata_from_data(data, template.name)

            # Parse date if provided
            doc_date = None
            if doc_date_str:
                try:
                    from datetime import datetime
                    for fmt in ('%Y-%m-%d', '%d-%m-%Y', '%d/%m/%Y', '%d %B %Y'):
                        try:
                            doc_date = datetime.strptime(doc_date_str, fmt).date()
                            break
                        except ValueError:
                            continue
                except Exception:
                    pass

            # Save to archive
            archive = Archive.objects.create(
                template=template,
                document_number=doc_number,
                title=title,
                recipient_name=recipient,
                recipient_position=recipient_pos,
                data=data,
                signature=signature,
                document_date=doc_date or date.today(),
            )

            # Save generated file
            safe_name = f"surat_{archive.pk}_{doc_number or 'no_number'}.docx"
            safe_name = "".join(c for c in safe_name if c.isalnum() or c in ('_', '-', '.'))
            archive.generated_file.save(safe_name, ContentFile(output.read()))
            archive.save()

            messages.success(request, f'Surat berhasil digenerate dan disimpan ke arsip!')
            return redirect('documents:archive_detail', pk=archive.pk)

        except Exception as e:
            messages.error(request, f'Error generate dokumen: {str(e)}')

    context = {
        'template': template,
        'placeholders': template.placeholders,
        'signatures': signatures,
    }
    return render(request, 'documents/generate_single.html', context)


def generate_batch(request, pk):
    """Generate surat batch dari Excel."""
    template = get_object_or_404(DocumentTemplate, pk=pk, is_active=True)

    if request.method == 'POST':
        form = ExcelUploadForm(request.POST, request.FILES)
        if form.is_valid():
            excel_file = form.cleaned_data['excel_file']
            signature = form.cleaned_data.get('signature')

            # Parse Excel
            data_list, errors = parse_excel(excel_file, template.placeholders)

            if errors:
                for error in errors:
                    messages.warning(request, error)

            if data_list:
                # Create batch record
                batch = BatchGeneration.objects.create(
                    template=template,
                    total_documents=len(data_list),
                )
                batch.excel_file.save(excel_file.name, excel_file)
                batch.save()

                generated_count = 0
                for row_data in data_list:
                    try:
                        output = generate_document(template.file.path, row_data, signature)

                        doc_number, title, recipient, recipient_pos, _ = \
                            extract_metadata_from_data(row_data, template.name)

                        archive = Archive.objects.create(
                            template=template,
                            document_number=doc_number,
                            title=title,
                            recipient_name=recipient,
                            recipient_position=recipient_pos,
                            data=row_data,
                            signature=signature,
                            document_date=date.today(),
                            batch=batch,
                        )

                        safe_name = f"surat_{archive.pk}_{doc_number or 'no_number'}.docx"
                        safe_name = "".join(c for c in safe_name if c.isalnum() or c in ('_', '-', '.'))
                        archive.generated_file.save(safe_name, ContentFile(output.read()))
                        archive.save()
                        generated_count += 1

                    except Exception as e:
                        messages.error(
                            request,
                            f'Error pada baris {row_data}: {str(e)}'
                        )

                messages.success(
                    request,
                    f'Berhasil generate {generated_count} dari {len(data_list)} surat!'
                )
                return redirect('documents:archive_list')
            else:
                messages.error(request, 'Tidak ada data yang valid di file Excel.')
    else:
        form = ExcelUploadForm()

    context = {
        'template': template,
        'form': form,
        'placeholders': template.placeholders,
    }
    return render(request, 'documents/generate_batch.html', context)


def generate_kolektif(request, pk):
    """Generate surat kolektif dengan tabel daftar peserta dinamis."""
    template = get_object_or_404(DocumentTemplate, pk=pk, is_active=True)
    signatures = Signature.objects.filter(is_active=True)

    if request.method == 'POST':
        # 1. Ambil data utama (non-tabel)
        data = {}
        for placeholder in template.placeholders:
            if request.POST.get(placeholder):
                data[placeholder] = request.POST.get(placeholder)

        # 2. Ambil data list peserta dari dynamic form
        peserta_list = []
        nomor_list = request.POST.getlist('peserta_no[]')
        nama_list = request.POST.getlist('peserta_nama[]')
        nik_list = request.POST.getlist('peserta_nik[]')
        
        for i in range(len(nama_list)):
            if nama_list[i].strip():
                peserta_list.append({
                    'no': nomor_list[i] if i < len(nomor_list) else str(i+1),
                    'nama': nama_list[i],
                    'nik': nik_list[i] if i < len(nik_list) else '',
                })
        
        data['peserta'] = peserta_list

        signature_id = request.POST.get('signature')
        signature = None
        if signature_id:
            signature = Signature.objects.filter(pk=signature_id).first()

        try:
            # Generate document using custom python-docx table injection
            output = generate_document_kolektif(template.file.path, data, signature)

            # Determine document metadata
            doc_number, title, recipient, recipient_pos, doc_date_str = \
                extract_metadata_from_data(data, template.name)

            doc_date = date.today()
            if doc_date_str:
                try:
                    from datetime import datetime
                    for fmt in ('%Y-%m-%d', '%d-%m-%Y', '%d/%m/%Y', '%d %B %Y'):
                        try:
                            doc_date = datetime.strptime(doc_date_str, fmt).date()
                            break
                        except ValueError:
                            continue
                except Exception:
                    pass

            # Save to archive
            archive = Archive.objects.create(
                template=template,
                document_number=doc_number,
                title=title,
                recipient_name=recipient or 'Kolektif',
                recipient_position=recipient_pos,
                data=data,  # Contains the list too!
                signature=signature,
                document_date=doc_date,
            )

            safe_name = f"surat_{archive.pk}_{doc_number or 'kolektif'}.docx"
            safe_name = "".join(c for c in safe_name if c.isalnum() or c in ('_', '-', '.'))
            archive.generated_file.save(safe_name, ContentFile(output.read()))
            archive.save()

            messages.success(request, f'Surat kolektif berhasil digenerate!')
            return redirect('documents:archive_detail', pk=archive.pk)

        except Exception as e:
            messages.error(request, f'Error generate dokumen kolektif: {str(e)}')

    # Filter out table placeholders so they don't appear in the main form
    ignored_placeholders = {'peserta', 'tabel', 'table', 'daftar_peserta'}
    display_placeholders = [p for p in template.placeholders if p.lower() not in ignored_placeholders]

    context = {
        'template': template,
        'placeholders': display_placeholders,
        'signatures': signatures,
    }
    return render(request, 'documents/generate_kolektif.html', context)


# ─── Archive ─────────────────────────────────────────────────────────────────────

def archive_list(request):
    """Daftar arsip dengan pencarian dan filter."""
    form = ArchiveSearchForm(request.GET)
    archives = Archive.objects.select_related('template', 'signature')

    if form.is_valid():
        q = form.cleaned_data.get('q')
        category = form.cleaned_data.get('category')
        date_from = form.cleaned_data.get('date_from')
        date_to = form.cleaned_data.get('date_to')

        if q:
            archives = archives.filter(
                Q(document_number__icontains=q) |
                Q(title__icontains=q) |
                Q(recipient_name__icontains=q) |
                Q(notes__icontains=q)
            )

        if category:
            archives = archives.filter(template__category=category)

        if date_from:
            archives = archives.filter(document_date__gte=date_from)

        if date_to:
            archives = archives.filter(document_date__lte=date_to)

    # Sorting
    sort = request.GET.get('sort', '-created_at')
    valid_sorts = ['created_at', '-created_at', 'document_number', '-document_number',
                   'title', '-title', 'document_date', '-document_date']
    if sort in valid_sorts:
        archives = archives.order_by(sort)

    paginator = Paginator(archives, 20)
    page = request.GET.get('page')
    archives_page = paginator.get_page(page)

    context = {
        'archives': archives_page,
        'form': form,
        'sort': sort,
        'total_count': paginator.count,
    }
    return render(request, 'documents/archive_list.html', context)


def archive_detail(request, pk):
    """Detail arsip surat."""
    archive = get_object_or_404(Archive.objects.select_related('template', 'signature'), pk=pk)
    return render(request, 'documents/archive_detail.html', {'archive': archive})


def archive_download(request, pk):
    """Download file surat dari arsip."""
    archive = get_object_or_404(Archive, pk=pk)
    if not archive.generated_file:
        raise Http404('File tidak ditemukan.')

    file_path = archive.generated_file.path
    if not os.path.exists(file_path):
        raise Http404('File tidak ditemukan di disk.')

    with open(file_path, 'rb') as f:
        file_content = f.read()

    filename = os.path.basename(archive.generated_file.name)
    response = HttpResponse(
        file_content,
        content_type='application/vnd.openxmlformats-officedocument.wordprocessingml.document'
    )
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    return response


def archive_download_pdf(request, pk):
    """Download file surat sebagai PDF (konversi dari DOCX)."""
    archive = get_object_or_404(Archive, pk=pk)
    if not archive.generated_file:
        raise Http404('File tidak ditemukan.')

    docx_path = archive.generated_file.path
    if not os.path.exists(docx_path):
        raise Http404('File DOCX tidak ditemukan di disk.')

    # Convert to PDF
    pdf_path = convert_docx_to_pdf(docx_path)
    if not pdf_path or not os.path.exists(pdf_path):
        messages.error(
            request,
            'Gagal konversi ke PDF. Pastikan Microsoft Word atau LibreOffice terinstall.'
        )
        return redirect('documents:archive_detail', pk=pk)

    with open(pdf_path, 'rb') as f:
        pdf_content = f.read()

    # Clean up the temporary PDF file
    try:
        os.remove(pdf_path)
    except OSError:
        pass

    filename = os.path.splitext(os.path.basename(archive.generated_file.name))[0] + '.pdf'
    response = HttpResponse(pdf_content, content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    return response


def archive_download_zip(request):
    """Download multiple arsip as ZIP. IDs passed via GET params."""
    ids = request.GET.getlist('ids')
    if not ids:
        messages.error(request, 'Pilih arsip yang ingin didownload.')
        return redirect('documents:archive_list')

    archives = Archive.objects.filter(pk__in=ids, generated_file__isnull=False)

    zip_buffer = io.BytesIO()
    with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zf:
        for archive in archives:
            if archive.generated_file:
                filename = os.path.basename(archive.generated_file.name)
                zf.writestr(filename, archive.generated_file.read())

    zip_buffer.seek(0)
    response = HttpResponse(zip_buffer.read(), content_type='application/zip')
    response['Content-Disposition'] = f'attachment; filename="arsip_surat_{date.today()}.zip"'
    return response


def archive_regenerate(request, pk):
    """Re-generate surat dari data arsip yang ada."""
    archive = get_object_or_404(Archive.objects.select_related('template', 'signature'), pk=pk)

    if not archive.template:
        messages.error(request, 'Template asli sudah dihapus, tidak bisa re-generate.')
        return redirect('documents:archive_detail', pk=pk)

    if request.method == 'POST':
        try:
            output = generate_document(
                archive.template.file.path,
                archive.data,
                archive.signature
            )

            # Update the generated file
            safe_name = f"surat_{archive.pk}_regen.docx"
            archive.generated_file.save(safe_name, ContentFile(output.read()))
            archive.save()

            messages.success(request, 'Surat berhasil di-generate ulang!')
        except Exception as e:
            messages.error(request, f'Error re-generate: {str(e)}')

    return redirect('documents:archive_detail', pk=pk)


def archive_delete(request, pk):
    """Hapus arsip."""
    archive = get_object_or_404(Archive, pk=pk)
    if request.method == 'POST':
        archive.delete()
        messages.success(request, 'Arsip berhasil dihapus.')
        return redirect('documents:archive_list')
    return render(request, 'documents/archive_confirm_delete.html', {'archive': archive})


def archive_export_excel(request):
    """Export daftar arsip ke Excel."""
    from openpyxl import Workbook

    archives = Archive.objects.select_related('template').order_by('-created_at')

    # Apply same filters as archive_list
    form = ArchiveSearchForm(request.GET)
    if form.is_valid():
        q = form.cleaned_data.get('q')
        category = form.cleaned_data.get('category')
        date_from = form.cleaned_data.get('date_from')
        date_to = form.cleaned_data.get('date_to')

        if q:
            archives = archives.filter(
                Q(document_number__icontains=q) |
                Q(title__icontains=q) |
                Q(recipient_name__icontains=q)
            )
        if category:
            archives = archives.filter(template__category=category)
        if date_from:
            archives = archives.filter(document_date__gte=date_from)
        if date_to:
            archives = archives.filter(document_date__lte=date_to)

    wb = Workbook()
    ws = wb.active
    ws.title = 'Arsip Surat'

    # Header
    headers = ['No', 'Nomor Surat', 'Perihal', 'Penerima', 'Jabatan',
               'Tanggal Surat', 'Jenis', 'Tanggal Dibuat']
    ws.append(headers)

    for idx, archive in enumerate(archives, 1):
        ws.append([
            idx,
            archive.document_number,
            archive.title,
            archive.recipient_name,
            archive.recipient_position,
            str(archive.document_date) if archive.document_date else '',
            archive.category_display,
            archive.created_at.strftime('%Y-%m-%d %H:%M'),
        ])

    output = io.BytesIO()
    wb.save(output)
    output.seek(0)

    response = HttpResponse(
        output.read(),
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )
    response['Content-Disposition'] = f'attachment; filename="arsip_surat_{date.today()}.xlsx"'
    return response
