from django.urls import path
from . import views

urlpatterns = [
    path('', views.portal_home, name='portal_home'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    
    # Dummy dashboards
    path('dummy/', views.dummy_app, name='dummy_app'),
]
