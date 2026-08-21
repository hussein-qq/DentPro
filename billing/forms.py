from django import forms
from .models import Invoice, Payment
from patients.models import Patient
from appointment.models import Appointment
from procedures.models import ClinicalExam


class InvoiceForm(forms.ModelForm):
    """نموذج إنشاء/تعديل الفاتورة"""
    
    class Meta:
        model = Invoice
        fields = ['patient', 'appointment', 'clinical_exam', 'discount', 'tax', 'status', 'due_date', 'notes']
        widgets = {
            'patient': forms.Select(attrs={
                'class': 'form-select select-field rounded-xl p-2.5 bg-transparent border-[var(--border-color)] text-[var(--text-white)] w-full'
            }),
            'appointment': forms.Select(attrs={
                'class': 'form-select select-field rounded-xl p-2.5 bg-transparent border-[var(--border-color)] text-[var(--text-white)] w-full'
            }),
            'clinical_exam': forms.Select(attrs={
                'class': 'form-select select-field rounded-xl p-2.5 bg-transparent border-[var(--border-color)] text-[var(--text-white)] w-full'
            }),
            'discount': forms.NumberInput(attrs={
                'class': 'form-control rounded-xl p-2.5 bg-transparent border-[var(--border-color)] text-[var(--text-white)] w-full',
                'step': '0.01'
            }),
            'tax': forms.NumberInput(attrs={
                'class': 'form-control rounded-xl p-2.5 bg-transparent border-[var(--border-color)] text-[var(--text-white)] w-full',
                'step': '0.01'
            }),
            'status': forms.Select(attrs={
                'class': 'form-select select-field rounded-xl p-2.5 bg-transparent border-[var(--border-color)] text-[var(--text-white)] w-full'
            }),
            'due_date': forms.DateInput(attrs={
                'class': 'form-control rounded-xl p-2.5 bg-transparent border-[var(--border-color)] text-[var(--text-white)] w-full',
                'type': 'date'
            }),
            'notes': forms.Textarea(attrs={
                'class': 'form-control rounded-xl p-2.5 bg-transparent border-[var(--border-color)] text-[var(--text-white)] w-full',
                'rows': 3
            }),
        }

    def __init__(self, *args, **kwargs):
        user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        if user and user.clinic:
            # تصفية البيانات حسب العيادة للمستخدم الحالي
            self.fields['patient'].queryset = Patient.objects.filter(
                clinic=user.clinic, 
                is_archived=False
            )
            self.fields['appointment'].queryset = Appointment.objects.filter(
                clinic=user.clinic
            )
            self.fields['clinical_exam'].queryset = ClinicalExam.objects.filter(
                patient__clinic=user.clinic
            )


class PaymentForm(forms.ModelForm):
    """نموذج تسجيل دفعة جديدة"""
    
    class Meta:
        model = Payment
        fields = ['amount', 'payment_method', 'transaction_id', 'notes']
        widgets = {
            'amount': forms.NumberInput(attrs={
                'class': 'form-control rounded-xl p-2.5 bg-transparent border-[var(--border-color)] text-[var(--text-white)] w-full',
                'step': '0.01'
            }),
            'payment_method': forms.Select(attrs={
                'class': 'form-select select-field rounded-xl p-2.5 bg-transparent border-[var(--border-color)] text-[var(--text-white)] w-full'
            }),
            'transaction_id': forms.TextInput(attrs={
                'class': 'form-control rounded-xl p-2.5 bg-transparent border-[var(--border-color)] text-[var(--text-white)] w-full'
            }),
            'notes': forms.Textarea(attrs={
                'class': 'form-control rounded-xl p-2.5 bg-transparent border-[var(--border-color)] text-[var(--text-white)] w-full',
                'rows': 2
            }),
        }
