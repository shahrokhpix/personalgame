from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils import timezone
import uuid
import secrets
import string


class CustomUser(AbstractUser):
    """Extended user model with phone and Instagram authentication"""
    
    # Authentication methods
    phone_number = models.CharField(max_length=15, unique=True, null=True, blank=True)
    instagram_id = models.CharField(max_length=100, unique=True, null=True, blank=True)
    instagram_username = models.CharField(max_length=100, null=True, blank=True)
    
    # User profile
    full_name = models.CharField(max_length=200, null=True, blank=True)
    birth_date = models.DateField(null=True, blank=True)
    gender = models.CharField(max_length=10, choices=[
        ('male', 'مرد'),
        ('female', 'زن'),
        ('other', 'سایر')
    ], null=True, blank=True)
    
    # Authentication status
    phone_verified = models.BooleanField(default=False)
    instagram_verified = models.BooleanField(default=False)
    two_factor_enabled = models.BooleanField(default=False)
    
    # Privacy and security
    anonymous_token = models.CharField(max_length=50, unique=True, null=True, blank=True)
    last_login_ip = models.GenericIPAddressField(null=True, blank=True)
    failed_login_attempts = models.IntegerField(default=0)
    account_locked_until = models.DateTimeField(null=True, blank=True)
    
    # Statistics
    total_quizzes_taken = models.IntegerField(default=0)
    registration_date = models.DateTimeField(auto_now_add=True)
    last_activity = models.DateTimeField(auto_now=True)
    
    def save(self, *args, **kwargs):
        if not self.anonymous_token:
            self.anonymous_token = self.generate_anonymous_token()
        super().save(*args, **kwargs)
    
    def generate_anonymous_token(self):
        """Generate a unique anonymous token for privacy"""
        return 'anon_' + ''.join(secrets.choice(string.ascii_letters + string.digits) for _ in range(12))
    
    def is_account_locked(self):
        """Check if account is temporarily locked due to failed attempts"""
        if self.account_locked_until and self.account_locked_until > timezone.now():
            return True
        return False
    
    def reset_failed_attempts(self):
        """Reset failed login attempts counter"""
        self.failed_login_attempts = 0
        self.account_locked_until = None
        self.save()
    
    def increment_failed_attempts(self):
        """Increment failed login attempts and lock account if necessary"""
        self.failed_login_attempts += 1
        if self.failed_login_attempts >= 5:
            self.account_locked_until = timezone.now() + timezone.timedelta(minutes=30)
        self.save()
    
    def __str__(self):
        return self.username or self.phone_number or self.instagram_username or f"User {self.id}"


class PhoneVerification(models.Model):
    """Model for phone number verification codes"""
    
    phone_number = models.CharField(max_length=15)
    verification_code = models.CharField(max_length=6)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    is_used = models.BooleanField(default=False)
    attempts = models.IntegerField(default=0)
    
    class Meta:
        ordering = ['-created_at']
    
    def save(self, *args, **kwargs):
        if not self.expires_at:
            self.expires_at = timezone.now() + timezone.timedelta(minutes=5)
        super().save(*args, **kwargs)
    
    def is_expired(self):
        """Check if verification code has expired"""
        return timezone.now() > self.expires_at
    
    def is_valid(self):
        """Check if verification code is still valid"""
        return not self.is_used and not self.is_expired() and self.attempts < 3
    
    def generate_code(self):
        """Generate a new 6-digit verification code"""
        self.verification_code = ''.join(secrets.choice(string.digits) for _ in range(6))
        return self.verification_code
    
    def __str__(self):
        return f"Verification for {self.phone_number}"


class InstagramAuth(models.Model):
    """Model for Instagram authentication data"""
    
    user = models.OneToOneField(CustomUser, on_delete=models.CASCADE, related_name='instagram_auth')
    instagram_user_id = models.CharField(max_length=100, unique=True)
    access_token = models.TextField()
    refresh_token = models.TextField(null=True, blank=True)
    token_expires_at = models.DateTimeField()
    
    # Instagram profile data
    instagram_username = models.CharField(max_length=100)
    profile_picture_url = models.URLField(null=True, blank=True)
    follower_count = models.IntegerField(null=True, blank=True)
    following_count = models.IntegerField(null=True, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def is_token_expired(self):
        """Check if Instagram access token has expired"""
        return timezone.now() > self.token_expires_at
    
    def __str__(self):
        return f"Instagram auth for {self.instagram_username}"


class LoginSession(models.Model):
    """Model to track user login sessions for security"""
    
    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='login_sessions')
    session_key = models.CharField(max_length=40, unique=True)
    ip_address = models.GenericIPAddressField()
    user_agent = models.TextField()
    login_method = models.CharField(max_length=20, choices=[
        ('phone', 'Phone'),
        ('instagram', 'Instagram'),
        ('username', 'Username')
    ])
    
    created_at = models.DateTimeField(auto_now_add=True)
    last_activity = models.DateTimeField(auto_now=True)
    is_active = models.BooleanField(default=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Session for {self.user} from {self.ip_address}"


class TwoFactorAuth(models.Model):
    """Model for two-factor authentication"""
    
    user = models.OneToOneField(CustomUser, on_delete=models.CASCADE, related_name='two_factor')
    secret_key = models.CharField(max_length=32)
    backup_codes = models.JSONField(default=list)  # List of backup codes
    is_enabled = models.BooleanField(default=False)
    
    created_at = models.DateTimeField(auto_now_add=True)
    last_used = models.DateTimeField(null=True, blank=True)
    
    def generate_backup_codes(self):
        """Generate backup codes for two-factor authentication"""
        codes = []
        for _ in range(10):
            code = ''.join(secrets.choice(string.digits) for _ in range(8))
            codes.append(code)
        self.backup_codes = codes
        return codes
    
    def use_backup_code(self, code):
        """Use a backup code and remove it from the list"""
        if code in self.backup_codes:
            self.backup_codes.remove(code)
            self.save()
            return True
        return False
    
    def __str__(self):
        return f"2FA for {self.user}"
