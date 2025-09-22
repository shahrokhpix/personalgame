# نمایش‌های سیستم احراز هویت
from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.contrib import messages
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.core.validators import validate_email
from django.core.exceptions import ValidationError
from django.utils import timezone
from django.db import IntegrityError
import json
import re

from .models import CustomUser


# API Views

@csrf_exempt
@require_http_methods(["POST"])
def register_api(request):
    """ثبت‌نام کاربر - API"""
    try:
        data = json.loads(request.body)
        
        # اعتبارسنجی داده‌ها
        username = data.get('username', '').strip()
        email = data.get('email', '').strip()
        password = data.get('password', '')
        password_confirm = data.get('password_confirm', '')
        first_name = data.get('first_name', '').strip()
        last_name = data.get('last_name', '').strip()
        
        # بررسی فیلدهای اجباری
        if not all([username, email, password]):
            return JsonResponse({
                'success': False,
                'error': 'نام کاربری، ایمیل و رمز عبور الزامی است'
            }, status=400)
        
        # بررسی تطابق رمز عبور
        if password != password_confirm:
            return JsonResponse({
                'success': False,
                'error': 'رمز عبور و تکرار آن مطابقت ندارند'
            }, status=400)
        
        # اعتبارسنجی ایمیل
        try:
            validate_email(email)
        except ValidationError:
            return JsonResponse({
                'success': False,
                'error': 'فرمت ایمیل نامعتبر است'
            }, status=400)
        
        # بررسی قوت رمز عبور
        if len(password) < 8:
            return JsonResponse({
                'success': False,
                'error': 'رمز عبور باید حداقل 8 کاراکتر باشد'
            }, status=400)
        
        # بررسی وجود کاربر
        if User.objects.filter(username=username).exists():
            return JsonResponse({
                'success': False,
                'error': 'این نام کاربری قبلاً استفاده شده است'
            }, status=400)
        
        if User.objects.filter(email=email).exists():
            return JsonResponse({
                'success': False,
                'error': 'این ایمیل قبلاً ثبت شده است'
            }, status=400)
        
        # ایجاد کاربر
        user = User.objects.create_user(
            username=username,
            email=email,
            password=password,
            first_name=first_name,
            last_name=last_name
        )
        
        # ایجاد پروفایل کاربر
        UserProfile.objects.create(
            user=user,
            birth_date=data.get('birth_date'),
            gender=data.get('gender', 'other'),
            phone_number=data.get('phone_number', ''),
            bio=data.get('bio', ''),
            privacy_settings={
                'show_results': data.get('show_results', True),
                'allow_comparison': data.get('allow_comparison', True)
            }
        )
        
        return JsonResponse({
            'success': True,
            'message': 'ثبت‌نام با موفقیت انجام شد',
            'user_id': user.id
        })
        
    except IntegrityError:
        return JsonResponse({
            'success': False,
            'error': 'خطا در ایجاد کاربر'
        }, status=400)
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': f'خطای سیستمی: {str(e)}'
        }, status=500)


@csrf_exempt
@require_http_methods(["POST"])
def login_api(request):
    """ورود کاربر - API"""
    try:
        data = json.loads(request.body)
        
        username = data.get('username', '').strip()
        password = data.get('password', '')
        
        if not username or not password:
            return JsonResponse({
                'success': False,
                'error': 'نام کاربری و رمز عبور الزامی است'
            }, status=400)
        
        # احراز هویت
        user = authenticate(request, username=username, password=password)
        
        if user is not None:
            if user.is_active:
                login(request, user)
                
                # به‌روزرسانی آخرین ورود
                try:
                    profile = user.userprofile
                    profile.last_login_ip = get_client_ip(request)
                    profile.save()
                except UserProfile.DoesNotExist:
                    # ایجاد پروفایل در صورت عدم وجود
                    UserProfile.objects.create(user=user)
                
                return JsonResponse({
                    'success': True,
                    'message': 'ورود موفقیت‌آمیز بود',
                    'user': {
                        'id': user.id,
                        'username': user.username,
                        'email': user.email,
                        'first_name': user.first_name,
                        'last_name': user.last_name
                    }
                })
            else:
                return JsonResponse({
                    'success': False,
                    'error': 'حساب کاربری غیرفعال است'
                }, status=400)
        else:
            return JsonResponse({
                'success': False,
                'error': 'نام کاربری یا رمز عبور اشتباه است'
            }, status=400)
            
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': f'خطای سیستمی: {str(e)}'
        }, status=500)


@csrf_exempt
@require_http_methods(["POST"])
def logout_api(request):
    """خروج کاربر - API"""
    try:
        if request.user.is_authenticated:
            logout(request)
            return JsonResponse({
                'success': True,
                'message': 'خروج موفقیت‌آمیز بود'
            })
        else:
            return JsonResponse({
                'success': False,
                'error': 'کاربر وارد نشده است'
            }, status=400)
            
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': f'خطای سیستمی: {str(e)}'
        }, status=500)


@csrf_exempt
@require_http_methods(["GET"])
def profile_api(request):
    """دریافت پروفایل کاربر - API"""
    try:
        if not request.user.is_authenticated:
            return JsonResponse({
                'success': False,
                'error': 'کاربر وارد نشده است'
            }, status=401)
        
        user = request.user
        
        try:
            profile = user.userprofile
        except UserProfile.DoesNotExist:
            # ایجاد پروفایل در صورت عدم وجود
            profile = UserProfile.objects.create(user=user)
        
        profile_data = {
            'user': {
                'id': user.id,
                'username': user.username,
                'email': user.email,
                'first_name': user.first_name,
                'last_name': user.last_name,
                'date_joined': user.date_joined.isoformat(),
                'last_login': user.last_login.isoformat() if user.last_login else None
            },
            'profile': {
                'birth_date': profile.birth_date.isoformat() if profile.birth_date else None,
                'gender': profile.gender,
                'phone_number': profile.phone_number,
                'bio': profile.bio,
                'avatar_url': profile.avatar.url if profile.avatar else None,
                'privacy_settings': profile.privacy_settings,
                'notification_settings': profile.notification_settings,
                'quiz_count': profile.quiz_count,
                'last_quiz_date': profile.last_quiz_date.isoformat() if profile.last_quiz_date else None
            }
        }
        
        return JsonResponse({
            'success': True,
            'profile': profile_data
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': f'خطای سیستمی: {str(e)}'
        }, status=500)


@csrf_exempt
@require_http_methods(["PUT"])
def update_profile_api(request):
    """به‌روزرسانی پروفایل کاربر - API"""
    try:
        if not request.user.is_authenticated:
            return JsonResponse({
                'success': False,
                'error': 'کاربر وارد نشده است'
            }, status=401)
        
        data = json.loads(request.body)
        user = request.user
        
        # به‌روزرسانی اطلاعات کاربر
        if 'first_name' in data:
            user.first_name = data['first_name'].strip()
        if 'last_name' in data:
            user.last_name = data['last_name'].strip()
        if 'email' in data:
            email = data['email'].strip()
            try:
                validate_email(email)
                if User.objects.filter(email=email).exclude(id=user.id).exists():
                    return JsonResponse({
                        'success': False,
                        'error': 'این ایمیل قبلاً ثبت شده است'
                    }, status=400)
                user.email = email
            except ValidationError:
                return JsonResponse({
                    'success': False,
                    'error': 'فرمت ایمیل نامعتبر است'
                }, status=400)
        
        user.save()
        
        # به‌روزرسانی پروفایل
        try:
            profile = user.userprofile
        except UserProfile.DoesNotExist:
            profile = UserProfile.objects.create(user=user)
        
        if 'birth_date' in data and data['birth_date']:
            profile.birth_date = data['birth_date']
        if 'gender' in data:
            profile.gender = data['gender']
        if 'phone_number' in data:
            profile.phone_number = data['phone_number'].strip()
        if 'bio' in data:
            profile.bio = data['bio'].strip()
        if 'privacy_settings' in data:
            profile.privacy_settings.update(data['privacy_settings'])
        if 'notification_settings' in data:
            profile.notification_settings.update(data['notification_settings'])
        
        profile.save()
        
        return JsonResponse({
            'success': True,
            'message': 'پروفایل با موفقیت به‌روزرسانی شد'
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': f'خطای سیستمی: {str(e)}'
        }, status=500)


@csrf_exempt
@require_http_methods(["POST"])
def change_password_api(request):
    """تغییر رمز عبور - API"""
    try:
        if not request.user.is_authenticated:
            return JsonResponse({
                'success': False,
                'error': 'کاربر وارد نشده است'
            }, status=401)
        
        data = json.loads(request.body)
        
        current_password = data.get('current_password', '')
        new_password = data.get('new_password', '')
        confirm_password = data.get('confirm_password', '')
        
        if not all([current_password, new_password, confirm_password]):
            return JsonResponse({
                'success': False,
                'error': 'تمام فیلدها الزامی است'
            }, status=400)
        
        # بررسی رمز عبور فعلی
        if not request.user.check_password(current_password):
            return JsonResponse({
                'success': False,
                'error': 'رمز عبور فعلی اشتباه است'
            }, status=400)
        
        # بررسی تطابق رمز عبور جدید
        if new_password != confirm_password:
            return JsonResponse({
                'success': False,
                'error': 'رمز عبور جدید و تکرار آن مطابقت ندارند'
            }, status=400)
        
        # بررسی قوت رمز عبور
        if len(new_password) < 8:
            return JsonResponse({
                'success': False,
                'error': 'رمز عبور باید حداقل 8 کاراکتر باشد'
            }, status=400)
        
        # تغییر رمز عبور
        request.user.set_password(new_password)
        request.user.save()
        
        return JsonResponse({
            'success': True,
            'message': 'رمز عبور با موفقیت تغییر کرد'
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': f'خطای سیستمی: {str(e)}'
        }, status=500)


# Helper Functions

def get_client_ip(request):
    """دریافت IP کلاینت"""
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0]
    else:
        ip = request.META.get('REMOTE_ADDR')
    return ip


# Web Views (اختیاری)

def register_view(request):
    """صفحه ثبت‌نام"""
    if request.user.is_authenticated:
        return redirect('quiz:dashboard')
    
    if request.method == 'POST':
        # پردازش فرم ثبت‌نام
        username = request.POST.get('username', '').strip()
        email = request.POST.get('email', '').strip()
        password = request.POST.get('password', '')
        password_confirm = request.POST.get('password_confirm', '')
        
        # اعتبارسنجی
        if not all([username, email, password]):
            messages.error(request, 'تمام فیلدها الزامی است')
        elif password != password_confirm:
            messages.error(request, 'رمز عبور و تکرار آن مطابقت ندارند')
        elif len(password) < 8:
            messages.error(request, 'رمز عبور باید حداقل 8 کاراکتر باشد')
        elif User.objects.filter(username=username).exists():
            messages.error(request, 'این نام کاربری قبلاً استفاده شده است')
        elif User.objects.filter(email=email).exists():
            messages.error(request, 'این ایمیل قبلاً ثبت شده است')
        else:
            try:
                validate_email(email)
                user = User.objects.create_user(
                    username=username,
                    email=email,
                    password=password
                )
                UserProfile.objects.create(user=user)
                messages.success(request, 'ثبت‌نام با موفقیت انجام شد')
                return redirect('auth:login')
            except ValidationError:
                messages.error(request, 'فرمت ایمیل نامعتبر است')
            except Exception as e:
                messages.error(request, f'خطا در ثبت‌نام: {str(e)}')
    
    return render(request, 'authentication/register.html')


def login_view(request):
    """صفحه ورود"""
    if request.user.is_authenticated:
        return redirect('quiz:dashboard')
    
    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')
        
        if not username or not password:
            messages.error(request, 'نام کاربری و رمز عبور الزامی است')
        else:
            user = authenticate(request, username=username, password=password)
            if user is not None:
                if user.is_active:
                    login(request, user)
                    messages.success(request, 'خوش آمدید!')
                    next_url = request.GET.get('next', 'quiz:dashboard')
                    return redirect(next_url)
                else:
                    messages.error(request, 'حساب کاربری غیرفعال است')
            else:
                messages.error(request, 'نام کاربری یا رمز عبور اشتباه است')
    
    return render(request, 'authentication/login.html')


def logout_view(request):
    """خروج کاربر"""
    logout(request)
    messages.success(request, 'با موفقیت خارج شدید')
    return redirect('quiz:home')


@login_required
def profile_view(request):
    """صفحه پروفایل"""
    try:
        profile = request.user.userprofile
    except UserProfile.DoesNotExist:
        profile = UserProfile.objects.create(user=request.user)
    
    context = {
        'profile': profile
    }
    
    return render(request, 'authentication/profile.html', context)
