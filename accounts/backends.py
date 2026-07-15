from django.contrib.auth.backends import ModelBackend
from django.contrib.auth import get_user_model
from django.db.models import Q

class EmailOrUsernameBackend(ModelBackend):
    """
    Custom authentication backend that allows logging in using either
    the username or the email address.
    """
    def authenticate(self, request, username=None, password=None, **kwargs):
        UserModel = get_user_model()
        if username is None:
            username = kwargs.get(UserModel.USERNAME_FIELD) or kwargs.get('email') or kwargs.get('username')
            
        if not username:
            return None

        try:
            # Check username or email case-insensitively
            user = UserModel.objects.get(Q(username__iexact=username) | Q(email__iexact=username))
        except UserModel.DoesNotExist:
            return None
        except UserModel.MultipleObjectsReturned:
            # Handle duplicates if username of one user is same as email of another
            user = UserModel.objects.filter(Q(username__iexact=username) | Q(email__iexact=username)).first()
            
        if user.check_password(password) and self.user_can_authenticate(user):
            return user
        return None
