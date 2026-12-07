import hashlib
import hmac

from django.contrib.auth.hashers import check_password
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.urls import reverse

from .models import CartEntry, Customers, Item, Order, Restaurants


class CustomerSignupSigninTests(TestCase):
    def test_signup_creates_hashed_password_and_redirects_to_signin(self):
        response = self.client.post(reverse('signup'), {
            'username': 'sam',
            'email': 'sam@example.com',
            'password': 'safe-password',
            'mobile': '1234567890',
            'address': 'Example street',
        })

        self.assertRedirects(response, reverse('open_signin'))
        customer = Customers.objects.get(username='sam')
        self.assertTrue(check_password('safe-password', customer.password))

    def test_duplicate_signup_username_keeps_non_sensitive_fields(self):
        Customers.objects.create(
            username='sam',
            email='sam@example.com',
            password='unused-password',
            mobile='1234567890',
            address='Existing address',
        )

        response = self.client.post(reverse('signup'), {
            'username': 'sam',
            'email': 'new@example.com',
            'password': 'new-password',
            'mobile': '0987654321',
            'address': 'New address',
        })

        self.assertContains(response, 'Username already exists.')
        self.assertContains(response, 'value="sam"')
        self.assertContains(response, 'value="new@example.com"')
        self.assertContains(response, 'value="0987654321"')
        self.assertContains(response, 'New address</textarea>')
        self.assertNotContains(response, 'new-password')

    def test_signin_accepts_registered_credentials(self):
        Customers.objects.create(
            username='sam',
            email='sam@example.com',
            password='safe-password',
            mobile='1234567890',
            address='Example street',
        )

        response = self.client.post(reverse('signin'), {
            'username': 'sam',
            'password': 'safe-password',
        })

        self.assertRedirects(response, reverse('customer_home'))
        customer = Customers.objects.get(username='sam')
        self.assertEqual(self.client.session['customer_id'], customer.pk)
        self.assertTrue(check_password('safe-password', customer.password))

    def test_staff_signin_redirects_to_admin_home(self):
        admin = get_user_model().objects.create_user(
            username='admin',
            password='admin-password',
            is_staff=True,
        )

        response = self.client.post(reverse('signin'), {
            'username': 'admin',
            'password': 'admin-password',
        })

        self.assertRedirects(response, reverse('admin_home'))
        self.assertEqual(int(self.client.session['_auth_user_id']), admin.pk)

    def test_customer_cannot_open_admin_home(self):
        Customers.objects.create(
            username='sam',
            email='sam@example.com',
            password='safe-password',
            mobile='1234567890',
            address='Example street',
        )

        response = self.client.get(reverse('admin_home'))

        self.assertEqual(response.status_code, 302)
        self.assertIn('/admin/login/', response.url)

    def test_signin_rejects_invalid_credentials(self):
        response = self.client.post(reverse('signin'), {
            'username': 'missing',
            'password': 'wrong-password',
        })

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Invalid username or password.')
        self.assertContains(response, 'value="missing"')
        self.assertNotContains(response, 'wrong-password')


class RestaurantManagementTests(TestCase):
    def setUp(self):
        admin = get_user_model().objects.create_user(
            username='restaurant-admin',
            password='admin-password',
            is_staff=True,
        )
        self.client.force_login(admin)

    def test_staff_can_add_update_and_delete_restaurants(self):
        response = self.client.post(reverse('add_new_restaurant'), {
            'restaurant_name': 'Spice House',
            'address': 'Main Street',
            'contact_number': '1234567890',
            'cuisine_type': 'Indian',
            'restaurant_picture': 'https://example.com/restaurant.jpg',
            'rating': '4.5',
        })
        self.assertRedirects(response, reverse('show_restaurants'))
        restaurant = Restaurants.objects.get(restaurent_name='Spice House')

        response = self.client.post(
            reverse('update_restaurant', args=[restaurant.pk]),
            {
                'restaurent_name': 'Spice House Downtown',
                'address': 'Downtown',
                'contact_number': '1234567890',
                'cuisine_type': 'Indian, Chinese',
                'restaurant_picture': 'https://example.com/new.jpg',
                'rating': '4.8',
            },
        )
        self.assertRedirects(response, reverse('show_restaurants'))
        restaurant.refresh_from_db()
        self.assertEqual(restaurant.restaurent_name, 'Spice House Downtown')
        self.assertEqual(str(restaurant.rating), '4.8')

        response = self.client.post(
            reverse('delete_restaurant', args=[restaurant.pk])
        )
        self.assertRedirects(response, reverse('show_restaurants'))
        self.assertFalse(Restaurants.objects.filter(pk=restaurant.pk).exists())

    def test_menu_rejects_duplicate_item_names(self):
        restaurant = Restaurants.objects.create(
            restaurent_name='Noodle Place',
            address='Main Street',
            cuisine_type='Asian',
        )
        data = {
            'name': 'Veg Noodles',
            'description': 'Stir fried noodles',
            'price': '12.50',
            'is_vegetarian': 'on',
        }
        response = self.client.post(
            reverse('update_menu', args=[restaurant.pk]), data
        )
        self.assertRedirects(
            response, reverse('open_update_menu', args=[restaurant.pk])
        )
        response = self.client.post(
            reverse('update_menu', args=[restaurant.pk]),
            {**data, 'name': 'veg noodles'},
        )
        self.assertContains(response, 'already on the menu.')
        self.assertEqual(Item.objects.filter(restaurant=restaurant).count(), 1)

    def test_non_finite_rating_is_rejected(self):
        response = self.client.post(reverse('add_new_restaurant'), {
            'restaurant_name': 'Broken Rating',
            'address': 'Main Street',
            'cuisine_type': 'Indian',
            'rating': 'NaN',
        })

        self.assertContains(response, 'valid rating between 0 and 5.')
        self.assertFalse(
            Restaurants.objects.filter(restaurent_name='Broken Rating').exists()
        )


class CustomerOrderingTests(TestCase):
    def setUp(self):
        self.customer = Customers.objects.create(
            username='sam',
            email='sam@example.com',
            password='unused-password',
            mobile='1234567890',
            address='Example street',
        )
        self.restaurant = Restaurants.objects.create(
            restaurent_name='Noodle Place',
            address='Main Street',
            cuisine_type='Asian',
        )
        self.item = Item.objects.create(
            restaurant=self.restaurant,
            name='Veg Noodles',
            description='Stir fried noodles',
            price='12.50',
            is_vegetarian=True,
        )
        session = self.client.session
        session['customer_id'] = self.customer.pk
        session.save()

    def test_customer_can_add_item_to_cart_and_view_cart(self):
        response = self.client.post(reverse('add_to_cart', args=[self.item.pk]))
        self.assertRedirects(
            response, reverse('customer_menu', args=[self.restaurant.pk])
        )
        self.client.post(reverse('add_to_cart', args=[self.item.pk]))
        entry = CartEntry.objects.get(customer=self.customer, item=self.item)
        self.assertEqual(entry.quantity, 2)

        response = self.client.get(reverse('view_cart'))
        self.assertContains(response, 'Veg Noodles')
        self.assertContains(response, '25.00')

    @override_settings(RAZORPAY_KEY_ID='', RAZORPAY_KEY_SECRET='')
    def test_checkout_explains_when_test_keys_are_not_configured(self):
        CartEntry.objects.create(customer=self.customer, item=self.item)

        response = self.client.post(reverse('checkout'))

        self.assertContains(response, 'Razorpay test keys are not configured.')
        self.assertEqual(Order.objects.count(), 0)

    @override_settings(RAZORPAY_KEY_SECRET='test-secret')
    def test_payment_callback_requires_a_valid_signature_and_clears_cart(self):
        order = Order.objects.create(
            customer=self.customer,
            razorpay_order_id='order_test_123',
            amount='12.50',
        )
        CartEntry.objects.create(customer=self.customer, item=self.item)
        payment_id = 'pay_test_456'
        signature = hmac.new(
            b'test-secret',
            b'order_test_123|pay_test_456',
            hashlib.sha256,
        ).hexdigest()

        response = self.client.post(reverse('payment_success'), {
            'razorpay_order_id': order.razorpay_order_id,
            'razorpay_payment_id': payment_id,
            'razorpay_signature': 'invalid',
        })
        self.assertEqual(response.status_code, 400)
        self.assertTrue(CartEntry.objects.filter(customer=self.customer).exists())

        response = self.client.post(reverse('payment_success'), {
            'razorpay_order_id': order.razorpay_order_id,
            'razorpay_payment_id': payment_id,
            'razorpay_signature': signature,
        })
        self.assertEqual(response.status_code, 200)
        order.refresh_from_db()
        self.assertEqual(order.status, Order.STATUS_PAID)
        self.assertFalse(CartEntry.objects.filter(customer=self.customer).exists())


class SampleRestaurantCommandTests(TestCase):
    def test_sample_restaurants_are_created_by_migration(self):
        self.assertEqual(Restaurants.objects.count(), 5)
        self.assertEqual(Item.objects.count(), 10)

    def test_seed_command_is_repeatable(self):
        call_command('seed_sample_restaurants', verbosity=0)
        call_command('seed_sample_restaurants', verbosity=0)

        self.assertEqual(Restaurants.objects.count(), 5)
        self.assertEqual(Item.objects.count(), 10)
