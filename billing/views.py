from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated
from accounts.permissions_utils import StrictDjangoModelPermissions
from .models import Invoice, Payment
from .serializers import InvoiceSerializer, PaymentSerializer


class InvoiceViewSet(viewsets.ModelViewSet):
    """DRF ViewSet for Invoice CRUD operations with clinic isolation"""
    
    serializer_class = InvoiceSerializer
    permission_classes = [IsAuthenticated, StrictDjangoModelPermissions]

    def get_queryset(self):
        # Filter invoices by user's clinic for multi-tenant isolation
        return Invoice.objects.filter(clinic=self.request.user.clinic)

    def perform_create(self, serializer):
        # Automatically set clinic and created_by on creation
        serializer.save(
            clinic=self.request.user.clinic,
            created_by=self.request.user
        )


class PaymentViewSet(viewsets.ModelViewSet):
    """DRF ViewSet for Payment CRUD operations with clinic isolation"""
    
    serializer_class = PaymentSerializer
    permission_classes = [IsAuthenticated, StrictDjangoModelPermissions]

    def get_queryset(self):
        # Filter payments by user's clinic for multi-tenant isolation
        return Payment.objects.filter(clinic=self.request.user.clinic)

    def perform_create(self, serializer):
        # Automatically set clinic and received_by on creation
        serializer.save(
            clinic=self.request.user.clinic,
            received_by=self.request.user
        )
