from rest_framework import serializers
from django.contrib.contenttypes.models import ContentType
from .models import FinanceCategory, Sale, Expense, RecurringExpenseType, RecurringExpense, FinancialTransaction

class FinanceCategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = FinanceCategory
        fields = ['id', 'type', 'name', 'created_at', 'updated_at']
        validators = []  # replaced by validate() for a readable message

    def validate(self, attrs):
        if self.instance and attrs.get('type', self.instance.type) != self.instance.type:
            raise serializers.ValidationError({'type': ["A category's type can't be changed."]})
        cat_type = attrs.get('type') or self.instance.type
        name = attrs.get('name') or self.instance.name
        same = FinanceCategory.objects.filter(type=cat_type, name__iexact=name)
        if self.instance:
            same = same.exclude(pk=self.instance.pk)
        if same.exists():
            raise serializers.ValidationError({'name': [f'"{name}" already exists.']})
        return attrs

class FinancialTransactionSerializer(serializers.ModelSerializer):
    # Transient Fields
    ref_model = serializers.CharField(write_only=True)
    item_id = serializers.IntegerField(write_only=True, required=False, default=0)
    qty = serializers.DecimalField(max_digits=10, decimal_places=2, write_only=True, required=False, default=0)
    unit = serializers.CharField(write_only=True, required=False, default="Units")
    is_recurring = serializers.BooleanField(write_only=True, default=False)
    recurring_type = serializers.IntegerField(write_only=True, required=False, allow_null=True)
    is_standalone = serializers.BooleanField(write_only=True, default=False)
    is_paid = serializers.BooleanField(write_only=True, default=True)
    # Day the sale/expense happened, for entries made after the fact (default: now)
    date = serializers.DateField(write_only=True, required=False, allow_null=True)
    # Category picked by the user (`category` is the stock key)
    user_category = serializers.PrimaryKeyRelatedField(
        queryset=FinanceCategory.objects.all(), write_only=True, required=False, allow_null=True
    )

    class Meta:
        model = FinancialTransaction
        fields = [
            'id', 'type', 'amount', 'category', 'item_name', 'ref_model', 'item_id',
            'qty', 'unit', 'payment_method', 'notes', 'created_at', 'updated_at',
            'is_recurring', 'recurring_type', 'is_standalone', 'is_paid', 'date',
            'user_category'
        ]

    def validate(self, attrs):
        picked = attrs.get('user_category')
        wanted = 'SALE' if attrs.get('type') == 'INCOME' else 'EXPENSE'
        if picked and picked.type != wanted:
            raise serializers.ValidationError({'user_category': ["This category is for a different kind of entry."]})
        return attrs

class ExpenseSerializer(serializers.ModelSerializer):
    category = serializers.PrimaryKeyRelatedField(
        queryset=FinanceCategory.objects.filter(type='EXPENSE'), required=False, allow_null=True
    )
    user_category_name = serializers.CharField(source='category.name', read_only=True, default=None)

    class Meta:
        model = Expense
        fields = '__all__'

class SaleSerializer(serializers.ModelSerializer):
    category = serializers.PrimaryKeyRelatedField(
        queryset=FinanceCategory.objects.filter(type='SALE'), required=False, allow_null=True
    )
    user_category_name = serializers.CharField(source='category.name', read_only=True, default=None)

    class Meta:
        model = Sale
        fields = '__all__'
        read_only_fields = ['total_amount']

class RecurringExpenseTypeSerializer(serializers.ModelSerializer):
    class Meta:
        model = RecurringExpenseType
        fields = '__all__'

class RecurringExpenseSerializer(serializers.ModelSerializer):
    class Meta:
        model = RecurringExpense
        fields = '__all__'