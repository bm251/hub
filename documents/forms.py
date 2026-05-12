from django import forms
from .models import DocumentTemplate, Signature


class TemplateUploadForm(forms.ModelForm):
    """Form untuk upload template DOCX."""

    ROLE_CHOICES = [
        ('PIMPINAN', 'Pimpinan'),
        ('DOSEN', 'Dosen'),
        ('TENDIK', 'Tendik/Laboran'),
        ('MAHASISWA', 'Mahasiswa'),
    ]
    
    allowed_roles = forms.MultipleChoiceField(
        choices=ROLE_CHOICES,
        required=False,
        widget=forms.CheckboxSelectMultiple,
        label='Akses Role',
        help_text='Pilih role yang diizinkan untuk melihat dan mencetak template ini.'
    )

    class Meta:
        model = DocumentTemplate
        fields = ['name', 'category', 'description', 'file', 'allowed_roles']
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Contoh: Surat Tugas Dinas Luar'
            }),
            'category': forms.Select(attrs={'class': 'form-select'}),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Deskripsi singkat tentang template ini'
            }),
            'file': forms.FileInput(attrs={
                'class': 'form-control',
                'accept': '.docx'
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.pk and self.instance.allowed_roles:
            self.initial['allowed_roles'] = self.instance.allowed_roles.split(',')

    def clean_allowed_roles(self):
        roles = self.cleaned_data.get('allowed_roles')
        if roles:
            return ','.join(roles)
        return ''

    def clean_file(self):
        file = self.cleaned_data.get('file')
        if file:
            if not file.name.endswith('.docx'):
                raise forms.ValidationError('Hanya file .docx yang diperbolehkan.')
            if file.size > 10 * 1024 * 1024:  # 10MB limit
                raise forms.ValidationError('Ukuran file maksimal 10MB.')
        return file


class SignatureForm(forms.ModelForm):
    """Form untuk upload tanda tangan."""

    class Meta:
        model = Signature
        fields = ['name', 'position', 'image']
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Nama penandatangan'
            }),
            'position': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Jabatan penandatangan'
            }),
            'image': forms.FileInput(attrs={
                'class': 'form-control',
                'accept': 'image/*'
            }),
        }


class ExcelUploadForm(forms.Form):
    """Form untuk upload file Excel (batch generate)."""

    excel_file = forms.FileField(
        label='File Excel',
        widget=forms.FileInput(attrs={
            'class': 'form-control',
            'accept': '.xlsx,.xls'
        }),
        help_text='Upload file Excel dengan header kolom sesuai placeholder template.'
    )
    signature = forms.ModelChoiceField(
        queryset=Signature.objects.filter(is_active=True),
        required=False,
        label='Tanda Tangan',
        widget=forms.Select(attrs={'class': 'form-select'}),
        empty_label='-- Tanpa Tanda Tangan --'
    )

    def clean_excel_file(self):
        file = self.cleaned_data.get('excel_file')
        if file:
            ext = file.name.split('.')[-1].lower()
            if ext not in ('xlsx', 'xls'):
                raise forms.ValidationError('Hanya file .xlsx atau .xls yang diperbolehkan.')
            if file.size > 10 * 1024 * 1024:
                raise forms.ValidationError('Ukuran file maksimal 10MB.')
        return file


class ArchiveSearchForm(forms.Form):
    """Form untuk pencarian arsip."""

    q = forms.CharField(
        required=False,
        label='',
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Cari nomor surat, nama, perihal...',
            'autofocus': True
        })
    )
    category = forms.ChoiceField(
        required=False,
        label='Kategori',
        choices=[('', 'Semua Kategori')] + DocumentTemplate.CATEGORY_CHOICES,
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    date_from = forms.DateField(
        required=False,
        label='Dari Tanggal',
        widget=forms.DateInput(attrs={
            'class': 'form-control',
            'type': 'date'
        })
    )
    date_to = forms.DateField(
        required=False,
        label='Sampai Tanggal',
        widget=forms.DateInput(attrs={
            'class': 'form-control',
            'type': 'date'
        })
    )
