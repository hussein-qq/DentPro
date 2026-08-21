from django.views.generic import ListView, DetailView, CreateView, UpdateView, DeleteView, View
from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy, reverse
from django.contrib import messages
from django.utils import timezone
from django.db import models
from .models import Invoice, InvoiceItem, Payment
from .forms import InvoiceForm, PaymentForm
from procedures.models import ClinicalExam


class InvoiceListView(LoginRequiredMixin, PermissionRequiredMixin, ListView):
    """عرض قائمة الفواتير مع دعم البحث والتصفية"""
    
    model = Invoice
    template_name = 'billing/invoice_list.html'
    context_object_name = 'invoices'
    permission_required = 'billing.view_invoice'
    raise_exception = True

    def get_queryset(self):
        queryset = Invoice.objects.filter(
            clinic=self.request.user.clinic
        ).select_related('patient', 'created_by')
        
        # بحث حسب رقم الفاتورة أو اسم المريض أو الهاتف
        search_query = self.request.GET.get('q')
        if search_query:
            queryset = queryset.filter(
                models.Q(invoice_number__icontains=search_query) |
                models.Q(patient__first_name__icontains=search_query) |
                models.Q(patient__last_name__icontains=search_query) |
                models.Q(patient__phone__icontains=search_query)
            )

        # تصفية حسب الحالة
        status_filter = self.request.GET.get('status')
        if status_filter:
            queryset = queryset.filter(status=status_filter)

        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['search_query'] = self.request.GET.get('q', '')
        context['status_filter'] = self.request.GET.get('status', '')
        return context


class InvoiceDetailView(LoginRequiredMixin, PermissionRequiredMixin, DetailView):
    """عرض تفاصيل الفاتورة مع سجل المدفوعات"""
    
    model = Invoice
    template_name = 'billing/invoice_detail.html'
    context_object_name = 'invoice'
    permission_required = 'billing.view_invoice'
    raise_exception = True

    def get_queryset(self):
        return Invoice.objects.filter(clinic=self.request.user.clinic)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['payment_form'] = PaymentForm()
        return context


class InvoiceCreateView(LoginRequiredMixin, PermissionRequiredMixin, CreateView):
    """إنشاء فاتورة جديدة"""
    
    model = Invoice
    form_class = InvoiceForm
    template_name = 'billing/invoice_form.html'
    permission_required = 'billing.add_invoice'
    raise_exception = True

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.request.user
        return kwargs

    def form_valid(self, form):
        form.instance.clinic = self.request.user.clinic
        form.instance.created_by = self.request.user
        messages.success(self.request, "Invoice created successfully.")
        return super().form_valid(form)

    def get_success_url(self):
        return reverse('billing_web:invoice-detail', kwargs={'pk': self.object.pk})


class InvoiceUpdateView(LoginRequiredMixin, PermissionRequiredMixin, UpdateView):
    """تعديل فاتورة موجودة"""
    
    model = Invoice
    form_class = InvoiceForm
    template_name = 'billing/invoice_form.html'
    permission_required = 'billing.change_invoice'
    raise_exception = True

    def get_queryset(self):
        return Invoice.objects.filter(clinic=self.request.user.clinic)

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.request.user
        return kwargs

    def form_valid(self, form):
        messages.success(self.request, "Invoice updated successfully.")
        response = super().form_valid(form)
        self.object.update_totals()
        return response

    def get_success_url(self):
        return reverse('billing_web:invoice-detail', kwargs={'pk': self.object.pk})


class InvoiceDeleteView(LoginRequiredMixin, PermissionRequiredMixin, DeleteView):
    """حذف فاتورة (فقط إذا لم تكن مدفوعة)"""
    
    model = Invoice
    template_name = 'billing/invoice_confirm_delete.html'
    success_url = reverse_lazy('billing_web:invoice-list')
    permission_required = 'billing.delete_invoice'
    raise_exception = True

    def get_queryset(self):
        return Invoice.objects.filter(clinic=self.request.user.clinic)

    def form_valid(self, form):
        if self.get_object().paid_amount > 0:
            messages.error(
                self.request, 
                "Cannot delete invoice with recorded payments. Mark it as Cancelled instead."
            )
            return redirect('billing_web:invoice-detail', pk=self.get_object().pk)
        messages.success(self.request, "Invoice deleted successfully.")
        return super().form_valid(form)


class GenerateInvoiceFromExamView(LoginRequiredMixin, PermissionRequiredMixin, View):
    """توليد فاتورة تلقائياً من فحص سريري"""
    
    permission_required = 'billing.add_invoice'
    raise_exception = True

    def get(self, request, exam_id):
        exam = get_object_or_404(
            ClinicalExam, 
            pk=exam_id, 
            patient__clinic=request.user.clinic
        )
        
        # التحقق من وجود فاتورة سابقة لهذا الفحص
        existing_invoice = Invoice.objects.filter(
            clinical_exam=exam, 
            clinic=request.user.clinic
        ).first()
        if existing_invoice:
            messages.info(request, "Invoice already exists for this clinical exam.")
            return redirect('billing_web:invoice-detail', pk=existing_invoice.pk)
        
        # إنشاء فاتورة جديدة
        invoice = Invoice.objects.create(
            patient=exam.patient,
            clinic=request.user.clinic,
            appointment=exam.appointment,
            clinical_exam=exam,
            created_by=request.user,
            status='unpaid',
            notes=f"Generated automatically from Clinical Exam on {exam.created_at.date()}"
        )
        
        # إضافة الإجراءات كعناصر في الفاتورة
        procedures = exam.procedures.all()
        for proc in procedures:
            InvoiceItem.objects.create(
                invoice=invoice,
                procedure=proc,
                name=proc.name,
                description=proc.description or "",
                quantity=1,
                unit_price=proc.cost or 0.00,
            )
            
        invoice.update_totals()
        messages.success(
            request, 
            f"Invoice {invoice.invoice_number} successfully generated from Clinical Exam."
        )
        return redirect('billing_web:invoice-detail', pk=invoice.pk)


class AddPaymentView(LoginRequiredMixin, PermissionRequiredMixin, View):
    """إضافة دفعة جديدة لفاتورة"""
    
    permission_required = 'billing.add_payment'
    raise_exception = True

    def post(self, request, invoice_id):
        invoice = get_object_or_404(
            Invoice, 
            pk=invoice_id, 
            clinic=request.user.clinic
        )
        form = PaymentForm(request.POST)
        if form.is_valid():
            payment = form.save(commit=False)
            payment.invoice = invoice
            payment.clinic = request.user.clinic
            payment.received_by = request.user
            payment.save()
            messages.success(request, f"Payment of {payment.amount} successfully added.")
        else:
            messages.error(request, "Error adding payment. Please check inputs.")
        return redirect('billing_web:invoice-detail', pk=invoice.pk)


class PrintInvoiceView(LoginRequiredMixin, PermissionRequiredMixin, DetailView):
    """عرض طباعة الفاتورة"""
    
    model = Invoice
    template_name = 'billing/invoice_print.html'
    context_object_name = 'invoice'
    permission_required = 'billing.view_invoice'
    raise_exception = True

    def get_queryset(self):
        return Invoice.objects.filter(clinic=self.request.user.clinic)
