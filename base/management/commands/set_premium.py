"""
FreeLoot Management Command: set_premium

Usage:
    python manage.py set_premium <username> true
    python manage.py set_premium <username> false

Grants or revokes premium status for a user (for demo/evaluator use).
"""

from django.core.management.base import BaseCommand, CommandError
from django.contrib.auth.models import User
from plan.models import Subscription, Plan
from django.utils import timezone
from datetime import timedelta


class Command(BaseCommand):
    help = 'Grant or revoke FreeLoot premium status for a user'

    def add_arguments(self, parser):
        parser.add_argument('username', type=str, help='Username of the user')
        parser.add_argument(
            'status',
            type=str,
            choices=['true', 'false', '1', '0', 'yes', 'no'],
            help='true/false to grant/revoke premium',
        )
        parser.add_argument(
            '--plan',
            type=str,
            default='Premium',
            help='Plan label to assign (default: Premium)',
        )

    def handle(self, *args, **options):
        username = options['username']
        status = options['status'].lower() in ('true', '1', 'yes')
        plan_label = options['plan']

        try:
            user = User.objects.get(username=username)
        except User.DoesNotExist:
            raise CommandError(f'User "{username}" does not exist')

        sub, created = Subscription.objects.get_or_create(user=user)

        if status:
            # Grant premium
            try:
                plan = Plan.objects.get(label__iexact=plan_label)
                sub.plan = plan
            except Plan.DoesNotExist:
                self.stdout.write(self.style.WARNING(
                    f'Plan "{plan_label}" not found — setting is_premium without plan'
                ))

            sub.is_premium = True
            sub.active = True
            sub.started_at = timezone.now()
            sub.expires_at = timezone.now() + timedelta(days=30)
            sub.save()

            self.stdout.write(self.style.SUCCESS(
                f'✅ Premium GRANTED to "{username}" ({plan_label}, 30 days)'
            ))
        else:
            # Revoke premium
            sub.is_premium = False
            sub.active = False
            sub.save()

            self.stdout.write(self.style.SUCCESS(
                f'❌ Premium REVOKED from "{username}"'
            ))
