from django.contrib import admin
from django.urls import include, path
from meal_delivery import views

urlpatterns = [
    path('', views.home, name='home'),
    path('open_signup', views.open_signup, name='open_signup'),
    path('open_signin', views.open_signin, name='open_signin'),
    path('signup', views.signup, name='signup'),
    path('signin', views.signin, name='signin'),
    path('admin_home', views.admin_home, name='admin_home'),
    path('open_add_new_restaurant', views.open_add_new_restaurant, name='open_add_new_restaurant'),
    path('add_new_restaurant', views.add_new_restaurant, name='add_new_restaurant'),
    path('open_show_restaurants', views.open_show_restaurants, name='open_show_restaurants'),
    path('show_restaurants', views.open_show_restaurants, name='show_restaurants'),
    path(
        'open_update_restaurant/<int:restaurant_id>/',
        views.open_update_restaurant,
        name='open_update_restaurant',
    ),
    path(
        'update_restaurant/<int:restaurant_id>/',
        views.update_restaurant,
        name='update_restaurant',
    ),
    path(
        'delete_restaurant/<int:restaurant_id>/',
        views.delete_restaurant,
        name='delete_restaurant',
    ),
    path(
        'open_update_menu/<int:restaurant_id>/',
        views.open_update_menu,
        name='open_update_menu',
    ),
    path(
        'update_menu/<int:restaurant_id>/',
        views.update_menu,
        name='update_menu',
    ),
    path('customer_home/', views.customer_home, name='customer_home'),
    path(
        'restaurant/<int:restaurant_id>/menu/',
        views.customer_menu,
        name='customer_menu',
    ),
    path('cart/', views.view_cart, name='view_cart'),
    path('cart/add/<int:item_id>/', views.add_to_cart, name='add_to_cart'),
    path('cart/remove/<int:item_id>/', views.remove_from_cart, name='remove_from_cart'),
    path('checkout/', views.checkout, name='checkout'),
    path('payment/success/', views.payment_success, name='payment_success'),
]