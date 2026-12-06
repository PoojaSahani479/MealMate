from decimal import Decimal

from django.db import migrations


SAMPLE_RESTAURANTS = [
    {
        'restaurent_name': 'Spice Route Kitchen',
        'address': '12 Market Street, Bengaluru',
        'contact_number': '0805550101',
        'cuisine_type': 'North Indian, Mughlai',
        'restaurant_picture': (
            'https://images.unsplash.com/photo-1546069901-ba9599a7e63c'
            '?auto=format&fit=crop&w=900&q=80'
        ),
        'rating': Decimal('4.6'),
        'menu': [
            ('Paneer Tikka Bowl', 'Grilled paneer with rice and mint chutney.', '249.00', True),
            ('Chicken Biryani', 'Slow-cooked basmati rice with aromatic spices.', '329.00', False),
        ],
    },
    {
        'restaurent_name': 'Little Italy Table',
        'address': '8 Lake View Road, Bengaluru',
        'contact_number': '0805550102',
        'cuisine_type': 'Italian, Pizza, Pasta',
        'restaurant_picture': (
            'https://images.unsplash.com/photo-1513104890138-7c749659a591'
            '?auto=format&fit=crop&w=900&q=80'
        ),
        'rating': Decimal('4.4'),
        'menu': [
            ('Margherita Pizza', 'Tomato, mozzarella and fresh basil.', '299.00', True),
            ('Penne Arrabbiata', 'Penne pasta in a spicy tomato sauce.', '279.00', True),
        ],
    },
    {
        'restaurent_name': 'Wok & Roll',
        'address': '31 Residency Road, Bengaluru',
        'contact_number': '0805550103',
        'cuisine_type': 'Chinese, Thai, Asian',
        'restaurant_picture': (
            'https://images.unsplash.com/photo-1569718212165-3a8278d5f624'
            '?auto=format&fit=crop&w=900&q=80'
        ),
        'rating': Decimal('4.3'),
        'menu': [
            ('Veg Hakka Noodles', 'Wok-tossed noodles with seasonal vegetables.', '219.00', True),
            ('Chilli Chicken', 'Crispy chicken tossed in a savoury chilli sauce.', '289.00', False),
        ],
    },
    {
        'restaurent_name': 'Green Leaf Cafe',
        'address': '5 Garden Lane, Bengaluru',
        'contact_number': '0805550104',
        'cuisine_type': 'Healthy, Salads, Vegetarian',
        'restaurant_picture': (
            'https://images.unsplash.com/photo-1512621776951-a57141f2eefd'
            '?auto=format&fit=crop&w=900&q=80'
        ),
        'rating': Decimal('4.7'),
        'menu': [
            ('Avocado Garden Salad', 'Greens, avocado, seeds and citrus dressing.', '269.00', True),
            ('Falafel Grain Bowl', 'Herbed falafel, grains and tahini.', '259.00', True),
        ],
    },
    {
        'restaurent_name': 'Coastal Curry House',
        'address': '19 Palm Avenue, Bengaluru',
        'contact_number': '0805550105',
        'cuisine_type': 'South Indian, Coastal',
        'restaurant_picture': (
            'https://images.unsplash.com/photo-1589302168068-964664d93dc0'
            '?auto=format&fit=crop&w=900&q=80'
        ),
        'rating': Decimal('4.5'),
        'menu': [
            ('Masala Dosa', 'Crisp dosa with spiced potato and coconut chutney.', '159.00', True),
            ('Coastal Fish Curry', 'Fish simmered in a coconut-based curry.', '349.00', False),
        ],
    },
]


def seed_sample_restaurants(apps, schema_editor):
    Restaurants = apps.get_model('meal_delivery', 'Restaurants')
    Item = apps.get_model('meal_delivery', 'Item')
    database = schema_editor.connection.alias

    for sample in SAMPLE_RESTAURANTS:
        restaurant_data = sample.copy()
        menu = restaurant_data.pop('menu')
        restaurant, _ = Restaurants.objects.using(database).get_or_create(
            restaurent_name=restaurant_data['restaurent_name'],
            defaults=restaurant_data,
        )
        for name, description, price, is_vegetarian in menu:
            Item.objects.using(database).get_or_create(
                restaurant=restaurant,
                name=name,
                defaults={
                    'description': description,
                    'price': Decimal(price),
                    'is_vegetarian': is_vegetarian,
                },
            )


class Migration(migrations.Migration):
    dependencies = [
        ('meal_delivery', '0003_item_restaurants_alter_customers_username_order_and_more'),
    ]

    operations = [
        migrations.RunPython(seed_sample_restaurants, migrations.RunPython.noop),
    ]
