from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from .forms import CustomLoginForm

def login_view(request):
    if request.user.is_authenticated:
        return redirect('portal_home')

    if request.method == 'POST':
        form = CustomLoginForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            messages.success(request, f"Selamat datang, {user.get_full_name() or user.username}!")
            return redirect('portal_home')
        else:
            messages.error(request, "Username atau password salah.")
    else:
        form = CustomLoginForm()

    return render(request, 'accounts/login.html', {'form': form})

def logout_view(request):
    logout(request)
    messages.info(request, "Anda telah berhasil logout.")
    return redirect('login')

@login_required
def portal_home(request):
    """
    Halaman utama portal yang berisi link ke berbagai aplikasi berdasarkan role.
    """
    return render(request, 'accounts/portal_home.html', {'title': 'Portal Utama'})

# Dummy views for applications
@login_required
def dummy_app(request):
    return render(request, 'accounts/dummy_dashboard.html', {'title': 'Aplikasi Sedang Dibangun'})

# Dummy dashboard views for scaffolding
@login_required
def pimpinan_dashboard(request):
    return render(request, 'accounts/dummy_dashboard.html', {'title': 'Dashboard Pimpinan'})

@login_required
def dosen_dashboard(request):
    return render(request, 'accounts/dummy_dashboard.html', {'title': 'Dashboard Dosen'})

@login_required
def tendik_dashboard(request):
    return render(request, 'accounts/dummy_dashboard.html', {'title': 'Dashboard Tendik'})

@login_required
def mahasiswa_dashboard(request):
    return render(request, 'accounts/dummy_dashboard.html', {'title': 'Dashboard Mahasiswa'})
