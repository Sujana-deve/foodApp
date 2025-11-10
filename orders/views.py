from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, authenticate, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.views.decorators.csrf import csrf_exempt
from django.http import HttpResponse, JsonResponse, HttpResponseRedirect
from .models import FoodItem, Order, OrderItem, Payment, Profile
from .forms import RegisterForm, CheckoutForm
import uuid, hmac, hashlib, base64, json
from django.views.decorators.http import require_POST

# ============================================
# LANDING PAGE & AUTHENTICATION
# ============================================

def landing_page(request):
    """Display homepage with featured food items"""
    if request.user.is_authenticated and (request.user.is_staff or request.user.is_superuser):
        messages.info(request, 'Admin users should use the admin panel.')
        return redirect('/admin/')

    featured_items = FoodItem.objects.filter(is_active=True)[:6]
    return render(request, 'landing.html', {'featured_items': featured_items})


def login_view(request):
    """Handle user login - CUSTOMERS ONLY"""
    if request.user.is_authenticated:
        if request.user.is_staff or request.user.is_superuser:
            messages.warning(request, 'Admin users cannot access customer site. Use /admin/ instead.')
            return redirect('/admin/')
        return redirect('menu')

    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)

        if user is not None:
            if user.is_staff or user.is_superuser:
                messages.error(request, 'Admin accounts cannot login here. Please use the admin panel at /admin/')
                return render(request, 'login.html')

            login(request, user)
            messages.success(request, f'Welcome back, {user.username}!')
            return redirect('menu')
        else:
            messages.error(request, 'Invalid username or password')

    return render(request, 'login.html')


def register_view(request):
    """Handle user registration - CUSTOMERS ONLY"""
    if request.user.is_authenticated:
        if request.user.is_staff or request.user.is_superuser:
            messages.info(request, 'Admin users should use the admin panel.')
            return redirect('/admin/')
        return redirect('menu')

    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.first_name = form.cleaned_data.get('first_name')
            user.last_name = form.cleaned_data.get('last_name')
            user.is_staff = False
            user.is_superuser = False
            user.save()
            
            # Save phone to profile if provided during registration
            phone = form.cleaned_data.get('phone')
            if phone and hasattr(user, 'profile'):
                user.profile.phone = phone
                user.profile.save()
            
            login(request, user)
            messages.success(request, f'Registration successful! Welcome, {user.first_name}!')
            return redirect('menu')
    else:
        form = RegisterForm()

    return render(request, 'register.html', {'form': form})


def logout_view(request):
    """Handle user logout"""
    was_admin = request.user.is_staff or request.user.is_superuser
    logout(request)

    if was_admin:
        messages.success(request, 'Admin logged out successfully')
        return redirect('/admin/')
    else:
        messages.success(request, 'Logged out successfully')
        return redirect('landing')


# ============================================
# MENU & CART MANAGEMENT
# ============================================

@login_required
def menu_view(request):
    """Display menu and handle add to cart - CUSTOMERS ONLY"""
    if request.user.is_staff or request.user.is_superuser:
        messages.warning(request, 'Admins cannot place orders on customer site. Use admin panel to manage orders.')
        return redirect('/admin/')

    query = request.GET.get('q', '').strip()
    food_items = FoodItem.objects.filter(is_active=True, name__icontains=query) if query else FoodItem.objects.filter(is_active=True)

    if request.method == 'POST':
        food_id = request.POST.get('food_id')
        try:
            quantity = int(request.POST.get('quantity', 1))
            if quantity < 1:
                quantity = 1
        except (ValueError, TypeError):
            quantity = 1

        cart = request.session.get('cart', {})
        if food_id in cart:
            cart[food_id]['quantity'] += quantity
        else:
            food_item = get_object_or_404(FoodItem, id=food_id)
            cart[food_id] = {
                'name': food_item.name,
                'price': str(food_item.price),
                'quantity': quantity
            }

        request.session['cart'] = cart
        messages.success(request, f"{cart[food_id]['name']} added to cart!")
        return redirect('menu')

    cart = request.session.get('cart', {})
    cart_count = sum(item['quantity'] for item in cart.values())

    return render(request, 'menu.html', {
        'food_items': food_items,
        'cart_count': cart_count,
        'query': query,
    })


@require_POST
def remove_from_cart(request):
    """
    Remove an item from the session-based cart.

    Expected form POST: { 'food_id': '<id>' }
    Supports common session cart shapes:
      - cart = {'12': 2, '15': 1}
      - cart = {'12': {'quantity': 2, 'name': 'Momo', ...}, ...}
    """
    food_id = request.POST.get('food_id')
    if not food_id:
        messages.error(request, "Invalid remove request.")
        referer = request.META.get('HTTP_REFERER', '/menu/')
        return redirect(referer)

    cart = request.session.get('cart', {})

    # Try string key removal (common)
    if str(food_id) in cart:
        try:
            del cart[str(food_id)]
            request.session['cart'] = cart
            messages.success(request, "Item removed from cart.")
        except Exception:
            messages.error(request, "Could not remove item from cart.")
        referer = request.META.get('HTTP_REFERER', '/checkout/')
        return redirect(referer)

    # If cart is a list of dicts (less common), remove matching entries
    if isinstance(cart, list):
        new_cart = [ci for ci in cart if str(ci.get('id') or ci.get('food_id') or ci.get('food')) != str(food_id)]
        if len(new_cart) != len(cart):
            request.session['cart'] = new_cart
            messages.success(request, "Item removed from cart.")
            referer = request.META.get('HTTP_REFERER', '/checkout/')
            return redirect(referer)

    messages.warning(request, "Item was not found in your cart.")
    referer = request.META.get('HTTP_REFERER', '/checkout/')
    return redirect(referer)


# ============================================
# CHECKOUT & ORDER PROCESSING
# ============================================

@login_required
def checkout_view(request):
    """Handle checkout process - CUSTOMERS ONLY"""
    if request.user.is_staff or request.user.is_superuser:
        messages.error(request, 'Admin users cannot place orders through customer site.')
        return redirect('/admin/')

    cart = request.session.get('cart', {})

    if not cart:
        messages.warning(request, 'Your cart is empty')
        return redirect('menu')

    cart_items = []
    total = 0
    for food_id, item in cart.items():
        subtotal = float(item['price']) * item['quantity']
        total += subtotal
        cart_items.append({
            'id': food_id,
            'name': item['name'],
            'price': item['price'],
            'quantity': item['quantity'],
            'subtotal': subtotal
        })

    if request.method == 'POST':
        form = CheckoutForm(request.POST, user=request.user)
        if form.is_valid():
            phone = form.cleaned_data.get('phone')
            address = form.cleaned_data.get('delivery_address')
            payment_method = form.cleaned_data.get('payment_method')
            landmark = form.cleaned_data.get('landmark', '')

            # --- SAVE PHONE AND ADDRESS TO USER PROFILE ---
            try:
                profile = request.user.profile
                if phone:
                    profile.phone = phone
                if address:
                    profile.address = address
                profile.save()
            except Profile.DoesNotExist:
                Profile.objects.create(
                    user=request.user,
                    phone=phone,
                    address=address
                )
            except Exception as e:
                print(f"Error saving profile: {e}")
            # -----------------------------------------------

            # --- SAFELY EXTRACT LATITUDE & LONGITUDE ---
            latitude = None
            longitude = None
            lat_value = form.cleaned_data.get('latitude') if 'latitude' in form.cleaned_data else request.POST.get('latitude')
            lon_value = form.cleaned_data.get('longitude') if 'longitude' in form.cleaned_data else request.POST.get('longitude')

            try:
                if lat_value not in (None, '', 'None'):
                    latitude = float(lat_value)
            except (ValueError, TypeError):
                latitude = None

            try:
                if lon_value not in (None, '', 'None'):
                    longitude = float(lon_value)
            except (ValueError, TypeError):
                longitude = None
            # --------------------------------------------

            address_type = 'gps' if latitude and longitude else 'manual'
            
            if not landmark and address_type == 'gps' and address:
                address_parts = address.replace('\n', ',').split(',')
                landmark_parts = [part.strip() for part in address_parts[:3] if part.strip()]
                landmark = ', '.join(landmark_parts) if landmark_parts else address[:100]

            order = Order.objects.create(
                user=request.user,
                phone=phone,
                delivery_address=address,
                latitude=latitude,
                longitude=longitude,
                address_type=address_type,
                landmark=landmark,
                total_amount=total,
                payment_method=payment_method
            )

            # Create order items
            for food_id, item in cart.items():
                food_item = FoodItem.objects.get(id=food_id)
                OrderItem.objects.create(
                    order=order,
                    food_item=food_item,
                    quantity=item['quantity'],
                    price=item['price']
                )

            # Create payment record
            payment = Payment.objects.create(
                order=order,
                payment_method=payment_method,
                amount=total
            )

            # Handle payment method
            if payment_method == 'esewa':
                return redirect('esewa_payment', order_id=order.order_id)
            else:
                payment.status = 'pending'
                payment.save()
                request.session['cart'] = {}
                messages.success(request, 'Order placed successfully!')
                return redirect('order_success', order_id=order.order_id)
    else:
        form = CheckoutForm(user=request.user)

    return render(request, 'checkout.html', {
        'form': form,
        'cart_items': cart_items,
        'total': total
    })


# ============================================
# ESEWA PAYMENT INTEGRATION (v2) - FIXED DUPLICATE UUID ERROR
# ============================================

@login_required
def esewa_payment(request, order_id):
    """Prepare and display eSewa payment form - CUSTOMERS ONLY"""
    if request.user.is_staff or request.user.is_superuser:
        messages.error(request, 'Admin users cannot process payments.')
        return redirect('/admin/')

    order = get_object_or_404(Order, order_id=order_id, user=request.user)
    
    # Get or create payment record
    try:
        payment = Payment.objects.get(order=order)
    except Payment.DoesNotExist:
        payment = Payment.objects.create(
            order=order,
            payment_method='esewa',
            amount=order.total_amount
        )
    
    import time
    unique_transaction_uuid = f"{order.order_id}-{int(time.time())}-{uuid.uuid4().hex[:6]}"
    
    payment.transaction_id = unique_transaction_uuid
    payment.save()
    
    MERCHANT_ID = "EPAYTEST"
    SECRET_KEY = "8gBm/:&EnhH.1/q"

    total_amount = str(order.total_amount)
    product_code = "EPAYTEST"
    signed_field_names = "total_amount,transaction_uuid,product_code"
    message = f"total_amount={total_amount},transaction_uuid={unique_transaction_uuid},product_code={product_code}"

    signature = base64.b64encode(
        hmac.new(
            SECRET_KEY.encode('utf-8'),
            message.encode('utf-8'),
            hashlib.sha256
        ).digest()
    ).decode('utf-8')

    esewa_config = {
        'amount': total_amount,
        'tax_amount': '0',
        'total_amount': total_amount,
        'transaction_uuid': unique_transaction_uuid,
        'product_code': product_code,
        'product_service_charge': '0',
        'product_delivery_charge': '0',
        'success_url': request.build_absolute_uri('/payment/esewa/success/'),
        'failure_url': request.build_absolute_uri('/payment/esewa/failure/'),
        'signed_field_names': signed_field_names,
        'signature': signature
    }

    return render(request, 'esewa_payment.html', {
        'order': order,
        'esewa_config': esewa_config
    })


@csrf_exempt
def esewa_success(request):
    """Handle successful eSewa payment callback"""
    data = request.GET.get('data', '')

    if data:
        try:
            decoded_data = base64.b64decode(data).decode('utf-8')
            payment_data = json.loads(decoded_data)
            transaction_uuid = payment_data.get('transaction_uuid', '')
            transaction_code = payment_data.get('transaction_code', '')

            # Extract order_id from transaction_uuid (format: ORDER_ID-TIMESTAMP-RANDOM)
            order_id = transaction_uuid.split('-')[0]
            
            order = Order.objects.get(order_id=order_id)

            if order.user.is_staff or order.user.is_superuser:
                messages.error(request, 'Invalid order - admin orders not allowed.')
                return redirect('/admin/')

            payment = Payment.objects.get(order=order)
            payment.status = 'completed'
            payment.transaction_id = transaction_code  # Store eSewa's transaction code
            payment.save()

            order.status = 'confirmed'
            order.save()

            if 'cart' in request.session:
                request.session['cart'] = {}

            messages.success(request, 'Payment completed successfully!')
            return redirect('order_success', order_id=order.order_id)

        except Order.DoesNotExist:
            messages.error(request, 'Order not found')
            return redirect('menu')
        except Exception as e:
            messages.error(request, f'Payment verification failed: {str(e)}')
            return redirect('menu')
    else:
        messages.error(request, 'Invalid payment response')
        return redirect('menu')


@csrf_exempt
def esewa_failure(request):
    """Handle failed eSewa payment callback"""
    messages.error(request, 'Payment failed or cancelled')
    return redirect('menu')


# ============================================
# ORDER SUCCESS
# ============================================

@login_required
def order_success(request, order_id):
    """Display order success page - CUSTOMERS ONLY"""
    order = get_object_or_404(Order, order_id=order_id, user=request.user)

    if request.user.is_staff or request.user.is_superuser:
        messages.error(request, 'Access denied - admin orders not allowed.')
        return redirect('/admin/')

    order_items = order.items.all()

    return render(request, 'success.html', {
        'order': order,
        'order_items': order_items
    })


# ============================================
# PROFILE & ORDER MANAGEMENT (new)
# ============================================

@login_required
def profile_view(request):
    """
    Show user profile with categorized order history:
      - placed_orders: newly placed (pending)
      - yet_to_be_delivered: confirmed/preparing
      - delivered_orders: delivered
      - cancelled_orders: cancelled
    """
    if request.user.is_staff or request.user.is_superuser:
        messages.error(request, 'Admin users cannot view customer profile here.')
        return redirect('/admin/')

    orders = Order.objects.filter(user=request.user).order_by('-created_at')

    placed_orders = orders.filter(status='pending')
    yet_to_be_delivered = orders.filter(status__in=['confirmed', 'preparing'])
    delivered_orders = orders.filter(status='delivered')
    cancelled_orders = orders.filter(status='cancelled')

    # Basic profile info
    profile = None
    try:
        profile = request.user.profile
    except Profile.DoesNotExist:
        profile = None

    return render(request, 'profile.html', {
        'profile': profile,
        'placed_orders': placed_orders,
        'yet_to_be_delivered': yet_to_be_delivered,
        'delivered_orders': delivered_orders,
        'cancelled_orders': cancelled_orders,
    })


@login_required
@require_POST
def cancel_order(request, order_id):
    """
    Cancel an order if it belongs to the user and is not already delivered/cancelled.
    Accepts POST (AJAX or form). Returns JSON on AJAX, otherwise redirects to profile.
    """
    if request.user.is_staff or request.user.is_superuser:
        return JsonResponse({'ok': False, 'error': 'Admin cannot cancel orders here.'}, status=403)

    try:
        order = Order.objects.get(order_id=order_id, user=request.user)
    except Order.DoesNotExist:
        return JsonResponse({'ok': False, 'error': 'Order not found'}, status=404)

    # If already delivered or cancelled, disallow cancellation
    if order.status in ('delivered', 'cancelled'):
        return JsonResponse({'ok': False, 'error': f'Cannot cancel an order with status "{order.status}".'}, status=400)

    # Update status
    order.status = 'cancelled'
    order.save()

    # Optionally you could update payment status or notify staff here.
    messages.success(request, f'Order {order.order_id} cancelled successfully.')

    # If request is AJAX, return JSON to allow UI update without reload
    if request.headers.get('x-requested-with') == 'XMLHttpRequest':
        return JsonResponse({'ok': True, 'order_id': order.order_id, 'new_status': order.status})

    # Non-AJAX fallback
    return redirect('profile')