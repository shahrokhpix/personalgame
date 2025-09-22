from django.db import models
from django.contrib.auth import get_user_model
from django.core.validators import MinValueValidator, MaxValueValidator
import uuid
import json

User = get_user_model()

class PersonalityTrait(models.Model):
    """مدل ویژگی‌های شخصیتی MBTI"""
    TRAIT_TYPES = [
        ('E', 'Extraversion - برون‌گرایی'),
        ('I', 'Introversion - درون‌گرایی'),
        ('S', 'Sensing - حسی'),
        ('N', 'Intuition - شهودی'),
        ('T', 'Thinking - تفکری'),
        ('F', 'Feeling - احساسی'),
        ('J', 'Judging - قضاوتی'),
        ('P', 'Perceiving - ادراکی'),
    ]
    
    trait_code = models.CharField(max_length=1, choices=TRAIT_TYPES, unique=True)
    trait_name_fa = models.CharField(max_length=100, verbose_name='نام فارسی')
    trait_name_en = models.CharField(max_length=100, verbose_name='نام انگلیسی')
    description = models.TextField(verbose_name='توضیحات')
    
    class Meta:
        verbose_name = 'ویژگی شخصیتی'
        verbose_name_plural = 'ویژگی‌های شخصیتی'
    
    def __str__(self):
        return f"{self.trait_code} - {self.trait_name_fa}"

class PersonalityType(models.Model):
    """مدل تیپ‌های شخصیتی MBTI"""
    type_code = models.CharField(max_length=4, unique=True, verbose_name='کد تیپ')
    type_name = models.CharField(max_length=100, verbose_name='نام تیپ')
    description = models.TextField(verbose_name='توضیحات کامل')
    strengths = models.TextField(verbose_name='نقاط قوت')
    weaknesses = models.TextField(verbose_name='نقاط ضعف')
    career_suggestions = models.TextField(verbose_name='پیشنهادات شغلی')
    famous_people = models.TextField(verbose_name='افراد مشهور', blank=True)
    color_code = models.CharField(max_length=7, default='#3498db', verbose_name='کد رنگ')
    
    class Meta:
        verbose_name = 'تیپ شخصیتی'
        verbose_name_plural = 'تیپ‌های شخصیتی'
    
    def __str__(self):
        return f"{self.type_code} - {self.type_name}"

class Question(models.Model):
    """مدل سوالات آزمون شخصیت‌شناسی"""
    DIFFICULTY_LEVELS = [
        ('easy', 'آسان'),
        ('medium', 'متوسط'),
        ('hard', 'سخت'),
    ]
    
    CATEGORIES = [
        ('social', 'اجتماعی'),
        ('decision', 'تصمیم‌گیری'),
        ('information', 'پردازش اطلاعات'),
        ('lifestyle', 'سبک زندگی'),
        ('communication', 'ارتباطات'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    question_text = models.TextField(verbose_name='متن سوال')
    category = models.CharField(max_length=20, choices=CATEGORIES, verbose_name='دسته‌بندی')
    difficulty = models.CharField(max_length=10, choices=DIFFICULTY_LEVELS, default='medium', verbose_name='سطح دشواری')
    time_limit = models.IntegerField(default=30, verbose_name='محدودیت زمانی (ثانیه)')
    is_active = models.BooleanField(default=True, verbose_name='فعال')
    order_priority = models.IntegerField(default=0, verbose_name='اولویت نمایش')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'سوال'
        verbose_name_plural = 'سوالات'
        ordering = ['order_priority', 'created_at']
    
    def __str__(self):
        return f"سوال {self.category}: {self.question_text[:50]}..."

class Answer(models.Model):
    """مدل گزینه‌های پاسخ"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    question = models.ForeignKey(Question, on_delete=models.CASCADE, related_name='answers')
    answer_text = models.TextField(verbose_name='متن پاسخ')
    trait_scores = models.JSONField(default=dict, verbose_name='امتیازات ویژگی‌ها')
    order = models.IntegerField(default=0, verbose_name='ترتیب نمایش')
    
    class Meta:
        verbose_name = 'پاسخ'
        verbose_name_plural = 'پاسخ‌ها'
        ordering = ['order']
    
    def __str__(self):
        return f"پاسخ {self.question.category}: {self.answer_text[:30]}..."

class QuizSession(models.Model):
    """مدل جلسه آزمون"""
    STATUS_CHOICES = [
        ('started', 'شروع شده'),
        ('in_progress', 'در حال انجام'),
        ('completed', 'تکمیل شده'),
        ('abandoned', 'رها شده'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='quiz_sessions')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='started')
    questions = models.JSONField(default=list, verbose_name='ترتیب سوالات')
    current_question_index = models.IntegerField(default=0)
    start_time = models.DateTimeField(auto_now_add=True)
    end_time = models.DateTimeField(null=True, blank=True)
    total_time_spent = models.IntegerField(default=0, verbose_name='زمان صرف شده (ثانیه)')
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True)
    
    class Meta:
        verbose_name = 'جلسه آزمون'
        verbose_name_plural = 'جلسات آزمون'
        ordering = ['-start_time']
    
    def __str__(self):
        return f"جلسه {self.user.username} - {self.start_time.strftime('%Y/%m/%d %H:%M')}"

class UserAnswer(models.Model):
    """مدل پاسخ‌های کاربران"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    session = models.ForeignKey(QuizSession, on_delete=models.CASCADE, related_name='user_answers')
    question = models.ForeignKey(Question, on_delete=models.CASCADE)
    answer = models.ForeignKey(Answer, on_delete=models.CASCADE)
    response_time = models.IntegerField(verbose_name='زمان پاسخ (ثانیه)')
    answered_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = 'پاسخ کاربر'
        verbose_name_plural = 'پاسخ‌های کاربران'
        unique_together = ['session', 'question']
    
    def __str__(self):
        return f"پاسخ {self.session.user.username} به سوال {self.question.category}"

class PersonalityResult(models.Model):
    """مدل نتایج آزمون شخصیت‌شناسی"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='personality_results')
    session = models.OneToOneField(QuizSession, on_delete=models.CASCADE, related_name='result')
    personality_type = models.ForeignKey(PersonalityType, on_delete=models.CASCADE)
    
    # امتیازات تفصیلی
    extraversion_score = models.FloatField(validators=[MinValueValidator(0), MaxValueValidator(100)])
    introversion_score = models.FloatField(validators=[MinValueValidator(0), MaxValueValidator(100)])
    sensing_score = models.FloatField(validators=[MinValueValidator(0), MaxValueValidator(100)])
    intuition_score = models.FloatField(validators=[MinValueValidator(0), MaxValueValidator(100)])
    thinking_score = models.FloatField(validators=[MinValueValidator(0), MaxValueValidator(100)])
    feeling_score = models.FloatField(validators=[MinValueValidator(0), MaxValueValidator(100)])
    judging_score = models.FloatField(validators=[MinValueValidator(0), MaxValueValidator(100)])
    perceiving_score = models.FloatField(validators=[MinValueValidator(0), MaxValueValidator(100)])
    
    # درصد اطمینان
    confidence_percentage = models.FloatField(validators=[MinValueValidator(0), MaxValueValidator(100)])
    
    # تحلیل تفصیلی
    detailed_analysis = models.JSONField(default=dict, verbose_name='تحلیل تفصیلی')
    
    # اطلاعات اشتراک‌گذاری
    is_public = models.BooleanField(default=False, verbose_name='عمومی')
    share_code = models.CharField(max_length=20, unique=True, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'نتیجه آزمون'
        verbose_name_plural = 'نتایج آزمون'
        ordering = ['-created_at']
    
    def save(self, *args, **kwargs):
        if not self.share_code:
            self.share_code = str(uuid.uuid4())[:8].upper()
        super().save(*args, **kwargs)
    
    def __str__(self):
        return f"نتیجه {self.user.username}: {self.personality_type.type_code}"

class ResultShare(models.Model):
    """مدل اشتراک‌گذاری نتایج"""
    PLATFORM_CHOICES = [
        ('instagram', 'اینستاگرام'),
        ('telegram', 'تلگرام'),
        ('whatsapp', 'واتساپ'),
        ('twitter', 'توییتر'),
        ('facebook', 'فیسبوک'),
        ('link', 'لینک مستقیم'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    result = models.ForeignKey(PersonalityResult, on_delete=models.CASCADE, related_name='shares')
    platform = models.CharField(max_length=20, choices=PLATFORM_CHOICES)
    shared_at = models.DateTimeField(auto_now_add=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    
    class Meta:
        verbose_name = 'اشتراک‌گذاری'
        verbose_name_plural = 'اشتراک‌گذاری‌ها'
        ordering = ['-shared_at']
    
    def __str__(self):
        return f"اشتراک {self.result.user.username} در {self.platform}"
