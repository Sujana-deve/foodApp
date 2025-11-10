from django.urls import path
from . import views

urlpatterns = [
    path('', views.landing_page, name='landing'),
    path('login/', views.login_view, name='login'),
    path('register/', views.register_view, name='register'),
    path('logout/', views.logout_view, name='logout'),
    path('menu/', views.menu_view, name='menu'),
    path('checkout/', views.checkout_view, name='checkout'),

    # Profile & order actions
    path('profile/', views.profile_view, name='profile'),
    path('order/cancel/<str:order_id>/', views.cancel_order, name='cancel_order'),

    # ✅ Payment success/failure routes first
    path('payment/esewa/success/', views.esewa_success, name='esewa_success'),
    path('payment/esewa/failure/', views.esewa_failure, name='esewa_failure'),

    # ✅ Payment initiation route (kept last)
    path('payment/esewa/<str:order_id>/', views.esewa_payment, name='esewa_payment'),

    path('order/success/<str:order_id>/', views.order_success, name='order_success'),

    # Remove-from-cart endpoint: POST form targets this URL
    path('cart/remove/', views.remove_from_cart, name='remove_from_cart'),
]