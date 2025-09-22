"""
سریالایزرهای سیستم نتایج
"""

from rest_framework import serializers
from django.contrib.auth import get_user_model
from .models import (
    ResultTemplate, ResultVisualization, ResultExport, 
    ResultComparison, ResultInsight, ResultFeedback, ResultAnalytics
)
from quiz.models import PersonalityResult

User = get_user_model()


class ResultTemplateSerializer(serializers.ModelSerializer):
    """سریالایزر قالب‌های نتایج"""
    
    template_type_display = serializers.CharField(source='get_template_type_display', read_only=True)
    
    class Meta:
        model = ResultTemplate
        fields = [
            'id', 'name', 'template_type', 'template_type_display', 'description',
            'layout_config', 'color_scheme', 'font_settings',
            'show_personality_type', 'show_trait_scores', 'show_strengths',
            'show_weaknesses', 'show_career_suggestions', 'show_famous_people',
            'show_compatibility', 'is_active', 'is_premium',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['created_at', 'updated_at']
    
    def validate_layout_config(self, value):
        """اعتبارسنجی تنظیمات چیدمان"""
        if not isinstance(value, dict):
            raise serializers.ValidationError("تنظیمات چیدمان باید از نوع دیکشنری باشد")
        return value


class ResultVisualizationSerializer(serializers.ModelSerializer):
    """سریالایزر تجسم نتایج"""
    
    chart_type_display = serializers.CharField(source='get_chart_type_display', read_only=True)
    
    class Meta:
        model = ResultVisualization
        fields = [
            'id', 'name', 'chart_type', 'chart_type_display', 'description',
            'chart_config', 'animation_config', 'interaction_config',
            'color_palette', 'gradient_colors', 'is_active', 'is_interactive',
            'created_at'
        ]
        read_only_fields = ['created_at']
    
    def validate_color_palette(self, value):
        """اعتبارسنجی پالت رنگی"""
        if not isinstance(value, list):
            raise serializers.ValidationError("پالت رنگی باید از نوع لیست باشد")
        
        for color in value:
            if not isinstance(color, str) or not color.startswith('#'):
                raise serializers.ValidationError("رنگ‌ها باید در فرمت هگز باشند")
        
        return value


class ResultExportSerializer(serializers.ModelSerializer):
    """سریالایزر صادرات نتایج"""
    
    export_format_display = serializers.CharField(source='get_export_format_display', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    is_expired = serializers.BooleanField(read_only=True)
    file_size_mb = serializers.SerializerMethodField()
    
    class Meta:
        model = ResultExport
        fields = [
            'id', 'export_format', 'export_format_display', 'template',
            'export_settings', 'file_size', 'file_size_mb', 'file_path',
            'status', 'status_display', 'error_message', 'download_count',
            'last_downloaded', 'created_at', 'expires_at', 'is_expired'
        ]
        read_only_fields = [
            'file_size', 'file_path', 'status', 'error_message',
            'download_count', 'last_downloaded', 'created_at', 'expires_at'
        ]
    
    def get_file_size_mb(self, obj):
        """تبدیل حجم فایل به مگابایت"""
        if obj.file_size:
            return round(obj.file_size / (1024 * 1024), 2)
        return None


class ResultComparisonSerializer(serializers.ModelSerializer):
    """سریالایزر مقایسه نتایج"""
    
    primary_result_type = serializers.CharField(
        source='primary_result.personality_type.type_code', 
        read_only=True
    )
    secondary_result_type = serializers.CharField(
        source='secondary_result.personality_type.type_code', 
        read_only=True
    )
    
    class Meta:
        model = ResultComparison
        fields = [
            'id', 'primary_result', 'secondary_result',
            'primary_result_type', 'secondary_result_type',
            'similarity_score', 'trait_differences', 'compatibility_analysis',
            'strengths_comparison', 'weaknesses_comparison',
            'career_compatibility', 'relationship_insights',
            'notes', 'is_favorite', 'created_at'
        ]
        read_only_fields = ['created_at']
    
    def validate(self, data):
        """اعتبارسنجی کلی"""
        if data['primary_result'] == data['secondary_result']:
            raise serializers.ValidationError("نمی‌توان نتیجه را با خودش مقایسه کرد")
        
        return data
    
    def validate_similarity_score(self, value):
        """اعتبارسنجی امتیاز شباهت"""
        if not 0 <= value <= 100:
            raise serializers.ValidationError("امتیاز شباهت باید بین 0 تا 100 باشد")
        return value


class ResultInsightSerializer(serializers.ModelSerializer):
    """سریالایزر بینش‌های نتایج"""
    
    insight_type_display = serializers.CharField(source='get_insight_type_display', read_only=True)
    
    class Meta:
        model = ResultInsight
        fields = [
            'id', 'insight_type', 'insight_type_display', 'title', 'description',
            'priority', 'confidence_score', 'sources', 'related_traits',
            'is_helpful', 'user_feedback', 'created_at'
        ]
        read_only_fields = ['created_at']
    
    def validate_priority(self, value):
        """اعتبارسنجی اولویت"""
        if not 1 <= value <= 10:
            raise serializers.ValidationError("اولویت باید بین 1 تا 10 باشد")
        return value
    
    def validate_confidence_score(self, value):
        """اعتبارسنجی امتیاز اطمینان"""
        if not 0 <= value <= 1:
            raise serializers.ValidationError("امتیاز اطمینان باید بین 0 تا 1 باشد")
        return value


class ResultFeedbackSerializer(serializers.ModelSerializer):
    """سریالایزر بازخورد نتایج"""
    
    feedback_type_display = serializers.CharField(source='get_feedback_type_display', read_only=True)
    rating_display = serializers.CharField(source='get_rating_display', read_only=True)
    
    class Meta:
        model = ResultFeedback
        fields = [
            'id', 'feedback_type', 'feedback_type_display', 'rating', 'rating_display',
            'comment', 'specific_feedback', 'suggestions', 'is_anonymous',
            'is_verified', 'created_at'
        ]
        read_only_fields = ['user_agent', 'ip_address', 'is_verified', 'created_at']
    
    def validate_rating(self, value):
        """اعتبارسنجی امتیاز"""
        if value not in [1, 2, 3, 4, 5]:
            raise serializers.ValidationError("امتیاز باید بین 1 تا 5 باشد")
        return value


class ResultAnalyticsSerializer(serializers.ModelSerializer):
    """سریالایزر آنالیتیکس نتایج"""
    
    engagement_rate = serializers.SerializerMethodField()
    total_interactions = serializers.SerializerMethodField()
    
    class Meta:
        model = ResultAnalytics
        fields = [
            'id', 'view_count', 'unique_views', 'share_count', 'download_count',
            'like_count', 'comment_count', 'bookmark_count', 'engagement_rate',
            'total_interactions', 'average_view_duration', 'bounce_rate',
            'country_stats', 'city_stats', 'device_stats', 'browser_stats',
            'referrer_stats', 'social_media_stats', 'last_updated'
        ]
        read_only_fields = ['last_updated']
    
    def get_engagement_rate(self, obj):
        """محاسبه نرخ تعامل"""
        return obj.get_engagement_rate()
    
    def get_total_interactions(self, obj):
        """محاسبه کل تعاملات"""
        return (
            obj.like_count + 
            obj.comment_count + 
            obj.share_count + 
            obj.bookmark_count
        )


class PersonalityResultDetailSerializer(serializers.ModelSerializer):
    """سریالایزر تفصیلی نتایج شخصیت"""
    
    personality_type_name = serializers.CharField(
        source='personality_type.name', 
        read_only=True
    )
    personality_type_code = serializers.CharField(
        source='personality_type.type_code', 
        read_only=True
    )
    insights = ResultInsightSerializer(many=True, read_only=True)
    feedbacks = ResultFeedbackSerializer(many=True, read_only=True)
    analytics = ResultAnalyticsSerializer(read_only=True)
    
    class Meta:
        model = PersonalityResult
        fields = [
            'id', 'personality_type', 'personality_type_name', 'personality_type_code',
            'trait_scores', 'detailed_analysis', 'strengths', 'weaknesses',
            'career_suggestions', 'famous_people', 'compatibility_info',
            'confidence_score', 'is_public', 'insights', 'feedbacks', 'analytics',
            'created_at'
        ]
        read_only_fields = ['created_at']


class ResultShareSerializer(serializers.Serializer):
    """سریالایزر اشتراک‌گذاری نتایج"""
    
    SHARE_PLATFORMS = [
        ('telegram', 'تلگرام'),
        ('whatsapp', 'واتساپ'),
        ('instagram', 'اینستاگرام'),
        ('twitter', 'توییتر'),
        ('facebook', 'فیسبوک'),
        ('linkedin', 'لینکدین'),
        ('email', 'ایمیل'),
        ('sms', 'پیامک'),
    ]
    
    platform = serializers.ChoiceField(choices=SHARE_PLATFORMS)
    message = serializers.CharField(max_length=500, required=False)
    include_image = serializers.BooleanField(default=True)
    template_id = serializers.IntegerField(required=False)
    
    def validate_template_id(self, value):
        """اعتبارسنجی شناسه قالب"""
        if value and not ResultTemplate.objects.filter(id=value, is_active=True).exists():
            raise serializers.ValidationError("قالب انتخاب شده معتبر نیست")
        return value


class ResultStatisticsSerializer(serializers.Serializer):
    """سریالایزر آمار نتایج"""
    
    total_results = serializers.IntegerField(read_only=True)
    personality_type_distribution = serializers.DictField(read_only=True)
    average_trait_scores = serializers.DictField(read_only=True)
    completion_rate = serializers.FloatField(read_only=True)
    popular_career_suggestions = serializers.ListField(read_only=True)
    user_satisfaction = serializers.FloatField(read_only=True)
    
    # آمار زمانی
    daily_results = serializers.DictField(read_only=True)
    weekly_results = serializers.DictField(read_only=True)
    monthly_results = serializers.DictField(read_only=True)
    
    # آمار جغرافیایی
    country_distribution = serializers.DictField(read_only=True)
    city_distribution = serializers.DictField(read_only=True)
    
    # آمار دستگاه
    device_distribution = serializers.DictField(read_only=True)
    browser_distribution = serializers.DictField(read_only=True)