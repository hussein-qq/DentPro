from rest_framework import serializers
from .models import (
    CustomUser, UserProfile,
    Role, UserRole,
    Doctor
)
from django.contrib.auth.password_validation import validate_password



class UserProfileNestedSerializer(serializers.ModelSerializer):
    class Meta:
        model = UserProfile
        fields = ['phone', 'gender', 'birth_date', 'address', 'image']
    
    def validate_gender(self, value):
        from django.core.exceptions import ValidationError
        from core.validators_utils import validate_gender
        try:
            validate_gender(value)
        except ValidationError as e:
            raise serializers.ValidationError(e.message)
        return value.strip()

    def validate_phone(self, value):
        if value:
            from django.core.exceptions import ValidationError
            from core.validators_utils import validate_phone_number
            try:
                validate_phone_number(value)
            except ValidationError as e:
                raise serializers.ValidationError(e.message)
        return value.strip()


class DoctorNestedSerializer(serializers.ModelSerializer):
    class Meta:
        model = Doctor
        fields = ['specialization', 'license_number', 'revenue_share']


class UnifiedUserSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, validators=[validate_password])
    password2 = serializers.CharField(write_only=True)
    profile = UserProfileNestedSerializer()
    doctor_profile = DoctorNestedSerializer(required=False)
    
    user_type = serializers.ChoiceField(choices=[
        ('admin', 'Admin'),
        ('receptionist', 'Receptionist'),
        ('assistant', 'Assistant'),
        ('manager', 'Manager'),
        ('doctor', 'Doctor')
    ])

    class Meta:
        model = CustomUser
        fields = [
                    'id',
                    'username', 
                    'email', 
                    'first_name',
                    'last_name',
                    'user_type', 
                    'password', 
                    'password2', 
                    'profile', 
                    'doctor_profile'
                    ]

    def validate(self, attrs):
        from django.core.exceptions import ValidationError
        from core.validators_utils import validate_full_name, validate_email_format

        # 1. التحقق من تطابق كلمتي المرور
        if attrs.get('password') != attrs.get('password2'):
            raise serializers.ValidationError({"password": "كلمتا المرور غير متطابقتين."})

        # 2. التحقق من وجود ملف الطبيب إذا كان نوع المستخدم طبيباً
        if attrs.get('user_type') == 'doctor' and 'doctor_profile' not in self.initial_data:
            raise serializers.ValidationError({"DoctorProfile": "بيانات الطبيب مطلوبة لنوع المستخدم 'doctor'."})

        # 3. التحقق من الاسم الرباعي
        full_name = f"{attrs.get('first_name', '').strip()} {attrs.get('last_name', '').strip()}"
        try:
            validate_full_name(full_name)
        except ValidationError as e:
            raise serializers.ValidationError({"first_name": e.message})

        # 4. التحقق من صيغة البريد الإلكتروني
        email = attrs.get('email')
        if email:
            try:
                validate_email_format(email)
            except ValidationError as e:
                raise serializers.ValidationError({"email": e.message})

        return attrs
    def create(self, validated_data):
        profile_data = validated_data.pop('profile')
        doctor_data = validated_data.pop('doctor_profile', None)
        password = validated_data.pop('password')
        validated_data.pop('password2')

        user = CustomUser.objects.create_user(**validated_data)
        user.set_password(password)
        user.save()

        # تعيين المجموعة والصلاحيات للمستخدم الجديد
        from .permissions_utils import assign_user_group, assign_user_permissions
        assign_user_group(user, user.user_type)
        if user.user_type == 'manager':
            assign_user_permissions(user, {
                'perm_view_patient': True,
                'perm_add_patient': True,
                'perm_change_patient': True,
                'perm_delete_patient': True,
                'perm_view_employee': True,
                'perm_add_employee': True,
                'perm_change_employee': True,
                'perm_delete_employee': True,
                'perm_manage_permissions': True,
            })

        UserProfile.objects.create(user=user, **profile_data)

        if validated_data['user_type'] == 'doctor' and doctor_data:
            Doctor.objects.create(user=user, **doctor_data)

        return user

    def update(self, instance, validated_data):
        profile_data = validated_data.pop('profile', {})
        doctor_data = validated_data.pop('doctor_profile', {})

        instance.username = validated_data.get('username', instance.username)
        instance.email = validated_data.get('email', instance.email)
        instance.user_type = validated_data.get('user_type', instance.user_type)

        if 'password' in validated_data and validated_data['password']:
            instance.set_password(validated_data['password'])

        instance.save()

        # تحديث المجموعة والصلاحيات
        from .permissions_utils import assign_user_group, assign_user_permissions
        assign_user_group(instance, instance.user_type)
        if instance.user_type == 'manager':
            assign_user_permissions(instance, {
                'perm_view_patient': True,
                'perm_add_patient': True,
                'perm_change_patient': True,
                'perm_delete_patient': True,
                'perm_view_employee': True,
                'perm_add_employee': True,
                'perm_change_employee': True,
                'perm_delete_employee': True,
                'perm_manage_permissions': True,
            })

        profile = instance.profile
        for attr, value in profile_data.items():
            setattr(profile, attr, value)
        profile.save()

        if instance.user_type == 'doctor' and hasattr(instance, 'doctor_profile'):
            doctor = instance.doctor_profile
            for attr, value in doctor_data.items():
                setattr(doctor, attr, value)
            doctor.save()

        return instance
    
class DoctorProfileSerializer(serializers.ModelSerializer):
    """لعرض بيانات الطبيب + المستخدم + البروفايل"""
    profile = UserProfileNestedSerializer(source='user.profile')
    
    email = serializers.EmailField(source='user.email')
    first_name = serializers.CharField(source='user.first_name')
    last_name = serializers.CharField(source='user.last_name')
    username = serializers.CharField(source='user.username')
    user_type = serializers.CharField(source='user.user_type')

    class Meta:
        model = Doctor
        fields = [
            'id',
            'specialization',
            'license_number',
            'revenue_share',
            'username',
            'email',
            'first_name',
            'last_name',
            'user_type',
            'profile'
        ]
