from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import CustomUser

class CustomUserAdmin(UserAdmin):
    model = CustomUser
    list_display = ['username', 'email', 'first_name', 'last_name', 'role', 'nomor_induk', 'department', 'is_staff']
    list_filter = ['role', 'is_staff', 'is_active']
    fieldsets = UserAdmin.fieldsets + (
        ('Informasi Akademik / Kepegawaian', {'fields': ('role', 'nomor_induk', 'department')}),
    )
    add_fieldsets = UserAdmin.add_fieldsets + (
        ('Informasi Tambahan', {
            'classes': ('wide',),
            'fields': ('role', 'nomor_induk', 'department')}
        ),
    )

admin.site.register(CustomUser, CustomUserAdmin)
