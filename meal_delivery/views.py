import base64
import hashlib
import hmac
import json
import logging
from decimal import Decimal, InvalidOperation
from functools import wraps
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from uuid import uuid4

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import authenticate, login as auth_login
from django.contrib.auth.hashers import check_password, make_password
from django.contrib.admin.views.decorators import staff_member_required
from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .models import CartEntry, Customers, Item, Order, OrderItem, Restaurants

logger = logging.getLogger(__name__)


def customer_required(view_func):
    @wraps(view_func)
    def wrapped(request, *args, **kwargs):
        customer_id = request.session.get('customer_id')
        customer = Customers.objects.filter(pk=customer_id).first()
        if customer is None:
            request.session.pop('customer_id', None)
            return redirect('open_signin')
        request.customer = customer
        return view_func(request, *args, **kwargs)

    return wrapped


def home(request):
    return render(request, 'index.html')


def open_signup(request):
    return render(request, 'signup.html')


def open_signin(request):
    return render(request, 'signin.html')


@staff_member_required
def admin_home(request):
    return render(request, 'admin_home.html')


def signup(request):
    if request.method != 'POST':
        return render(request, 'signup.html')

    username = request.POST.get('username', '').strip()
    email = request.POST.get('email', '').strip()
    password = request.POST.get('password', '')
    mobile = request.POST.get('mobile', '').strip()
    address = request.POST.get('address', '').strip()
    form_data = {
        'username': username,
        'email': email,
        'mobile': mobile,
        'address': address,
    }

    def render_signup_error(error):
        return render(request, 'signup.html', {
            **form_data,
            'error': error,
        })

    if not all((username, email, password, mobile, address)):
        return render_signup_error('Please complete every field.')
    if username.lower() == 'admin':
        return render_signup_error(
            'That username is reserved. Please choose another username.'
        )
    if Customers.objects.filter(username__iexact=username).exists():
        return render_signup_error(
            'Username already exists. Please choose a different username.'
        )

    try:
        Customers.objects.create(
            username=username,
            email=email,
            password=make_password(password),
            mobile=mobile,
            address=address,
        )
    except IntegrityError:
        return render_signup_error(
            'An account with this email or username already exists.'
        )

    messages.success(request, 'Your account is ready. Please sign in.')
    return redirect('open_signin')


def signin(request):
    if request.method != 'POST':
        return render(request, 'signin.html')

    username = request.POST.get('username', '').strip()
    password = request.POST.get('password', '')

    user = authenticate(request, username=username, password=password)
    if user is not None and user.is_staff:
        auth_login(request, user)
        return redirect('admin_home')

    customer = Customers.objects.filter(username__iexact=username).first()
    if customer is None or not (
        check_password(password, customer.password) or customer.password == password
    ):
        return render(request, 'signin.html', {
            'error': 'Invalid username or password.',
            'username': username,
        })

    if customer.password == password:
        customer.password = make_password(password)
        customer.save(update_fields=['password'])

    request.session['customer_id'] = customer.pk
    return redirect('customer_home')


@staff_member_required
def open_add_new_restaurant(request):
    return render(request, 'add_new_restaurant.html')


@staff_member_required
def add_new_restaurant(request):
    if request.method != 'POST':
        return redirect('open_add_new_restaurant')

    restaurant_name = request.POST.get('restaurant_name', '').strip()
    if not restaurant_name:
        return render(request, 'add_new_restaurant.html', {
            'error': 'Restaurant name is required.'
        })
    if Restaurants.objects.filter(restaurent_name__iexact=restaurant_name).exists():
        return render(request, 'add_new_restaurant.html', {
            'error': 'A restaurant with this name already exists.'
        })

    try:
        rating = Decimal(request.POST.get('rating', '0') or '0')
    except InvalidOperation:
        return render(request, 'add_new_restaurant.html', {
            'error': 'Enter a valid rating between 0 and 5.'
        })
    if not rating.is_finite() or not Decimal('0') <= rating <= Decimal('5'):
        return render(request, 'add_new_restaurant.html', {
            'error': 'Enter a valid rating between 0 and 5.'
        })

    Restaurants.objects.create(
        restaurent_name=restaurant_name,
        address=request.POST.get('address', '').strip(),
        contact_number=request.POST.get('contact_number', '').strip(),
        cuisine_type=request.POST.get('cuisine_type', '').strip(),
        restaurant_picture=request.POST.get('restaurant_picture', '').strip(),
        rating=rating,
    )
    messages.success(request, 'Restaurant added.')
    return redirect('show_restaurants')


@staff_member_required
def open_show_restaurants(request):
    restaurants = Restaurants.objects.all().order_by('restaurent_name')
    return render(request, 'show_restaurants.html', {'restaurants': restaurants})


@staff_member_required
def open_update_restaurant(request, restaurant_id):
    restaurant = get_object_or_404(Restaurants, pk=restaurant_id)
    return render(request, 'update_restaurant.html', {'restaurant': restaurant})


@staff_member_required
@require_POST
def update_restaurant(request, restaurant_id):
    restaurant = get_object_or_404(Restaurants, pk=restaurant_id)
    name = request.POST.get('restaurent_name', '').strip()
    if not name:
        return render(request, 'update_restaurant.html', {
            'restaurant': restaurant,
            'error': 'Restaurant name is required.',
        })
    if Restaurants.objects.filter(
        restaurent_name__iexact=name
    ).exclude(pk=restaurant.pk).exists():
        return render(request, 'update_restaurant.html', {
            'restaurant': restaurant,
            'error': 'A restaurant with this name already exists.',
        })

    try:
        rating = Decimal(request.POST.get('rating', '0') or '0')
    except InvalidOperation:
        return render(request, 'update_restaurant.html', {
            'restaurant': restaurant,
            'error': 'Enter a valid rating between 0 and 5.',
        })
    if not rating.is_finite() or not Decimal('0') <= rating <= Decimal('5'):
        return render(request, 'update_restaurant.html', {
            'restaurant': restaurant,
            'error': 'Enter a valid rating between 0 and 5.',
        })

    restaurant.restaurent_name = name
    restaurant.address = request.POST.get('address', '').strip()
    restaurant.contact_number = request.POST.get('contact_number', '').strip()
    restaurant.restaurant_picture = request.POST.get('restaurant_picture', '').strip()
    restaurant.cuisine_type = request.POST.get('cuisine_type', '').strip()
    restaurant.rating = rating
    restaurant.save()
    messages.success(request, 'Restaurant details updated.')
    return redirect('show_restaurants')


@staff_member_required
@require_POST
def delete_restaurant(request, restaurant_id):
    restaurant = get_object_or_404(Restaurants, pk=restaurant_id)
    restaurant.delete()
    messages.success(request, 'Restaurant deleted.')
    return redirect('show_restaurants')


@staff_member_required
def open_update_menu(request, restaurant_id):
    restaurant = get_object_or_404(Restaurants, pk=restaurant_id)
    menu_items = restaurant.menu_items.all()
    return render(request, 'update_menu.html', {
        'restaurant': restaurant,
        'menu_items': menu_items,
    })


@staff_member_required
@require_POST
def update_menu(request, restaurant_id):
    restaurant = get_object_or_404(Restaurants, pk=restaurant_id)
    delete_item_id = request.POST.get('delete_item_id')
    if delete_item_id:
        item = get_object_or_404(Item, pk=delete_item_id, restaurant=restaurant)
        item.delete()
        messages.success(request, 'Menu item deleted.')
        return redirect('open_update_menu', restaurant_id=restaurant.pk)

    name = request.POST.get('name', '').strip()
    description = request.POST.get('description', '').strip()
    image_url = request.POST.get('image_url', '').strip()
    vegetarian = request.POST.get('is_vegetarian') == 'on'
    try:
        price = Decimal(request.POST.get('price', ''))
    except InvalidOperation:
        price = Decimal('-1')

    if not name or not price.is_finite() or not Decimal('0') < price <= Decimal('999999.99'):
        return render(request, 'update_menu.html', {
            'restaurant': restaurant,
            'menu_items': restaurant.menu_items.all(),
            'error': 'Enter an item name and a price greater than zero.',
        })
    if Item.objects.filter(restaurant=restaurant, name__iexact=name).exists():
        return render(request, 'update_menu.html', {
            'restaurant': restaurant,
            'menu_items': restaurant.menu_items.all(),
            'error': 'An item with this name is already on the menu.',
        })

    Item.objects.create(
        restaurant=restaurant,
        name=name,
        description=description,
        price=price,
        is_vegetarian=vegetarian,
        image_url=image_url,
    )
    messages.success(request, 'Menu item added.')
    return redirect('open_update_menu', restaurant_id=restaurant.pk)


@customer_required
def customer_home(request):
    restaurants = Restaurants.objects.all().order_by('restaurent_name')
    return render(request, 'customer_home.html', {
        'customer': request.customer,
        'restaurants': restaurants,
    })


@customer_required
def customer_menu(request, restaurant_id):
    restaurant = get_object_or_404(Restaurants, pk=restaurant_id)
    return render(request, 'customer_menu.html', {
        'customer': request.customer,
        'restaurant': restaurant,
        'menu_items': restaurant.menu_items.all(),
    })


@customer_required
def view_cart(request):
    cart_entries = list(
        CartEntry.objects.filter(customer=request.customer)
        .select_related('item', 'item__restaurant')
    )
    total = sum(
        (entry.item.price * entry.quantity for entry in cart_entries),
        Decimal('0.00'),
    )
    return render(request, 'cart.html', {
        'cart_entries': cart_entries,
        'total': total,
    })


@customer_required
@require_POST
def add_to_cart(request, item_id):
    item = get_object_or_404(Item, pk=item_id)
    entry, created = CartEntry.objects.get_or_create(
        customer=request.customer, item=item
    )
    if not created:
        entry.quantity += 1
        entry.save(update_fields=['quantity'])
    messages.success(request, f'{item.name} added to your cart.')
    return redirect('customer_menu', restaurant_id=item.restaurant_id)


@customer_required
@require_POST
def remove_from_cart(request, item_id):
    CartEntry.objects.filter(customer=request.customer, item_id=item_id).delete()
    return redirect('view_cart')


def _checkout_context(customer):
    cart_entries = list(
        CartEntry.objects.filter(customer=customer)
        .select_related('item', 'item__restaurant')
    )
    total = sum(
        (entry.item.price * entry.quantity for entry in cart_entries),
        Decimal('0.00'),
    )
    return {
        'cart_entries': cart_entries,
        'total': total,
        'razorpay_key_id': settings.RAZORPAY_KEY_ID,
        'payment_started': False,
    }


def _create_razorpay_order(order):
    credentials = f'{settings.RAZORPAY_KEY_ID}:{settings.RAZORPAY_KEY_SECRET}'
    authorization = base64.b64encode(credentials.encode('utf-8')).decode('ascii')
    payload = json.dumps({
        'amount': int(order.amount * 100),
        'currency': 'INR',
        'receipt': f'mealmate-{order.pk}-{uuid4().hex[:12]}',
    }).encode('utf-8')
    request = Request(
        'https://api.razorpay.com/v1/orders',
        data=payload,
        headers={
            'Authorization': f'Basic {authorization}',
            'Content-Type': 'application/json',
        },
        method='POST',
    )
    with urlopen(request, timeout=15) as response:
        return json.loads(response.read().decode('utf-8'))


@customer_required
def checkout(request):
    context = _checkout_context(request.customer)
    if not context['cart_entries']:
        messages.info(request, 'Your cart is empty.')
        return redirect('view_cart')

    if request.method == 'POST':
        if not settings.RAZORPAY_KEY_ID or not settings.RAZORPAY_KEY_SECRET:
            context['error'] = (
                'Razorpay test keys are not configured. Set RAZORPAY_KEY_ID and '
                'RAZORPAY_KEY_SECRET in your environment to enable checkout.'
            )
            return render(request, 'checkout.html', context)

        with transaction.atomic():
            order = Order.objects.create(
                customer=request.customer,
                amount=context['total'],
            )
            OrderItem.objects.bulk_create([
                OrderItem(
                    order=order,
                    item=entry.item,
                    name=entry.item.name,
                    unit_price=entry.item.price,
                    quantity=entry.quantity,
                )
                for entry in context['cart_entries']
            ])

        try:
            razorpay_order = _create_razorpay_order(order)
        except (
            HTTPError,
            URLError,
            TimeoutError,
            UnicodeDecodeError,
            json.JSONDecodeError,
        ):
            logger.exception(
                'Could not create Razorpay order for MealMate order %s', order.pk
            )
            order.status = Order.STATUS_FAILED
            order.save(update_fields=['status'])
            context['error'] = 'Payment could not be started. Please try again later.'
            return render(request, 'checkout.html', context)

        razorpay_order_id = (
            razorpay_order.get('id')
            if isinstance(razorpay_order, dict)
            else None
        )
        if not razorpay_order_id:
            logger.error('Razorpay returned no order ID for MealMate order %s', order.pk)
            order.status = Order.STATUS_FAILED
            order.save(update_fields=['status'])
            context['error'] = 'Payment could not be started. Please try again later.'
            return render(request, 'checkout.html', context)

        order.razorpay_order_id = razorpay_order_id
        order.save(update_fields=['razorpay_order_id'])
        context.update({
            'payment_started': True,
            'order': order,
            'amount_paise': int(order.amount * 100),
        })
    return render(request, 'checkout.html', context)


@customer_required
@require_POST
def payment_success(request):
    razorpay_order_id = request.POST.get('razorpay_order_id', '')
    payment_id = request.POST.get('razorpay_payment_id', '')
    signature = request.POST.get('razorpay_signature', '')
    order = get_object_or_404(
        Order,
        customer=request.customer,
        razorpay_order_id=razorpay_order_id,
    )
    if order.status == Order.STATUS_PAID:
        return render(request, 'payment_result.html', {'order': order})
    if not settings.RAZORPAY_KEY_SECRET or not payment_id or not signature:
        return render(request, 'payment_result.html', {
            'error': 'Payment verification failed. Please contact support if you were charged.',
        }, status=400)

    message = f'{razorpay_order_id}|{payment_id}'.encode('utf-8')
    expected_signature = hmac.new(
        settings.RAZORPAY_KEY_SECRET.encode('utf-8'),
        message,
        hashlib.sha256,
    ).hexdigest()
    if not hmac.compare_digest(expected_signature, signature):
        return render(request, 'payment_result.html', {
            'error': 'Payment verification failed. Please contact support if you were charged.',
        }, status=400)

    order.status = Order.STATUS_PAID
    order.save(update_fields=['status'])
    CartEntry.objects.filter(customer=request.customer).delete()
    return render(request, 'payment_result.html', {'order': order})

