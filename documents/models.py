import os
from django.db import models
from django.urls import reverse


class DocumentTemplate(models.Model):
    """Template dokumen DOCX dengan placeholder."""

    CATEGORY_CHOICES = [
        ('surat_tugas', 'Surat Tugas'),
        ('sk', 'Surat Keputusan'),
        ('undangan', 'Undangan'),
        ('keterangan', 'Surat Keterangan'),
        ('pengantar', 'Surat Pengantar'),
        ('permohonan', 'Surat Permohonan'),
        ('perjanjian', 'Surat Perjanjian'),
        ('lainnya', 'Lainnya'),
    ]

    name = models.CharField('Nama Template', max_length=255)
    category = models.CharField(
        'Kategori', max_length=50,
        choices=CATEGORY_CHOICES, default='lainnya'
    )
    description = models.TextField('Deskripsi', blank=True)
    file = models.FileField('File Template', upload_to='templates/')
    placeholders = models.JSONField(
        'Placeholder', default=list, blank=True,
        help_text='Daftar placeholder yang terdeteksi dari template'
    )
    allowed_roles = models.CharField(
        'Akses Role', max_length=255, blank=True,
        help_text='Role yang bisa melihat template ini (pisahkan dengan koma). Kosongkan jika untuk semua.'
    )
    is_active = models.BooleanField('Aktif', default=True)
    created_at = models.DateTimeField('Dibuat', auto_now_add=True)
    updated_at = models.DateTimeField('Diperbarui', auto_now=True)

    class Meta:
        verbose_name = 'Template Dokumen'
        verbose_name_plural = 'Template Dokumen'
        ordering = ['-updated_at']

    def __str__(self):
        return f"{self.name} ({self.get_category_display()})"

    def get_absolute_url(self):
        return reverse('documents:template_detail', kwargs={'pk': self.pk})

    @property
    def filename(self):
        return os.path.basename(self.file.name) if self.file else ''


class Signature(models.Model):
    """Tanda tangan digital (gambar)."""

    name = models.CharField('Nama Penandatangan', max_length=255)
    position = models.CharField('Jabatan', max_length=255)
    image = models.ImageField('Gambar Tanda Tangan', upload_to='signatures/')
    is_active = models.BooleanField('Aktif', default=True)
    created_at = models.DateTimeField('Dibuat', auto_now_add=True)

    class Meta:
        verbose_name = 'Tanda Tangan'
        verbose_name_plural = 'Tanda Tangan'
        ordering = ['name']

    def __str__(self):
        return f"{self.name} - {self.position}"


class Archive(models.Model):
    """Arsip surat yang sudah digenerate."""

    template = models.ForeignKey(
        DocumentTemplate, on_delete=models.SET_NULL,
        null=True, related_name='archives',
        verbose_name='Template'
    )
    document_number = models.CharField(
        'Nomor Surat', max_length=255, blank=True, db_index=True
    )
    title = models.CharField('Perihal/Judul', max_length=500, db_index=True)
    recipient_name = models.CharField(
        'Nama Penerima', max_length=255, blank=True, db_index=True
    )
    recipient_position = models.CharField(
        'Jabatan Penerima', max_length=255, blank=True
    )
    data = models.JSONField(
        'Data Lengkap', default=dict,
        help_text='Semua data placeholder yang digunakan untuk generate'
    )
    signature = models.ForeignKey(
        Signature, on_delete=models.SET_NULL,
        null=True, blank=True, related_name='archives',
        verbose_name='Tanda Tangan'
    )
    generated_file = models.FileField(
        'File Hasil', upload_to='generated/%Y/%m/', blank=True
    )
    document_date = models.DateField('Tanggal Surat', null=True, blank=True)
    notes = models.TextField('Catatan', blank=True)
    batch = models.ForeignKey(
        'BatchGeneration', on_delete=models.SET_NULL,
        null=True, blank=True, related_name='archive_items',
        verbose_name='Batch'
    )
    created_at = models.DateTimeField('Dibuat', auto_now_add=True)
    updated_at = models.DateTimeField('Diperbarui', auto_now=True)

    class Meta:
        verbose_name = 'Arsip Surat'
        verbose_name_plural = 'Arsip Surat'
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.document_number or 'No Number'} - {self.title}"

    def get_absolute_url(self):
        return reverse('documents:archive_detail', kwargs={'pk': self.pk})

    @property
    def template_name(self):
        return self.template.name if self.template else 'Template Dihapus'

    @property
    def category_display(self):
        return self.template.get_category_display() if self.template else '-'


class BatchGeneration(models.Model):
    """Log batch generation (generate banyak surat sekaligus)."""

    template = models.ForeignKey(
        DocumentTemplate, on_delete=models.SET_NULL,
        null=True, related_name='batches',
        verbose_name='Template'
    )
    total_documents = models.IntegerField('Total Dokumen', default=0)
    excel_file = models.FileField(
        'File Excel', upload_to='uploads/excel/', blank=True
    )
    created_at = models.DateTimeField('Dibuat', auto_now_add=True)

    class Meta:
        verbose_name = 'Batch Generation'
        verbose_name_plural = 'Batch Generations'
        ordering = ['-created_at']

    def __str__(self):
        tpl = self.template.name if self.template else 'Unknown'
        return f"Batch {self.pk} - {tpl} ({self.total_documents} docs)"
