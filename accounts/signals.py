from django.db.models.signals import post_migrate
from django.contrib.auth.models import Group, Permission
from django.contrib.contenttypes.models import ContentType

def create_default_groups_and_permissions(sender, **kwargs):
    # This function is triggered by post_migrate
    group_permissions = {
        'Manager': [
            ('patients', 'patient', 'add_patient'),
            ('patients', 'patient', 'view_patient'),
            ('patients', 'patient', 'change_patient'),
            ('patients', 'patient', 'delete_patient'),
            ('accounts', 'customuser', 'add_customuser'),
            ('accounts', 'customuser', 'view_customuser'),
            ('accounts', 'customuser', 'change_customuser'),
            ('accounts', 'customuser', 'delete_customuser'),
            ('accounts', 'customuser', 'can_manage_permissions'),
        ],
        'Doctor': [
            ('patients', 'patient', 'add_patient'),
            ('patients', 'patient', 'view_patient'),
            ('patients', 'patient', 'change_patient'),
            ('accounts', 'customuser', 'view_customuser'),
        ],
        'Receptionist': [
            ('patients', 'patient', 'add_patient'),
            ('patients', 'patient', 'view_patient'),
            ('patients', 'patient', 'change_patient'),
            ('accounts', 'customuser', 'view_customuser'),
        ],
        'Assistant': [
            ('patients', 'patient', 'view_patient'),
            ('accounts', 'customuser', 'view_customuser'),
        ],
    }

    for group_name, perms in group_permissions.items():
        group, _ = Group.objects.get_or_create(name=group_name)
        group_perms = []
        for app_label, model_name, codename in perms:
            try:
                ct = ContentType.objects.get(app_label=app_label, model=model_name)
                perm = Permission.objects.get(content_type=ct, codename=codename)
                group_perms.append(perm)
            except Exception:
                # Content type or permission might not exist during early migrations
                pass
        if group_perms:
            group.permissions.set(group_perms)
