from django.db import models
from django.contrib.auth.models import User

# ─────────────────────────────────────────────────────────────────────────────
# SUBSCRIPTION PLAN OPTIONS
# FreeLoot uses: Free → Basic (₹99/mo) → Premium (₹199/mo)
# ─────────────────────────────────────────────────────────────────────────────

LABEL = [
    ('Null', 'Free'),
    ('Basic', 'Basic'),
    ('Standard', 'Standard'),
    ('Premium', 'Premium'),
]


class Plan(models.Model):
    label = models.CharField(max_length=45, choices=LABEL, default='Null')
    price = models.IntegerField(default=0, help_text='Price in INR (₹)')
    price_id = models.CharField(max_length=150, help_text='Razorpay plan/item ID')
    description = models.TextField(blank=True, default='')
    features = models.TextField(blank=True, default='', help_text='Comma-separated feature list')
    max_quality = models.CharField(max_length=10, default='480p')
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return f'{self.label} (₹{self.price}/mo)'

    def get_features_list(self):
        if self.features:
            return [f.strip() for f in self.features.split(',') if f.strip()]
        return []


def setNull():
    """Default plan — Free tier."""
    try:
        return Plan.objects.get(price_id='n-u-l-l').pk
    except Plan.DoesNotExist:
        return None


class Subscription(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    razorpay_customer_id = models.CharField(max_length=65, blank=True, null=True)
    razorpay_subscription_id = models.CharField(max_length=105, blank=True, null=True)
    plan = models.ForeignKey(
        Plan,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )
    active = models.BooleanField(default=False)
    is_premium = models.BooleanField(default=False, help_text='Has active paid subscription')
    started_at = models.DateTimeField(null=True, blank=True)
    expires_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        plan_name = self.plan.label if self.plan else 'Free'
        return f'{self.user.username} — {plan_name}'

    def plan_label(self):
        if self.plan:
            return self.plan.label
        return 'Null'
