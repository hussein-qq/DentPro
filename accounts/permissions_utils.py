from rest_framework.permissions import BasePermission

# =====================================================================
# Standalone Pure Validator Functions (Service Layer Helpers)
# =====================================================================

def is_doctor(user) -> bool:
    """Checks if the user is an authenticated doctor/dentist."""
    return bool(
        user and 
        user.is_authenticated and 
        user.user_type == 'doctor'
    )

def is_receptionist(user) -> bool:
    """Checks if the user is an authenticated receptionist."""
    return bool(
        user and 
        user.is_authenticated and 
        user.user_type == 'receptionist'
    )

def is_manager(user) -> bool:
    """Checks if the user is an admin, manager, or superuser."""
    return bool(
        user and 
        user.is_authenticated and 
        (user.user_type in ('admin', 'manager') or user.is_superuser)
    )

# =====================================================================
# Custom DRF Permission Classes
# =====================================================================

class IsDoctor(BasePermission):
    """DRF permission wrapper for doctors."""
    def has_permission(self, request, view):
        return is_doctor(request.user)

class IsReceptionist(BasePermission):
    """DRF permission wrapper for receptionists."""
    def has_permission(self, request, view):
        return is_receptionist(request.user)

class IsManager(BasePermission):
    """DRF permission wrapper for managers and administrators."""
    def has_permission(self, request, view):
        return is_manager(request.user)

# =====================================================================
# Permission Assignment & Group Mapping Utilities
# =====================================================================

from django.contrib.auth.models import Group, Permission

def assign_user_group(user, user_type):
    """Assigns the user to the standard role Group."""
    group_map = {
        'manager': 'Manager',
        'doctor': 'Doctor',
        'receptionist': 'Receptionist',
        'assistant': 'Assistant',
    }
    group_name = group_map.get(user_type)
    if group_name:
        group, _ = Group.objects.get_or_create(name=group_name)
        user.groups.set([group])
    else:
        user.groups.clear()

def assign_user_permissions(user, cleaned_data):
    """Sets direct user permissions overrides based on checkboxes."""
    perm_mapping = {
        'perm_view_patient': ('patients', 'view_patient'),
        'perm_add_patient': ('patients', 'add_patient'),
        'perm_change_patient': ('patients', 'change_patient'),
        'perm_delete_patient': ('patients', 'delete_patient'),
        'perm_view_employee': ('accounts', 'view_customuser'),
        'perm_add_employee': ('accounts', 'add_customuser'),
        'perm_change_employee': ('accounts', 'change_customuser'),
        'perm_delete_employee': ('accounts', 'delete_customuser'),
        'perm_manage_permissions': ('accounts', 'can_manage_permissions'),
    }
    
    permissions_to_set = []
    for field_name, (app_label, codename) in perm_mapping.items():
        if cleaned_data.get(field_name):
            try:
                perm = Permission.objects.get(content_type__app_label=app_label, codename=codename)
                permissions_to_set.append(perm)
            except Permission.DoesNotExist:
                pass
                
    user.user_permissions.set(permissions_to_set)

# =====================================================================
# Strict Django Model Permissions for REST API
# =====================================================================

from rest_framework.permissions import DjangoModelPermissions

class StrictDjangoModelPermissions(DjangoModelPermissions):
    """Subclass of DjangoModelPermissions that also enforces GET check (view_*)."""
    perms_map = {
        'GET': ['%(app_label)s.view_%(model_name)s'],
        'OPTIONS': [],
        'HEAD': [],
        'POST': ['%(app_label)s.add_%(model_name)s'],
        'PUT': ['%(app_label)s.change_%(model_name)s'],
        'PATCH': ['%(app_label)s.change_%(model_name)s'],
        'DELETE': ['%(app_label)s.delete_%(model_name)s'],
    }
