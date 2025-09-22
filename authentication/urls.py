from django.urls import path
from . import views

app_name = 'authentication'

urlpatterns = [
    # API endpoints
    path('api/register/', views.register_api, name='register_api'),
    path('api/login/', views.login_api, name='login_api'),
    path('api/logout/', views.logout_api, name='logout_api'),
    path('api/profile/', views.profile_api, name='profile_api'),
    path('api/update-profile/', views.update_profile_api, name='update_profile_api'),
    path('api/change-password/', views.change_password_api, name='change_password_api'),
    
    # Web interface
    path('register/', views.register_view, name='register'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('profile/', views.profile_view, name='profile'),
]