from rest_framework import serializers



from .models import Category, Product, IngredientCategory, UnitOfMeasure, Ingredient, FoodCategory, RecipeLine





class CategorySerializer(serializers.ModelSerializer):

    product_count = serializers.SerializerMethodField()



    class Meta:

        model = Category

        fields = ['id', 'name', 'description', 'product_count', 'created_at']

        read_only_fields = ['id', 'created_at']



    def get_product_count(self, obj):

        return obj.products.count()





class ProductSerializer(serializers.ModelSerializer):

    category_name = serializers.CharField(source='category.name', read_only=True)

    is_low_stock = serializers.BooleanField(read_only=True)
    is_below_par = serializers.BooleanField(read_only=True)
    stock_value = serializers.DecimalField(max_digits=14, decimal_places=2, read_only=True)

    class Meta:
        model = Product
        fields = [
            'id',
            'name',
            'sku',
            'category',
            'category_name',
            'unit',
            'min_stock_level',
            'par_level',
            'current_stock',
            'unit_cost',
            'price',
            'stock_value',
            'expiry_date',
            'storage_location',
            'reorder_quantity',
            'is_low_stock',
            'is_below_par',
            'created_at',
        ]
        read_only_fields = ['id', 'sku', 'current_stock', 'stock_value', 'created_at']

    def validate(self, attrs):
        unit_cost = attrs.get('unit_cost')
        price = attrs.get('price')
        if unit_cost is not None and price is None:
            attrs['price'] = unit_cost
        elif price is not None and unit_cost is None:
            attrs['unit_cost'] = price
        return attrs


class IngredientCategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = IngredientCategory
        fields = ['id', 'name', 'description', 'is_active', 'created_at']
        read_only_fields = ['id', 'created_at']


class UnitOfMeasureSerializer(serializers.ModelSerializer):
    class Meta:
        model = UnitOfMeasure
        fields = ['id', 'name', 'abbreviation', 'base_unit', 'conversion_factor']
        read_only_fields = ['id']


class IngredientSerializer(serializers.ModelSerializer):
    base_unit_name = serializers.CharField(source='base_unit.abbreviation', read_only=True)
    category_name = serializers.CharField(source='category.name', read_only=True)

    class Meta:
        model = Ingredient
        fields = ['id', 'name', 'category', 'category_name', 'base_unit', 'base_unit_name', 'supplier_name', 'supplier_lead_time_days', 'cost_per_base_unit', 'par_level', 'reorder_quantity', 'is_active', 'created_at', 'updated_at']
        read_only_fields = ['id', 'created_at', 'updated_at']


class FoodCategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = FoodCategory
        fields = ['id', 'name', 'description', 'is_active', 'created_at']
        read_only_fields = ['id', 'created_at']


class RecipeLineSerializer(serializers.ModelSerializer):
    ingredient_name = serializers.CharField(source='ingredient.name', read_only=True)

    class Meta:
        model = RecipeLine
        fields = ['id', 'product', 'ingredient', 'ingredient_name', 'quantity', 'unit', 'note']

