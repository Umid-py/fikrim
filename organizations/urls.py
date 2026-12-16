from django.urls import path
from django.views.generic import RedirectView
from . import founder, views

urlpatterns = [
    path('', views.home, name='home'),
    path('kabinet/', views.dashboard, name='dashboard'),
    path('maxfiylik/', views.privacy, name='privacy'),
    path('founder/', founder.dashboard, name='founder_dashboard'),
    # Eski havola: endi ro'yxatdan o'tish allauth sahifasida
    path('register/', RedirectView.as_view(pattern_name='account_signup', permanent=False)),
    path('add/', views.add_organization, name='add_organization'),
    path('org/<uuid:org_id>/', views.organization_detail, name='org_detail'),
    path('org/<uuid:org_id>/tavsiya/', views.generate_recommendation, name='generate_recommendation'),
    path('org/<uuid:org_id>/qr.png', views.organization_qr, name='organization_qr'),
    path('org/<uuid:org_id>/edit/', views.edit_organization, name='edit_organization'),
    path('org/<uuid:org_id>/delete/', views.delete_organization, name='delete_organization'),
    path('feedback/<uuid:org_id>/', views.submit_feedback, name='submit_feedback'),
    path('feedback/success/', views.feedback_success, name='feedback_success'),
    path('feedback/cancel/', views.cancel_feedback, name='cancel_feedback'),
]
