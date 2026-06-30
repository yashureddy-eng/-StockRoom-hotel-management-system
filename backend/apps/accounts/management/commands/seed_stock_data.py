"""
Django management command to seed stock property, units, categories, ingredients, and ledger receive entries.
"""

from decimal import Decimal

from django.core.management.base import BaseCommand
from django.db import transaction

from accounts.models import User, UserProfile
from products.models import Ingredient, IngredientCategory, UnitOfMeasure
from stock.models import Property, StockLedger


class Command(BaseCommand):
    help = 'Seed stock data: property, units, ingredient categories, ingredients, and initial ledger receipts.'

    def handle(self, *args, **options):
        with transaction.atomic():
            self.stdout.write('\n' + '=' * 70)
            self.stdout.write(self.style.SUCCESS('📦 SEEDING STOCKROOM DATA'))
            self.stdout.write('=' * 70)

            property_obj, created = Property.objects.get_or_create(
                code='MUM01',
                defaults={'name': 'Grand Hotel Mumbai', 'address': 'Mumbai, India'},
            )
            if created:
                self.stdout.write(self.style.SUCCESS('✅ Created property Grand Hotel Mumbai (MUM01)'))
            else:
                self.stdout.write('ℹ️  Property Grand Hotel Mumbai already exists')

            base_units = {
                'kg': {'name': 'Kilogram', 'conversion_factor': Decimal('1')},
                'litre': {'name': 'Litre', 'conversion_factor': Decimal('1')},
                'pcs': {'name': 'Piece', 'conversion_factor': Decimal('1')},
            }
            derived_units = {
                'g': {'name': 'Gram', 'base_unit': 'kg', 'conversion_factor': Decimal('0.001')},
                'ml': {'name': 'Millilitre', 'base_unit': 'litre', 'conversion_factor': Decimal('0.001')},
                'dozen': {'name': 'Dozen', 'base_unit': 'pcs', 'conversion_factor': Decimal('12')},
                'case': {'name': 'Case', 'base_unit': 'pcs', 'conversion_factor': Decimal('24')},
            }

            units = {}
            for abbreviation, props in base_units.items():
                unit, _ = UnitOfMeasure.objects.get_or_create(
                    abbreviation=abbreviation,
                    defaults={'name': props['name'], 'conversion_factor': props['conversion_factor']},
                )
                units[abbreviation] = unit
                self.stdout.write(self.style.SUCCESS(f'✅ Unit: {unit.name} ({unit.abbreviation})'))

            for abbreviation, props in derived_units.items():
                base = units[props['base_unit']]
                unit, _ = UnitOfMeasure.objects.get_or_create(
                    abbreviation=abbreviation,
                    defaults={
                        'name': props['name'],
                        'base_unit': base,
                        'conversion_factor': props['conversion_factor'],
                    },
                )
                units[abbreviation] = unit
                self.stdout.write(self.style.SUCCESS(f'✅ Unit: {unit.name} ({unit.abbreviation})'))

            categories = {}
            category_names = [
                'Dairy',
                'Meat & Poultry',
                'Vegetables',
                'Grains & Rice',
                'Spices & Condiments',
            ]
            for name in category_names:
                category, _ = IngredientCategory.objects.get_or_create(name=name)
                categories[name] = category
                self.stdout.write(self.style.SUCCESS(f'✅ Ingredient category: {category.name}'))

            ingredients_data = [
                ('Chicken Breast', 'Meat & Poultry', 'kg', '200.00', '100'),
                ('Tomatoes', 'Vegetables', 'kg', '40.00', '200'),
                ('Onions', 'Vegetables', 'kg', '30.00', '180'),
                ('Butter', 'Dairy', 'kg', '450.00', '20'),
                ('Fresh Cream', 'Dairy', 'litre', '160.00', '40'),
                ('Basmati Rice', 'Grains & Rice', 'kg', '90.00', '120'),
                ('Paneer', 'Dairy', 'kg', '300.00', '25'),
                ('Cooking Oil', 'Spices & Condiments', 'litre', '150.00', '60'),
                ('Salt', 'Spices & Condiments', 'kg', '20.00', '80'),
                ('Black Pepper', 'Spices & Condiments', 'kg', '350.00', '15'),
            ]

            created_ingredients = 0
            for name, category_name, unit_abbr, cost, qty in ingredients_data:
                category = categories.get(category_name)
                ingredient, created = Ingredient.objects.get_or_create(
                    name=name,
                    defaults={
                        'category': category,
                        'base_unit': units[unit_abbr],
                        'supplier_name': 'Grand Hotel Suppliers',
                        'supplier_lead_time_days': 3,
                        'cost_per_base_unit': Decimal(cost),
                        'par_level': Decimal('50.00'),
                        'reorder_quantity': Decimal('20.00'),
                    },
                )
                if created:
                    created_ingredients += 1
                    self.stdout.write(self.style.SUCCESS(f'✅ Ingredient created: {ingredient.name}'))
                else:
                    self.stdout.write(f'ℹ️  Ingredient already exists: {ingredient.name}')

                unit = units[unit_abbr]
                quantity = Decimal(qty)
                ledger_exists = StockLedger.objects.filter(
                    property=property_obj,
                    ingredient=ingredient,
                    transaction_type=StockLedger.TRANSACTION_RECEIVE,
                ).exists()
                if not ledger_exists:
                    StockLedger.objects.create(
                        property=property_obj,
                        ingredient=ingredient,
                        transaction_type=StockLedger.TRANSACTION_RECEIVE,
                        quantity_entered=quantity,
                        unit_entered=unit,
                        unit_cost=Decimal(cost),
                        recorded_by=(User.objects.filter(role='admin').first() or User.objects.filter(role__in=['manager', 'chef', 'kitchen_staff', 'staff', 'waiter']).first()),
                    )
                    self.stdout.write(self.style.SUCCESS(f'✅ Ledger receive entry created for {ingredient.name}'))
                else:
                    self.stdout.write(f'ℹ️  Ledger entry already exists for {ingredient.name}')

            self.stdout.write(self.style.SUCCESS(f'✅ Ingredients seeded: {created_ingredients}'))

            staff_roles = ['staff', 'chef', 'kitchen_staff', 'manager', 'waiter']
            updated_profiles = 0
            for user in User.objects.filter(role__in=staff_roles):
                profile, _ = UserProfile.objects.get_or_create(user=user)
                if profile.property is None:
                    profile.property = property_obj
                    profile.save(update_fields=['property'])
                    updated_profiles += 1
                    self.stdout.write(self.style.SUCCESS(f'✅ Assigned property to {user.username}'))
                else:
                    self.stdout.write(f'ℹ️  User already assigned: {user.username}')

            self.stdout.write('=' * 70)
            self.stdout.write(self.style.SUCCESS(f'✅ Stock seeding complete. Property assigned to {updated_profiles} users.'))
            self.stdout.write('=' * 70 + '\n')
