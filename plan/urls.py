from django.urls import path
from . import views

app_name = 'plan'

urlpatterns = [
    # Plans page
    path('setup/', views.plans, name='plans'),
    
    # Unified Dummy / Razorpay Router
    path('checkout/<int:plan_id>/', views.dummyPayment, name='dummy-pay'),
    
    # Real payment callback
    path('razorpay/callback/', views.razorpay_callback, name='razorpay-callback'),
    
    # Cancel active subscription
    path('cancel/', views.cancelSubscription, name='cancel-sub'),
]