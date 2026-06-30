from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import CategoryViewSet, ProductViewSet
from .views import IngredientCategoryViewSet, UnitOfMeasureViewSet, IngredientViewSet, FoodCategoryViewSet

router = DefaultRouter()
router.register('categories', CategoryViewSet, basename='category')
router.register('products', ProductViewSet, basename='product')
router.register('ingredients', IngredientViewSet, basename='ingredient')
router.register('units', UnitOfMeasureViewSet, basename='unit')
router.register('ingredient-categories', IngredientCategoryViewSet, basename='ingredient-category')
router.register('food-categories', FoodCategoryViewSet, basename='food-category')

urlpatterns = [
    path('', include(router.urls)),
]
