from django.urls import path
from . import views_web

app_name = 'billing_web'

urlpatterns = [
    path('', views_web.InvoiceListView.as_view(), name='invoice-list'),
    path('<uuid:pk>/', views_web.InvoiceDetailView.as_view(), name='invoice-detail'),
    path('create/', views_web.InvoiceCreateView.as_view(), name='invoice-create'),
    path('<uuid:pk>/update/', views_web.InvoiceUpdateView.as_view(), name='invoice-update'),
    path('<uuid:pk>/delete/', views_web.InvoiceDeleteView.as_view(), name='invoice-delete'),
    path('generate-from-exam/<int:exam_id>/', views_web.GenerateInvoiceFromExamView.as_view(), name='generate-from-exam'),
    path('<uuid:invoice_id>/add-payment/', views_web.AddPaymentView.as_view(), name='add-payment'),
    path('<uuid:pk>/print/', views_web.PrintInvoiceView.as_view(), name='invoice-print'),
]
