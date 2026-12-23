from django.db import models
from django.utils import timezone
from django.contrib.auth.models import User


class Product(models.Model):
    CATEGORY_CHOICES = [
        ('staple_foods', 'Staple Foods'),
        ('snacks_chips', 'Snacks & Chips'),
        ('cold_drinks', 'Cold Drinks'),
        ('sweets_treats', 'Sweets & Treats'),
        ('basic_groceries', 'Basic Groceries'),
        ('dairy_eggs', 'Dairy & Eggs'),
        ('bread_baked', 'Bread & Baked Goods'),
        ('canned_goods', 'Canned Goods'),
        ('personal_care', 'Personal Care'),
        ('household_items', 'Household Items'),
        ('frozen_goods', 'Frozen Goods'),
        ('tuckshop_packs', 'Tuckshop Packs'),
        ('stationery', 'Stationery'),
        ('baby_products', 'Baby Products'),
        ('seasonal_items', 'Seasonal Items'),
    ]
    name = models.CharField(max_length=100)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES, default='basic_groceries')
    stock = models.IntegerField(default=0)
    low_stock_threshold = models.IntegerField(
        default=5, help_text="Warn the owner when stock drops to or below this number."
    )
    barcode = models.CharField(max_length=50, unique=True, null=True, blank=True)
    date_added = models.DateTimeField(default=timezone.now)

    def __str__(self):
        return self.name


class Sale(models.Model):
    PAYMENT_CHOICES = [
        ('cash', 'Cash'),
        ('card', 'Card'),
        ('mobile', 'Mobile Payment'),
    ]
    sale_date = models.DateTimeField(auto_now_add=True)
    total_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    payment_method = models.CharField(max_length=10, choices=PAYMENT_CHOICES, default='cash')
    processed_by = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True, related_name='sales'
    )
    note = models.CharField(max_length=200, blank=True)

    def __str__(self):
        return f"Sale #{self.id} - R{self.total_amount}"


class SaleItem(models.Model):
    sale = models.ForeignKey(Sale, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(Product, on_delete=models.PROTECT, related_name='sale_items')
    quantity = models.IntegerField()
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)
    line_total = models.DecimalField(max_digits=10, decimal_places=2)

    def __str__(self):
        return f"{self.product.name} x{self.quantity}"
