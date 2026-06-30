from rest_framework import viewsets
from rest_framework.filters import OrderingFilter, SearchFilter
from rest_framework.permissions import SAFE_METHODS

from accounts.permissions import IsStaffOrAbove

from .models import Category, Product
from .serializers import CategorySerializer, ProductSerializer
from .models import IngredientCategory, UnitOfMeasure, Ingredient, FoodCategory, RecipeLine
from .serializers import (
    IngredientCategorySerializer, UnitOfMeasureSerializer, IngredientSerializer, FoodCategorySerializer, RecipeLineSerializer
)
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework import status

READ_ROLES = ('admin', 'manager', 'staff', 'chef', 'kitchen_staff')
WRITE_ROLES = ('admin', 'manager')


class ProductPermission(IsStaffOrAbove):
    def has_permission(self, request, view):
        if not request.user.is_authenticated:
            return False
        if request.method in SAFE_METHODS:
            return request.user.role in READ_ROLES
        return request.user.role in WRITE_ROLES


class CategoryViewSet(viewsets.ModelViewSet):
    queryset = Category.objects.all()
    serializer_class = CategorySerializer
    permission_classes = [ProductPermission]
    filter_backends = [SearchFilter, OrderingFilter]
    search_fields = ['name']
    ordering_fields = ['name', 'created_at']


class ProductViewSet(viewsets.ModelViewSet):
    queryset = Product.objects.select_related('category').all()
    serializer_class = ProductSerializer
    permission_classes = [ProductPermission]
    filter_backends = [SearchFilter, OrderingFilter]
    search_fields = ['name', 'sku', 'category__name']
    ordering_fields = ['name', 'sku', 'price', 'current_stock', 'created_at']

    @action(detail=True, methods=['get', 'post'], url_path='recipe')
    def recipe(self, request, pk=None):
        # GET returns recipe lines; POST replaces recipe lines (manager/chef)
        product = self.get_object()
        if request.method == 'GET':
            lines = product.product_recipe_lines.select_related('ingredient', 'unit').all()
            serializer = RecipeLineSerializer(lines, many=True)
            return Response(serializer.data)
        # POST: replace all recipe lines
        if request.method == 'POST':
            if request.user.role not in ('admin', 'manager', 'chef'):
                return Response({'detail': 'Permission denied.'}, status=status.HTTP_403_FORBIDDEN)
            data = request.data.get('lines', [])
            # delete existing
            product.product_recipe_lines.all().delete()
            created = []
            for line in data:
                line['product'] = product.id
                serializer = RecipeLineSerializer(data=line)
                serializer.is_valid(raise_exception=True)
                serializer.save()
                created.append(serializer.data)
            return Response(created, status=status.HTTP_201_CREATED)


class IngredientCategoryViewSet(viewsets.ModelViewSet):
    queryset = IngredientCategory.objects.all()
    serializer_class = IngredientCategorySerializer
    permission_classes = [ProductPermission]


class UnitOfMeasureViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = UnitOfMeasure.objects.all()
    serializer_class = UnitOfMeasureSerializer
    permission_classes = [ProductPermission]


class IngredientViewSet(viewsets.ModelViewSet):
    queryset = Ingredient.objects.select_related('category', 'base_unit').all()
    serializer_class = IngredientSerializer
    permission_classes = [ProductPermission]

    @action(detail=False, methods=['get'], url_path='low-stock')
    def low_stock(self, request):
        # Try to use StockBalance if available, fallback to Product.current_stock
        try:
            from stock.models import StockBalance
        except Exception:
            StockBalance = None

        results = []
        if StockBalance is not None:
            qs = StockBalance.objects.select_related('ingredient')
            property_id = request.query_params.get('property')
            if property_id:
                qs = qs.filter(property_id=property_id)
            for bal in qs:
                ing = bal.ingredient
                if ing.par_level and bal.balance_in_base_unit <= ing.par_level:
                    results.append({
                        'ingredient_id': ing.id,
                        'ingredient_name': ing.name,
                        'balance_in_base_unit': str(bal.balance_in_base_unit),
                        'par_level': str(ing.par_level),
                        'days_remaining': None,
                    })
        else:
            # fallback: check Ingredient model if it stores current stock via legacy Product
            for ing in Ingredient.objects.filter(par_level__gt=0):
                results.append({
                    'ingredient_id': ing.id,
                    'ingredient_name': ing.name,
                    'balance_in_base_unit': None,
                    'par_level': str(ing.par_level),
                    'days_remaining': None,
                })
        return Response(results)


class FoodCategoryViewSet(viewsets.ModelViewSet):
    queryset = FoodCategory.objects.all()
    serializer_class = FoodCategorySerializer
    permission_classes = [ProductPermission]
