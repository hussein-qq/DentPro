import uuid
import random
from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _


def generate_invoice_number():
    """توليد رقم فاتورة فريد تلقائياً"""
    date_str = timezone.now().strftime("%Y%m%d")
    random_str = "".join(random.choices("0123456789", k=4))
    return f"INV-{date_str}-{random_str}"


class Invoice(models.Model):
    """نموذج الفاتورة - يمثل فاتورة مولدة لمريض"""
    
    STATUS_CHOICES = [
        ('draft', _('Draft (مسودة)')),
        ('unpaid', _('Unpaid (غير مدفوعة)')),
        ('partially_paid', _('Partially Paid (مدفوعة جزئياً)')),
        ('paid', _('Paid (مدفوعة بالكامل)')),
        ('cancelled', _('Cancelled (ملغاة)')),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    invoice_number = models.CharField(
        max_length=50, 
        unique=True, 
        default=generate_invoice_number, 
        verbose_name=_("Invoice Number")
    )
    patient = models.ForeignKey(
        'patients.Patient', 
        on_delete=models.CASCADE, 
        related_name='invoices', 
        verbose_name=_("Patient")
    )
    clinic = models.ForeignKey(
        'accounts.Clinic', 
        on_delete=models.CASCADE, 
        related_name='invoices', 
        verbose_name=_("Clinic"), 
        null=True, 
        blank=True
    )
    appointment = models.ForeignKey(
        'appointment.Appointment', 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True, 
        related_name='invoices', 
        verbose_name=_("Appointment")
    )
    clinical_exam = models.ForeignKey(
        'procedures.ClinicalExam', 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True, 
        related_name='invoices', 
        verbose_name=_("Clinical Exam")
    )
    
    # الحقول المالية
    total_amount = models.DecimalField(
        max_digits=10, 
        decimal_places=2, 
        default=0.00, 
        verbose_name=_("Total Amount")
    )
    discount = models.DecimalField(
        max_digits=10, 
        decimal_places=2, 
        default=0.00, 
        verbose_name=_("Discount")
    )
    tax = models.DecimalField(
        max_digits=10, 
        decimal_places=2, 
        default=0.00, 
        verbose_name=_("Tax")
    )
    grand_total = models.DecimalField(
        max_digits=10, 
        decimal_places=2, 
        default=0.00, 
        verbose_name=_("Grand Total")
    )
    paid_amount = models.DecimalField(
        max_digits=10, 
        decimal_places=2, 
        default=0.00, 
        verbose_name=_("Paid Amount")
    )
    balance_due = models.DecimalField(
        max_digits=10, 
        decimal_places=2, 
        default=0.00, 
        verbose_name=_("Balance Due")
    )
    
    status = models.CharField(
        max_length=20, 
        choices=STATUS_CHOICES, 
        default='unpaid', 
        verbose_name=_("Status")
    )
    issue_date = models.DateField(
        default=timezone.now, 
        verbose_name=_("Issue Date")
    )
    due_date = models.DateField(
        null=True, 
        blank=True, 
        verbose_name=_("Due Date")
    )
    created_by = models.ForeignKey(
        'accounts.CustomUser', 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True, 
        verbose_name=_("Created By")
    )
    notes = models.TextField(
        blank=True, 
        null=True, 
        verbose_name=_("Notes")
    )
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name=_("Created At"))
    updated_at = models.DateTimeField(auto_now=True, verbose_name=_("Updated At"))

    class Meta:
        verbose_name = _("Invoice")
        verbose_name_plural = _("Invoices")
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['clinic', 'status']),
            models.Index(fields=['patient']),
            models.Index(fields=['invoice_number']),
        ]

    def __str__(self):
        return f"{self.invoice_number} - {self.patient}"

    def update_totals(self, save=True):
        """تحديث إجماليات الفاتورة تلقائياً"""
        # حساب مجموع العناصر
        items_total = sum(item.total_price for item in self.items.all())
        self.total_amount = items_total
        self.grand_total = max(self.total_amount - self.discount + self.tax, 0)
        
        # حساب مجموع المدفوعات
        total_paid = sum(payment.amount for payment in self.payments.all())
        self.paid_amount = total_paid
        self.balance_due = max(self.grand_total - self.paid_amount, 0)
        
        # تحديث الحالة إذا لم تكن ملغاة أو مسودة
        if self.status != 'cancelled' and self.status != 'draft':
            if self.balance_due <= 0:
                self.status = 'paid'
            elif self.paid_amount > 0:
                self.status = 'partially_paid'
            else:
                self.status = 'unpaid'
        
        if save:
            self.save(update_fields=['total_amount', 'grand_total', 'paid_amount', 'balance_due', 'status'])


class InvoiceItem(models.Model):
    """عناصر الفاتورة - كل سطر يمثل إجراء أو خدمة"""
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    invoice = models.ForeignKey(
        Invoice, 
        on_delete=models.CASCADE, 
        related_name='items', 
        verbose_name=_("Invoice")
    )
    procedure = models.ForeignKey(
        'procedures.Procedure', 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True, 
        related_name='invoice_items', 
        verbose_name=_("Procedure")
    )
    name = models.CharField(max_length=255, verbose_name=_("Item Name"))
    description = models.TextField(blank=True, null=True, verbose_name=_("Description"))
    quantity = models.PositiveIntegerField(default=1, verbose_name=_("Quantity"))
    unit_price = models.DecimalField(max_digits=10, decimal_places=2, verbose_name=_("Unit Price"))
    total_price = models.DecimalField(max_digits=10, decimal_places=2, verbose_name=_("Total Price"))

    class Meta:
        verbose_name = _("Invoice Item")
        verbose_name_plural = _("Invoice Items")

    def __str__(self):
        return f"{self.name} x {self.quantity}"

    def save(self, *args, **kwargs):
        self.total_price = self.unit_price * self.quantity
        super().save(*args, **kwargs)
        self.invoice.update_totals()

    def delete(self, *args, **kwargs):
        super().delete(*args, **kwargs)
        self.invoice.update_totals()


class Payment(models.Model):
    """نموذج الدفع - يسجل المدفوعات على الفواتير"""
    
    METHOD_CHOICES = [
        ('cash', _('Cash (نقداً)')),
        ('card', _('Credit/Debit Card (بطاقة)')),
        ('bank_transfer', _('Bank Transfer (تحويل بنكي)')),
        ('insurance', _('Insurance (تأمين)')),
        ('other', _('Other (آخر)')),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    invoice = models.ForeignKey(
        Invoice, 
        on_delete=models.CASCADE, 
        related_name='payments', 
        verbose_name=_("Invoice")
    )
    clinic = models.ForeignKey(
        'accounts.Clinic', 
        on_delete=models.CASCADE, 
        related_name='payments', 
        verbose_name=_("Clinic"), 
        null=True, 
        blank=True
    )
    amount = models.DecimalField(max_digits=10, decimal_places=2, verbose_name=_("Amount Paid"))
    payment_method = models.CharField(
        max_length=20, 
        choices=METHOD_CHOICES, 
        default='cash', 
        verbose_name=_("Payment Method")
    )
    payment_date = models.DateTimeField(default=timezone.now, verbose_name=_("Payment Date"))
    transaction_id = models.CharField(
        max_length=100, 
        blank=True, 
        null=True, 
        verbose_name=_("Transaction ID")
    )
    received_by = models.ForeignKey(
        'accounts.CustomUser', 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True, 
        verbose_name=_("Received By")
    )
    notes = models.TextField(blank=True, null=True, verbose_name=_("Notes"))

    class Meta:
        verbose_name = _("Payment")
        verbose_name_plural = _("Payments")
        ordering = ['-payment_date']

    def __str__(self):
        return f"{self.amount} for {self.invoice.invoice_number}"

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        self.invoice.update_totals()

    def delete(self, *args, **kwargs):
        super().delete(*args, **kwargs)
        self.invoice.update_totals()
