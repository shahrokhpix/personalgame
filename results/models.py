"""
مدل‌های سیستم نتایج و گزارش‌گیری
"""

from django.db import models
from django.contrib.auth import get_user_model
from django.utils import timezone
from django.core.validators import MinValueValidator, MaxValueValidator
import uuid
import json

User = get_user_model()


class ResultTemplate(models.Model):
    """قالب‌های نمایش نتایج"""
    
    TEMPLATE_TYPES = [
        ('detailed', 'تفصیلی'),
        ('summary', 'خلاصه'),
        ('infographic', 'اینفوگرافیک'),
        ('comparison', 'مقایسه‌ای'),
        ('professional', 'حرفه‌ای'),
    ]
    
    name = models.CharField('نام قالب', max_length=100)
    template_type = models.CharField('نوع قالب', max_length=20, choices=TEMPLATE_TYPES)
    description = models.TextField('توضیحات', blank=True)
    
    # تنظیمات قالب
    layout_config = models.JSONField('تنظیمات چیدمان', default=dict)
    color_scheme = models.JSONField('طرح رنگی', default=dict)
    font_settings = models.JSONField('تنظیمات فونت', default=dict)
    
    # نمایش عناصر
    show_personality_type = models.BooleanField('نمایش تیپ شخصیتی', default=True)
    show_trait_scores = models.BooleanField('نمایش امتیاز ویژگی‌ها', default=True)
    show_strengths = models.BooleanField('نمایش نقاط قوت', default=True)
    show_weaknesses = models.BooleanField('نمایش نقاط ضعف', default=True)
    show_career_suggestions = models.BooleanField('نمایش پیشنهادات شغلی', default=True)
    show_famous_people = models.BooleanField('نمایش افراد مشهور', default=True)
    show_compatibility = models.BooleanField('نمایش سازگاری', default=False)
    
    is_active = models.BooleanField('فعال', default=True)
    is_premium = models.BooleanField('پریمیوم', default=False)
    
    created_at = models.DateTimeField('تاریخ ایجاد', auto_now_add=True)
    updated_at = models.DateTimeField('تاریخ به‌روزرسانی', auto_now=True)
    
    class Meta:
        verbose_name = 'قالب نتیجه'
        verbose_name_plural = 'قالب‌های نتایج'
        ordering = ['name']
    
    def __str__(self):
        return f"{self.name} ({self.get_template_type_display()})"


class ResultVisualization(models.Model):
    """تنظیمات تجسم نتایج"""
    
    CHART_TYPES = [
        ('radar', 'نمودار رادار'),
        ('bar', 'نمودار میله‌ای'),
        ('pie', 'نمودار دایره‌ای'),
        ('line', 'نمودار خطی'),
        ('donut', 'نمودار حلقه‌ای'),
        ('gauge', 'نمودار سنج'),
    ]
    
    name = models.CharField('نام تجسم', max_length=100)
    chart_type = models.CharField('نوع نمودار', max_length=20, choices=CHART_TYPES)
    description = models.TextField('توضیحات', blank=True)
    
    # تنظیمات نمودار
    chart_config = models.JSONField('تنظیمات نمودار', default=dict)
    animation_config = models.JSONField('تنظیمات انیمیشن', default=dict)
    interaction_config = models.JSONField('تنظیمات تعامل', default=dict)
    
    # رنگ‌بندی
    color_palette = models.JSONField('پالت رنگی', default=list)
    gradient_colors = models.JSONField('رنگ‌های گرادیان', default=list)
    
    is_active = models.BooleanField('فعال', default=True)
    is_interactive = models.BooleanField('تعاملی', default=True)
    
    created_at = models.DateTimeField('تاریخ ایجاد', auto_now_add=True)
    
    class Meta:
        verbose_name = 'تجسم نتیجه'
        verbose_name_plural = 'تجسم‌های نتایج'
        ordering = ['name']
    
    def __str__(self):
        return f"{self.name} ({self.get_chart_type_display()})"


class ResultExport(models.Model):
    """صادرات نتایج"""
    
    EXPORT_FORMATS = [
        ('pdf', 'PDF'),
        ('png', 'PNG'),
        ('jpg', 'JPG'),
        ('svg', 'SVG'),
        ('json', 'JSON'),
        ('csv', 'CSV'),
    ]
    
    EXPORT_STATUS = [
        ('pending', 'در انتظار'),
        ('processing', 'در حال پردازش'),
        ('completed', 'تکمیل شده'),
        ('failed', 'ناموفق'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name='کاربر')
    result = models.ForeignKey(
        'quiz.PersonalityResult', 
        on_delete=models.CASCADE, 
        verbose_name='نتیجه'
    )
    
    export_format = models.CharField('فرمت صادرات', max_length=10, choices=EXPORT_FORMATS)
    template = models.ForeignKey(
        ResultTemplate, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True,
        verbose_name='قالب'
    )
    
    # تنظیمات صادرات
    export_settings = models.JSONField('تنظیمات صادرات', default=dict)
    file_size = models.PositiveIntegerField('حجم فایل', null=True, blank=True)
    file_path = models.CharField('مسیر فایل', max_length=500, blank=True)
    
    status = models.CharField('وضعیت', max_length=20, choices=EXPORT_STATUS, default='pending')
    error_message = models.TextField('پیام خطا', blank=True)
    
    # آمار
    download_count = models.PositiveIntegerField('تعداد دانلود', default=0)
    last_downloaded = models.DateTimeField('آخرین دانلود', null=True, blank=True)
    
    created_at = models.DateTimeField('تاریخ ایجاد', auto_now_add=True)
    expires_at = models.DateTimeField('تاریخ انقضا', null=True, blank=True)
    
    class Meta:
        verbose_name = 'صادرات نتیجه'
        verbose_name_plural = 'صادرات نتایج'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"صادرات {self.get_export_format_display()} - {self.user.username}"
    
    def is_expired(self):
        """بررسی انقضای فایل"""
        if self.expires_at:
            return timezone.now() > self.expires_at
        return False


class ResultComparison(models.Model):
    """مقایسه نتایج"""
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name='کاربر')
    primary_result = models.ForeignKey(
        'quiz.PersonalityResult',
        on_delete=models.CASCADE,
        related_name='primary_comparisons',
        verbose_name='نتیجه اصلی'
    )
    secondary_result = models.ForeignKey(
        'quiz.PersonalityResult',
        on_delete=models.CASCADE,
        related_name='secondary_comparisons',
        verbose_name='نتیجه مقایسه'
    )
    
    # نتایج مقایسه
    similarity_score = models.FloatField(
        'امتیاز شباهت',
        validators=[MinValueValidator(0), MaxValueValidator(100)]
    )
    trait_differences = models.JSONField('تفاوت‌های ویژگی', default=dict)
    compatibility_analysis = models.JSONField('تحلیل سازگاری', default=dict)
    
    # تحلیل تفصیلی
    strengths_comparison = models.TextField('مقایسه نقاط قوت', blank=True)
    weaknesses_comparison = models.TextField('مقایسه نقاط ضعف', blank=True)
    career_compatibility = models.TextField('سازگاری شغلی', blank=True)
    relationship_insights = models.TextField('بینش‌های رابطه', blank=True)
    
    notes = models.TextField('یادداشت‌ها', blank=True)
    is_favorite = models.BooleanField('مورد علاقه', default=False)
    
    created_at = models.DateTimeField('تاریخ ایجاد', auto_now_add=True)
    
    class Meta:
        verbose_name = 'مقایسه نتیجه'
        verbose_name_plural = 'مقایسه نتایج'
        ordering = ['-created_at']
        unique_together = ['user', 'primary_result', 'secondary_result']
    
    def __str__(self):
        return f"مقایسه {self.primary_result.personality_type.type_code} با {self.secondary_result.personality_type.type_code}"


class ResultInsight(models.Model):
    """بینش‌های نتایج"""
    
    INSIGHT_TYPES = [
        ('strength', 'نقطه قوت'),
        ('weakness', 'نقطه ضعف'),
        ('opportunity', 'فرصت'),
        ('threat', 'تهدید'),
        ('recommendation', 'توصیه'),
        ('warning', 'هشدار'),
    ]
    
    result = models.ForeignKey(
        'quiz.PersonalityResult',
        on_delete=models.CASCADE,
        related_name='insights',
        verbose_name='نتیجه'
    )
    
    insight_type = models.CharField('نوع بینش', max_length=20, choices=INSIGHT_TYPES)
    title = models.CharField('عنوان', max_length=200)
    description = models.TextField('توضیحات')
    
    # اولویت و امتیاز
    priority = models.IntegerField(
        'اولویت',
        validators=[MinValueValidator(1), MaxValueValidator(10)],
        default=5
    )
    confidence_score = models.FloatField(
        'امتیاز اطمینان',
        validators=[MinValueValidator(0), MaxValueValidator(1)],
        default=0.5
    )
    
    # منابع و مراجع
    sources = models.JSONField('منابع', default=list)
    related_traits = models.JSONField('ویژگی‌های مرتبط', default=list)
    
    # تعامل کاربر
    is_helpful = models.BooleanField('مفید', null=True, blank=True)
    user_feedback = models.TextField('بازخورد کاربر', blank=True)
    
    created_at = models.DateTimeField('تاریخ ایجاد', auto_now_add=True)
    
    class Meta:
        verbose_name = 'بینش نتیجه'
        verbose_name_plural = 'بینش‌های نتایج'
        ordering = ['-priority', '-confidence_score']
    
    def __str__(self):
        return f"{self.get_insight_type_display()}: {self.title}"


class ResultFeedback(models.Model):
    """بازخورد نتایج"""
    
    FEEDBACK_TYPES = [
        ('accuracy', 'دقت'),
        ('usefulness', 'مفید بودن'),
        ('clarity', 'وضوح'),
        ('completeness', 'کامل بودن'),
        ('design', 'طراحی'),
        ('general', 'عمومی'),
    ]
    
    RATING_CHOICES = [
        (1, 'خیلی بد'),
        (2, 'بد'),
        (3, 'متوسط'),
        (4, 'خوب'),
        (5, 'عالی'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name='کاربر')
    result = models.ForeignKey(
        'quiz.PersonalityResult',
        on_delete=models.CASCADE,
        related_name='feedbacks',
        verbose_name='نتیجه'
    )
    
    feedback_type = models.CharField('نوع بازخورد', max_length=20, choices=FEEDBACK_TYPES)
    rating = models.IntegerField('امتیاز', choices=RATING_CHOICES)
    comment = models.TextField('نظر', blank=True)
    
    # جزئیات بازخورد
    specific_feedback = models.JSONField('بازخورد تفصیلی', default=dict)
    suggestions = models.TextField('پیشنهادات', blank=True)
    
    # اطلاعات تکمیلی
    user_agent = models.CharField('User Agent', max_length=500, blank=True)
    ip_address = models.GenericIPAddressField('آدرس IP', null=True, blank=True)
    
    is_anonymous = models.BooleanField('ناشناس', default=False)
    is_verified = models.BooleanField('تأیید شده', default=False)
    
    created_at = models.DateTimeField('تاریخ ایجاد', auto_now_add=True)
    
    class Meta:
        verbose_name = 'بازخورد نتیجه'
        verbose_name_plural = 'بازخوردهای نتایج'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"بازخورد {self.get_feedback_type_display()} - امتیاز {self.rating}"


class ResultAnalytics(models.Model):
    """آنالیتیکس نتایج"""
    
    result = models.OneToOneField(
        'quiz.PersonalityResult',
        on_delete=models.CASCADE,
        related_name='analytics',
        verbose_name='نتیجه'
    )
    
    # آمار بازدید
    view_count = models.PositiveIntegerField('تعداد بازدید', default=0)
    unique_views = models.PositiveIntegerField('بازدید منحصر به فرد', default=0)
    share_count = models.PositiveIntegerField('تعداد اشتراک', default=0)
    download_count = models.PositiveIntegerField('تعداد دانلود', default=0)
    
    # آمار تعامل
    like_count = models.PositiveIntegerField('تعداد لایک', default=0)
    comment_count = models.PositiveIntegerField('تعداد نظر', default=0)
    bookmark_count = models.PositiveIntegerField('تعداد نشان', default=0)
    
    # آمار زمانی
    average_view_duration = models.DurationField('متوسط مدت بازدید', null=True, blank=True)
    bounce_rate = models.FloatField('نرخ پرش', default=0)
    
    # آمار جغرافیایی
    country_stats = models.JSONField('آمار کشوری', default=dict)
    city_stats = models.JSONField('آمار شهری', default=dict)
    
    # آمار دستگاه
    device_stats = models.JSONField('آمار دستگاه', default=dict)
    browser_stats = models.JSONField('آمار مرورگر', default=dict)
    
    # آمار منابع ترافیک
    referrer_stats = models.JSONField('آمار منابع', default=dict)
    social_media_stats = models.JSONField('آمار شبکه‌های اجتماعی', default=dict)
    
    last_updated = models.DateTimeField('آخرین به‌روزرسانی', auto_now=True)
    
    class Meta:
        verbose_name = 'آنالیتیکس نتیجه'
        verbose_name_plural = 'آنالیتیکس نتایج'
    
    def __str__(self):
        return f"آنالیتیکس {self.result.personality_type.type_code}"
    
    def get_engagement_rate(self):
        """محاسبه نرخ تعامل"""
        if self.view_count == 0:
            return 0
        
        total_engagement = (
            self.like_count + 
            self.comment_count + 
            self.share_count + 
            self.bookmark_count
        )
        
        return (total_engagement / self.view_count) * 100
