from django.contrib import admin

from .models import CartEntry, Customers, Item, Order, OrderItem, Restaurants

admin.site.register(Customers)
admin.site.register(Restaurants)
admin.site.register(Item)
admin.site.register(CartEntry)
admin.site.register(Order)
admin.site.register(OrderItem)
