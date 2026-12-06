from decimal import Decimal

from django.core.management.base import BaseCommand

from meal_delivery.models import Item, Restaurants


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
            (
                'Paneer Tikka Bowl',
                'Grilled paneer with rice and mint chutney.',
                Decimal('249.00'),
                True,
            ),
            (
                'Chicken Biryani',
                'Slow-cooked basmati rice with aromatic spices.',
                Decimal('329.00'),
                False,
            ),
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
            (
                'Margherita Pizza',
                'Tomato, mozzarella and fresh basil.',
                Decimal('299.00'),
                True,
            ),
            (
                'Penne Arrabbiata',
                'Penne pasta in a spicy tomato sauce.',
                Decimal('279.00'),
                True,
            ),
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
            (
                'Veg Hakka Noodles',
                'Wok-tossed noodles with seasonal vegetables.',
                Decimal('219.00'),
                True,
            ),
            (
                'Chilli Chicken',
                'Crispy chicken tossed in a savoury chilli sauce.',
                Decimal('289.00'),
                False,
            ),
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
            (
                'Avocado Garden Salad',
                'Greens, avocado, seeds and citrus dressing.',
                Decimal('269.00'),
                True,
            ),
            (
                'Falafel Grain Bowl',
                'Herbed falafel, grains and tahini.',
                Decimal('259.00'),
                True,
            ),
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
            (
                'Masala Dosa',
                'Crisp dosa with spiced potato and coconut chutney.',
                Decimal('159.00'),
                True,
            ),
            (
                'Coastal Fish Curry',
                'Fish simmered in a coconut-based curry.',
                Decimal('349.00'),
                False,
            ),
        ],
    },
]


class Command(BaseCommand):
    help = 'Add sample restaurants and menu items for local development.'

    def handle(self, *args, **options):
        created_restaurants = 0
        created_items = 0

        for sample in SAMPLE_RESTAURANTS:
            data = sample.copy()
            menu = data.pop('menu')
            restaurant, created = Restaurants.objects.get_or_create(
                restaurent_name=data['restaurent_name'],
                defaults=data,
            )
            created_restaurants += int(created)

            for name, description, price, is_vegetarian in menu:
                _, created = Item.objects.get_or_create(
                    restaurant=restaurant,
                    name=name,
                    defaults={
                        'description': description,
                        'price': price,
                        'is_vegetarian': is_vegetarian,
                    },
                )
                created_items += int(created)

        self.stdout.write(self.style.SUCCESS(
            f'Sample data ready: {created_restaurants} restaurants and '
            f'{created_items} menu items added.'
        ))
