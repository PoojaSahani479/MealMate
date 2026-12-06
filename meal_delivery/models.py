from django.db import models


class Customers(models.Model):
    username = models.CharField(max_length=20, unique=True)
    email = models.EmailField(unique=True)
    password = models.CharField(max_length=128)
    mobile = models.CharField(max_length=10)
    address = models.TextField(max_length=100)

    def __str__(self):
        return self.username

class Restaurants(models.Model):
    restaurent_name = models.CharField(max_length=100)
    address = models.TextField(max_length=200)
    contact_number = models.CharField(max_length=15)
    cuisine_type = models.CharField(max_length=50)
    restaurant_picture = models.URLField(blank=True)
    rating = models.DecimalField(max_digits=2, decimal_places=1, default=0)

    def __str__(self):
        return self.restaurent_name


class Item(models.Model):
    restaurant = models.ForeignKey(
        Restaurants, on_delete=models.CASCADE, related_name='menu_items'
    )
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    price = models.DecimalField(max_digits=8, decimal_places=2)
    is_vegetarian = models.BooleanField(default=True)
    image_url = models.URLField(blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['restaurant', 'name'], name='unique_menu_item_per_restaurant'
            )
        ]
        ordering = ['name']

    def __str__(self):
        return f'{self.name} ({self.restaurant})'


class CartEntry(models.Model):
    customer = models.ForeignKey(
        Customers, on_delete=models.CASCADE, related_name='cart_entries'
    )
    item = models.ForeignKey(Item, on_delete=models.CASCADE, related_name='cart_entries')
    quantity = models.PositiveIntegerField(default=1)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['customer', 'item'], name='unique_cart_item_per_customer'
            )
        ]


class Order(models.Model):
    STATUS_PENDING = 'pending'
    STATUS_PAID = 'paid'
    STATUS_FAILED = 'failed'
    STATUS_CHOICES = [
        (STATUS_PENDING, 'Pending'),
        (STATUS_PAID, 'Paid'),
        (STATUS_FAILED, 'Failed'),
    ]

    customer = models.ForeignKey(
        Customers, on_delete=models.PROTECT, related_name='orders'
    )
    razorpay_order_id = models.CharField(max_length=100, blank=True, unique=True, null=True)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(
        max_length=10, choices=STATUS_CHOICES, default=STATUS_PENDING
    )
    created_at = models.DateTimeField(auto_now_add=True)


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='items')
    item = models.ForeignKey(Item, on_delete=models.SET_NULL, null=True, blank=True)
    name = models.CharField(max_length=100)
    unit_price = models.DecimalField(max_digits=8, decimal_places=2)
    quantity = models.PositiveIntegerField()