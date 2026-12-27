from django.db import models
from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.contenttypes.models import ContentType
from django.conf import settings
from django.utils import timezone

class FinancialTransaction(models.Model):
    TRANSACTION_TYPES = [('INCOME', 'Income'), ('EXPENSE', 'Expense')]
    
    type = models.CharField(max_length=10, choices=TRANSACTION_TYPES)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    category = models.CharField(max_length=100)
    item_name = models.CharField(max_length=100)
    
    reference_type = models.ForeignKey(ContentType, on_delete=models.CASCADE)
    reference_id = models.PositiveIntegerField()
    reference_object = GenericForeignKey('reference_type', 'reference_id')
    
    payment_method = models.CharField(max_length=50, blank=True)
    notes = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.type}: {self.amount} ({self.category})"

class FinanceCategory(models.Model):
    """User-managed category for sales or expenses."""
    TYPES = [('SALE', 'Sale'), ('EXPENSE', 'Expense')]

    type = models.CharField(max_length=10, choices=TYPES)
    name = models.CharField(max_length=100)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ('type', 'name')
        ordering = ['name']

    def __str__(self):
        return f"{self.name} ({self.type})"

class Sale(models.Model):
    content_type = models.ForeignKey(ContentType, on_delete=models.CASCADE)
    object_id = models.PositiveIntegerField()
    item = GenericForeignKey('content_type', 'object_id')

    category_name = models.CharField(max_length=100)
    # Category picked by the user. category_name above is the stock key (used to
    # find the inventory row again on void/delete), so it is never overwritten.
    category = models.ForeignKey(
        FinanceCategory, on_delete=models.PROTECT, null=True, blank=True, related_name='sales'
    )
    is_paid = models.BooleanField(default=False)
    description = models.CharField(max_length=255, blank=True)
    quantity = models.DecimalField(max_digits=10, decimal_places=2)
    price_per_item = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    total_amount = models.DecimalField(max_digits=12, decimal_places=2)
    # Settable so sales can be entered for a previous day (defaults to now)
    sale_date = models.DateTimeField(default=timezone.now)
    notes = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def save(self, *args, **kwargs):
        self.total_amount = self.quantity * self.price_per_item
        super().save(*args, **kwargs)

class Expense(models.Model):
    content_type = models.ForeignKey(ContentType, on_delete=models.SET_NULL, null=True, blank=True)
    object_id = models.PositiveIntegerField(null=True, blank=True)
    item = GenericForeignKey('content_type', 'object_id')

    category_name = models.CharField(max_length=100)
    # Category picked by the user. category_name above is the stock key (used to
    # find the inventory row again on void/delete), so it is never overwritten.
    category = models.ForeignKey(
        FinanceCategory, on_delete=models.PROTECT, null=True, blank=True, related_name='expenses'
    )
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    is_paid = models.BooleanField(default=False)
    # Settable so expenses can be entered for a previous day (defaults to now)
    expense_date = models.DateTimeField(default=timezone.now)
    description = models.CharField(max_length=255)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

class RecurringExpenseType(models.Model):
    name = models.CharField(max_length=100)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

class RecurringExpense(models.Model):
    expense_type = models.ForeignKey(RecurringExpenseType, on_delete=models.CASCADE)
    name = models.CharField(max_length=255)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
