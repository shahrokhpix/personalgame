from rest_framework import serializers
from django.contrib.auth import authenticate
from django.utils import timezone
from .models import CustomUser, PhoneVerification, InstagramAuth, TwoFactorAuth
import re


class PhoneVerificationSerializer(serializers.Serializer):
    """Serializer for phone number verification"""
    
    phone_number = serializers.CharField(max_length=15)
    
    def validate_phone_number(self, value):
        """Validate Iranian phone number format"""
        # Remove any spaces or special characters
        phone = re.sub(r'[^\d+]', '', value)
        
        # Check Iranian mobile number format
        if not re.match(r'^(\+98|0)?9\d{9}$', phone):
            raise serializers.ValidationError("شماره تلفن همراه معتبر نیست")
        
        # Normalize to international format
        if phone.startswith('0'):
            phone = '+98' + phone[1:]
        elif not phone.startswith('+98'):
            phone = '+98' + phone
            
        return phone


class VerifyCodeSerializer(serializers.Serializer):
    """Serializer for verifying SMS code"""
    
    phone_number = serializers.CharField(max_length=15)
    verification_code = serializers.CharField(max_length=6)
    
    def validate(self, attrs):
        phone_number = attrs.get('phone_number')
        verification_code = attrs.get('verification_code')
        
        try:
            verification = PhoneVerification.objects.filter(
                phone_number=phone_number,
                verification_code=verification_code,
                is_used=False
            ).latest('created_at')
            
            if not verification.is_valid():
                raise serializers.ValidationError("کد تأیید منقضی شده یا نامعتبر است")
                
        except PhoneVerification.DoesNotExist:
            raise serializers.ValidationError("کد تأیید نامعتبر است")
        
        attrs['verification'] = verification
        return attrs


class UserRegistrationSerializer(serializers.ModelSerializer):
    """Serializer for user registration"""
    
    password = serializers.CharField(write_only=True, min_length=8)
    password_confirm = serializers.CharField(write_only=True)
    
    class Meta:
        model = CustomUser
        fields = ['username', 'phone_number', 'full_name', 'birth_date', 
                 'gender', 'password', 'password_confirm']
        extra_kwargs = {
            'username': {'required': False},
            'phone_number': {'required': False},
        }
    
    def validate(self, attrs):
        if attrs.get('password') != attrs.get('password_confirm'):
            raise serializers.ValidationError("رمزهای عبور مطابقت ندارند")
        
        # At least one of username or phone_number is required
        if not attrs.get('username') and not attrs.get('phone_number'):
            raise serializers.ValidationError("نام کاربری یا شماره تلفن الزامی است")
        
        return attrs
    
    def create(self, validated_data):
        validated_data.pop('password_confirm')
        password = validated_data.pop('password')
        
        user = CustomUser.objects.create_user(**validated_data)
        user.set_password(password)
        user.save()
        
        return user


class UserLoginSerializer(serializers.Serializer):
    """Serializer for user login"""
    
    username = serializers.CharField(required=False)
    phone_number = serializers.CharField(required=False)
    password = serializers.CharField()
    
    def validate(self, attrs):
        username = attrs.get('username')
        phone_number = attrs.get('phone_number')
        password = attrs.get('password')
        
        if not username and not phone_number:
            raise serializers.ValidationError("نام کاربری یا شماره تلفن الزامی است")
        
        # Try to authenticate with username or phone
        user = None
        if username:
            user = authenticate(username=username, password=password)
        elif phone_number:
            try:
                user_obj = CustomUser.objects.get(phone_number=phone_number)
                user = authenticate(username=user_obj.username, password=password)
            except CustomUser.DoesNotExist:
                pass
        
        if not user:
            raise serializers.ValidationError("اطلاعات ورود نامعتبر است")
        
        if user.is_account_locked():
            raise serializers.ValidationError("حساب کاربری به دلیل تلاش‌های ناموفق قفل شده است")
        
        attrs['user'] = user
        return attrs


class InstagramAuthSerializer(serializers.Serializer):
    """Serializer for Instagram authentication"""
    
    access_token = serializers.CharField()
    instagram_user_id = serializers.CharField()
    instagram_username = serializers.CharField()
    
    def validate(self, attrs):
        # Here you would validate the Instagram token with Instagram API
        # For now, we'll assume it's valid
        return attrs


class UserProfileSerializer(serializers.ModelSerializer):
    """Serializer for user profile"""
    
    class Meta:
        model = CustomUser
        fields = ['id', 'username', 'phone_number', 'instagram_username', 
                 'full_name', 'birth_date', 'gender', 'phone_verified', 
                 'instagram_verified', 'two_factor_enabled', 'total_quizzes_taken',
                 'registration_date', 'last_activity']
        read_only_fields = ['id', 'phone_verified', 'instagram_verified', 
                           'total_quizzes_taken', 'registration_date', 'last_activity']


class TwoFactorSetupSerializer(serializers.Serializer):
    """Serializer for setting up two-factor authentication"""
    
    verification_code = serializers.CharField(max_length=6)
    
    def validate_verification_code(self, value):
        if not value.isdigit() or len(value) != 6:
            raise serializers.ValidationError("کد تأیید باید 6 رقم باشد")
        return value


class TwoFactorVerifySerializer(serializers.Serializer):
    """Serializer for verifying two-factor authentication"""
    
    code = serializers.CharField(max_length=8)
    backup_code = serializers.BooleanField(default=False)
    
    def validate(self, attrs):
        code = attrs.get('code')
        is_backup = attrs.get('backup_code', False)
        
        if is_backup:
            if not code.isdigit() or len(code) != 8:
                raise serializers.ValidationError("کد پشتیبان باید 8 رقم باشد")
        else:
            if not code.isdigit() or len(code) != 6:
                raise serializers.ValidationError("کد تأیید باید 6 رقم باشد")
        
        return attrs


class PasswordChangeSerializer(serializers.Serializer):
    """Serializer for changing password"""
    
    old_password = serializers.CharField()
    new_password = serializers.CharField(min_length=8)
    new_password_confirm = serializers.CharField()
    
    def validate(self, attrs):
        if attrs['new_password'] != attrs['new_password_confirm']:
            raise serializers.ValidationError("رمزهای عبور جدید مطابقت ندارند")
        return attrs
    
    def validate_old_password(self, value):
        user = self.context['request'].user
        if not user.check_password(value):
            raise serializers.ValidationError("رمز عبور فعلی نادرست است")
        return value


class PasswordResetSerializer(serializers.Serializer):
    """Serializer for password reset request"""
    
    phone_number = serializers.CharField(max_length=15)
    
    def validate_phone_number(self, value):
        # Normalize phone number
        phone = re.sub(r'[^\d+]', '', value)
        if phone.startswith('0'):
            phone = '+98' + phone[1:]
        elif not phone.startswith('+98'):
            phone = '+98' + phone
        
        try:
            CustomUser.objects.get(phone_number=phone)
        except CustomUser.DoesNotExist:
            raise serializers.ValidationError("کاربری با این شماره تلفن یافت نشد")
        
        return phone


class PasswordResetConfirmSerializer(serializers.Serializer):
    """Serializer for confirming password reset"""
    
    phone_number = serializers.CharField(max_length=15)
    verification_code = serializers.CharField(max_length=6)
    new_password = serializers.CharField(min_length=8)
    new_password_confirm = serializers.CharField()
    
    def validate(self, attrs):
        if attrs['new_password'] != attrs['new_password_confirm']:
            raise serializers.ValidationError("رمزهای عبور مطابقت ندارند")
        
        # Verify the code
        phone_number = attrs.get('phone_number')
        verification_code = attrs.get('verification_code')
        
        try:
            verification = PhoneVerification.objects.filter(
                phone_number=phone_number,
                verification_code=verification_code,
                is_used=False
            ).latest('created_at')
            
            if not verification.is_valid():
                raise serializers.ValidationError("کد تأیید منقضی شده یا نامعتبر است")
                
        except PhoneVerification.DoesNotExist:
            raise serializers.ValidationError("کد تأیید نامعتبر است")
        
        attrs['verification'] = verification
        return attrs