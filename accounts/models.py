from django.contrib.auth.models import AbstractUser
from django.db import models

class CustomUser(AbstractUser):
    ROLE_CHOICES = [
        ('PIMPINAN', 'Pimpinan / Dekanat'),
        ('KTU', 'Kepala Tata Usaha (KTU)'),
        ('DOSEN', 'Dosen'),
        ('TENDIK', 'Tenaga Kependidikan / Laboran'),
        ('MAHASISWA', 'Mahasiswa'),
    ]

    role = models.CharField(
        max_length=20, 
        choices=ROLE_CHOICES, 
        default='MAHASISWA',
        verbose_name="Peran Pengguna"
    )
    
    nomor_induk = models.CharField(
        max_length=50, 
        blank=True, 
        null=True,
        verbose_name="NIP / NIK / NIM",
        help_text="Nomor Induk Pegawai, Kependudukan, atau Mahasiswa"
    )
    
    department = models.CharField(
        max_length=100, 
        blank=True, 
        null=True,
        verbose_name="Prodi / Unit Kerja"
    )

    def __str__(self):
        return f"{self.get_full_name() or self.username} - {self.get_role_display()}"
