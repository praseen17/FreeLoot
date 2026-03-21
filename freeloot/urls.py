"""FreeLoot URL Configuration

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/4.0/topics/http/urls/
"""

from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.contrib.auth import views as auth_views
from user import views as user_views
from user.forms import UserPasswordResetForm, UserSetPasswordForm

# ── FreeLoot Admin Branding ────────────────────────────────────────────────
admin.site.site_header = 'FreeLoot Administration'
admin.site.site_title = 'FreeLoot Administration'
admin.site.index_title = 'FreeLoot Dashboard'

urlpatterns = [
    # ── Admin ────────────────────────────────────────────────────────────────
    path('admin/logout/', user_views.userlogout, name='admin_logout'), # Intercept logout to avoid POST requirement
    path('admin/', admin.site.urls),

    # ── Main Apps ────────────────────────────────────────────────────────────
    path('', include('base.urls', namespace='base')),
    path('', include('user.urls', namespace='user')),
    path('', include('plan.urls', namespace='plan')),

    # ── Django Allauth (Google OAuth + email auth) ────────────────────────
    path('accounts/', include('allauth.urls')),

    # ── Password Reset Flow ───────────────────────────────────────────────
    path(
        'reset_password/',
        auth_views.PasswordResetView.as_view(
            template_name='reset_password.html',
            html_email_template_name='password_reset_email.html',
            from_email=settings.DEFAULT_FORM_EMAIL,
            subject_template_name='password_reset_subject.txt',
            form_class=UserPasswordResetForm,
        ),
        name='reset_password',
    ),
    path(
        'reset_password_sent/',
        auth_views.PasswordResetDoneView.as_view(template_name='reset_password_sent.html'),
        name='password_reset_done',
    ),
    path(
        'reset/<uidb64>/<token>/',
        auth_views.PasswordResetConfirmView.as_view(
            template_name='reset.html',
            form_class=UserSetPasswordForm,
        ),
        name='password_reset_confirm',
    ),
    path(
        'reset_password_complete/',
        auth_views.PasswordResetCompleteView.as_view(template_name='reset_password_complete.html'),
        name='password_reset_complete',
    ),
]

# Serve media files during development
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

# ── Custom Error Handlers ────────────────────────────────────────────────────
handler404 = 'base.views.pageNotFound'
handler500 = 'base.views.serverError'
handler403 = 'base.views.permissionDenied'
handler400 = 'base.views.badRequest'