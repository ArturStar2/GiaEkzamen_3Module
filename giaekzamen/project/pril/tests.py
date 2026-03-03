from django.test import TestCase, Client
from django.urls import reverse
from decimal import Decimal
from .models import Product, Category, Supplier, Manufacturer

class ProductModelTest(TestCase):
    """
    Модуль 1: Тестирование модели Product.
    """

    def test_product_str_returns_name(self):
        """
        Проверяет, что метод __str__ модели Product возвращает название товара.
        """
        category = Category.objects.create(name="Мужская обувь")
        supplier = Supplier.objects.create(name="Обувь для вас")
        manufacturer = Manufacturer.objects.create(name="CROSBY")
        product = Product.objects.create(
            article="ART001",
            name="Ботинки",
            unit="шт",
            price=5000,
            supplier=supplier,
            manufacturer=manufacturer,
            category=category,
            discount=5,
            stock=10,
            description="Ботинки мужские высокие",
            photo="31.jpg"
        )
        self.assertEqual(str(product), "Ботинки")


class CategoryModelTest(TestCase):
    """
    Модуль 2: Тестирование модели Category.
    """

    def test_category_str_returns_name(self):
        """
        Проверяет строковое представление категории.
        """
        category = Category.objects.create(name="Женская обувь")
        self.assertEqual(str(category), "Женская обувь")


class GuestProductsViewTest(TestCase):
    """
    Модуль 3: Тестирование представления guest_products (страница гостя).
    """

    def setUp(self):
        """Создание одного тестового товара (обувь)."""
        self.category = Category.objects.create(name="Детская обувь")
        self.supplier = Supplier.objects.create(name="Детский мир")
        self.manufacturer = Manufacturer.objects.create(name="Котофей")
        self.product = Product.objects.create(
            article="ART002",
            name="Сандалии",
            unit="шт",
            price=2500,
            supplier=self.supplier,
            manufacturer=self.manufacturer,
            category=self.category,
            discount=10,
            stock=15,
            description="Сандалии детские",
            photo="sandals.jpg"
        )
        self.client = Client()

    def test_guest_products_page_loads_and_contains_product(self):
        """
        Проверяет, что страница гостя загружается (статус 200)
        и содержит название созданного товара.
        """
        response = self.client.get(reverse('guest_products'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Сандалии")