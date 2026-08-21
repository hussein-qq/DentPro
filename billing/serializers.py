from rest_framework import serializers
from .models import Invoice, InvoiceItem, Payment


class InvoiceItemSerializer(serializers.ModelSerializer):
    """Serializes invoice line items"""
    
    class Meta:
        model = InvoiceItem
        fields = '__all__'
        read_only_fields = ('id', 'total_price')


class PaymentSerializer(serializers.ModelSerializer):
    """Serializes payment records"""
    
    class Meta:
        model = Payment
        fields = '__all__'
        read_only_fields = ('id', 'received_by', 'clinic')


class InvoiceSerializer(serializers.ModelSerializer):
    """Serializes invoices with nested items and payments"""
    
    items = InvoiceItemSerializer(many=True, read_only=True)
    payments = PaymentSerializer(many=True, read_only=True)
    patient_name = serializers.CharField(source='patient.full_name', read_only=True)

    class Meta:
        model = Invoice
        fields = '__all__'
        read_only_fields = (
            'id', 'invoice_number', 'total_amount', 'grand_total', 
            'paid_amount', 'balance_due', 'clinic', 'created_by'
        )
