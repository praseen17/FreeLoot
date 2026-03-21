from django.core.management.base import BaseCommand
from plan.models import Plan, Subscription

class Command(BaseCommand):
    help = 'Creates the default Razorpay pricing plans: Free, Basic, Mid, Premium'

    def handle(self, *args, **options):
        # Clear existing active plans
        Plan.objects.all().update(is_active=False)

        # 1. Free/Demo Plan
        Plan.objects.update_or_create(
            label='Free',
            defaults={
                'price': 0,
                'price_id': 'free_demo_1',
                'description': 'A free taste of FreeLoot cinematic experience.',
                'features': '720p HD streaming,Ad-supported,Limited library access,Cancel anytime',
                'max_quality': '720p',
                'is_active': True,
            }
        )

        # 2. Basic Plan
        Plan.objects.update_or_create(
            label='Basic',
            defaults={
                'price': 149,
                'price_id': 'basic_tier_rz',
                'description': 'Great for single viewers on phones and tablets.',
                'features': '1080p FHD streaming,Ad-free movies,Downloads on 1 device,Cancel anytime',
                'max_quality': '1080p',
                'is_active': True,
            }
        )

        # 3. Mid Plan
        Plan.objects.update_or_create(
            label='Mid',
            defaults={
                'price': 299,
                'price_id': 'mid_tier_rz',
                'description': 'Perfect for couples. Watch on multiple devices.',
                'features': '4K UHD streaming,Ad-free TV & movies,Downloads on 2 devices,Priority support',
                'max_quality': '4K',
                'is_active': True,
            }
        )

        # 4. Premium Plan
        Plan.objects.update_or_create(
            label='Premium',
            defaults={
                'price': 499,
                'price_id': 'premium_tier_rz',
                'description': 'The ultimate FreeLoot cinematic experience for the whole family.',
                'features': '4K + HDR streaming,Spatial Audio / Atmos,Downloads on 4 devices,Watch offline on all devices,Exclusive early releases',
                'max_quality': '4K+HDR',
                'is_active': True,
            }
        )

        self.stdout.write(self.style.SUCCESS('Successfully configured Free, Basic, Mid, and Premium plans!'))
