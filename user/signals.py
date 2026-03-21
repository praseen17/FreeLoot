"""
FreeLoot User Signals
Handles automatic profile creation and welcome emails.
"""

from django.contrib.auth.models import User
from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.utils.html import strip_tags
from django.conf import settings

from plan.models import Subscription
from .models import Profile


# ─────────────────────────────────────────────────────────────────────────────
# Create a Profile when a new User is registered
# ─────────────────────────────────────────────────────────────────────────────

@receiver(post_save, sender=User)
def createProfile(sender, instance, created, **kwargs):
    if created:
        user = instance

        # Create Profile
        profile = Profile.objects.create(
            user=user,
            name=user.first_name or user.username,
            username=user.username,
            email=user.email,
        )

        # Create Subscription record
        Subscription.objects.create(
            user=user,
            razorpay_customer_id='dummy_customer',
        )

        # Send welcome email (silently fail in dev with console backend)
        try:
            context = {'user': profile, 'site_name': 'FreeLoot'}
            subject = 'Welcome to FreeLoot! 🎬'
            html_message = render_to_string('welcome_email.html', context)
            plain_message = strip_tags(html_message)

            send_mail(
                subject,
                plain_message,
                settings.DEFAULT_FORM_EMAIL,
                [profile.email] if profile.email else [],
                html_message=html_message,
                fail_silently=True,
            )
        except Exception as e:
            print(f'[FreeLoot] Welcome email failed: {e}')


# ─────────────────────────────────────────────────────────────────────────────
# Sync Profile changes back to User model
# ─────────────────────────────────────────────────────────────────────────────

@receiver(post_save, sender=Profile)
def updateProfile(sender, instance, created, **kwargs):
    if not created:
        profile = instance
        user = profile.user
        user.first_name = profile.name
        user.username = profile.username
        user.email = profile.email or user.email
        user.save()


# ─────────────────────────────────────────────────────────────────────────────
# Delete User when Profile is deleted
# ─────────────────────────────────────────────────────────────────────────────

@receiver(post_delete, sender=Profile)
def deleteUser(sender, instance, **kwargs):
    try:
        instance.user
    except User.DoesNotExist:
        pass
    else:
        instance.user.delete()