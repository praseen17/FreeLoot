"""
FreeLoot Payment Views
Supports: Razorpay integration (real) + Dummy payment fallback for demo.
Toggle DUMMY_PAYMENT_MODE in settings.py.
"""

import json
from django.http import Http404, JsonResponse, HttpResponseBadRequest
from django.views.decorators.csrf import csrf_exempt
from django.shortcuts import redirect, render, get_object_or_404
from django.core.exceptions import ObjectDoesNotExist
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils import timezone
from datetime import timedelta
from django.conf import settings

from .models import Plan, Subscription
import razorpay

def get_razorpay_client():
    if hasattr(settings, 'RAZORPAY_KEY_ID') and hasattr(settings, 'RAZORPAY_KEY_SECRET'):
        return razorpay.Client(auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET))
    return None

def isSubscribed(request):
    """Return True if the current user has an active paid subscription."""
    if request.user.is_authenticated:
        try:
            sub = Subscription.objects.get(user=request.user)
            return sub.is_premium or (sub.plan and sub.plan.label not in ('Null', 'Free', ''))
        except Subscription.DoesNotExist:
            return False
    return False

# ─────────────────────────────────────────────────────────────────────────────
# PLANS PAGE
# ─────────────────────────────────────────────────────────────────────────────
def plans(request):
    if isSubscribed(request):
        return redirect('user:profile')

    all_plans = Plan.objects.filter(is_active=True).exclude(label='Null').order_by('price')
    context = {
        'plans': all_plans,
        'dummy_mode': settings.DUMMY_PAYMENT_MODE,
    }
    return render(request, 'plans.html', context)

# ─────────────────────────────────────────────────────────────────────────────
# DUMMY PAYMENT / RAZORPAY CHECKOUT ROUTER
# ─────────────────────────────────────────────────────────────────────────────
@login_required(login_url='user:login')
def dummyPayment(request, plan_id):
    """
    If dummy mode: sets premium instantly.
    If real mode: redirects to razorpay checkout.
    """
    plan_obj = get_object_or_404(Plan, id=plan_id)
    
    if settings.DUMMY_PAYMENT_MODE:
        sub, _ = Subscription.objects.get_or_create(user=request.user)
        sub.plan = plan_obj
        sub.is_premium = True
        sub.active = True
        sub.started_at = timezone.now()
        sub.expires_at = timezone.now() + timedelta(days=30)
        sub.save()
        messages.success(request, f"🎉 You're now a FreeLoot {plan_obj.label} subscriber! (Demo Mode)")
        return redirect('base:home')
    else:
        # Real Razorpay flow
        client = get_razorpay_client()
        if not client:
            messages.error(request, 'Payment gateway not configured.')
            return redirect('plan:plans')
            
        amount_in_paise = plan_obj.price * 100
        
        # Bypass Razorpay for Free (0 amount)
        if amount_in_paise == 0:
            sub, _ = Subscription.objects.get_or_create(user=request.user)
            sub.plan = plan_obj
            sub.active = True
            sub.started_at = timezone.now()
            sub.save()
            messages.success(request, f"🎉 You're now a FreeLoot {plan_obj.label} user!")
            return redirect('base:home')

        currency = 'INR'
        
        # Create Razorpay Order
        razorpay_order = client.order.create({
            'amount': amount_in_paise,
            'currency': currency,
            'payment_capture': '1' # Auto capture
        })
        
        context = {
            'plan': plan_obj,
            'order_id': razorpay_order['id'],
            'amount': amount_in_paise,
            'razorpay_key_id': settings.RAZORPAY_KEY_ID,
            'currency': currency,
        }
        return render(request, 'razorpay_checkout.html', context)

# ─────────────────────────────────────────────────────────────────────────────
# REAL RAZORPAY PAYMENT CALLBACK
# ─────────────────────────────────────────────────────────────────────────────
@csrf_exempt
@login_required
def razorpay_callback(request):
    """Verify Razorpay payment signature and grant subscription."""
    if request.method == "POST":
        razorpay_payment_id = request.POST.get('razorpay_payment_id', '')
        razorpay_order_id = request.POST.get('razorpay_order_id', '')
        razorpay_signature = request.POST.get('razorpay_signature', '')
        plan_id = request.POST.get('plan_id', '')
        
        client = get_razorpay_client()
        if not client:
            return HttpResponseBadRequest("Gateway error")
            
        params_dict = {
            'razorpay_order_id': razorpay_order_id,
            'razorpay_payment_id': razorpay_payment_id,
            'razorpay_signature': razorpay_signature
        }
        
        try:
            # Verify the payment signature
            client.utility.verify_payment_signature(params_dict)
            
            # Payment Successful, allocate plan
            plan_obj = get_object_or_404(Plan, id=plan_id)
            sub, _ = Subscription.objects.get_or_create(user=request.user)
            sub.plan = plan_obj
            sub.is_premium = True
            sub.active = True
            sub.started_at = timezone.now()
            sub.expires_at = timezone.now() + timedelta(days=30)
            sub.razorpay_subscription_id = razorpay_order_id # Storing order ID as subscription ref
            sub.save()
            
            messages.success(request, f'🎉 Payment successful! You are now subscribed to {plan_obj.label}.')
            return redirect('base:home')
            
        except razorpay.errors.SignatureVerificationError:
            messages.error(request, 'Payment verification failed. Please try again.')
            return redirect('plan:plans')
            
    messages.error(request, 'Invalid request method.')
    return redirect('plan:plans')


# ─────────────────────────────────────────────────────────────────────────────
# CANCEL SUBSCRIPTION
# ─────────────────────────────────────────────────────────────────────────────
@login_required(login_url='user:login')
def cancelSubscription(request):
    """Cancel an active subscription."""
    if request.method == 'POST' or request.method == 'GET':
        try:
            sub = Subscription.objects.get(user=request.user)
            sub.is_premium = False
            sub.active = False
            sub.plan = None
            sub.razorpay_subscription_id = None
            sub.save()
            messages.success(request, 'Subscription cancelled.')
        except Exception as e:
            messages.error(request, f'Error cancelling subscription: {e}')
    return redirect('user:profile')
