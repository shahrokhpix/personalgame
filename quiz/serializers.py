from rest_framework import serializers
from .models import (
    PersonalityTrait, PersonalityType, Question, Answer, 
    QuizSession, UserAnswer, PersonalityResult, ResultShare
)
from django.contrib.auth import get_user_model
import random

User = get_user_model()

class PersonalityTraitSerializer(serializers.ModelSerializer):
    class Meta:
        model = PersonalityTrait
        fields = '__all__'

class PersonalityTypeSerializer(serializers.ModelSerializer):
    class Meta:
        model = PersonalityType
        fields = '__all__'

class AnswerSerializer(serializers.ModelSerializer):
    class Meta:
        model = Answer
        fields = ['id', 'answer_text', 'order']

class QuestionSerializer(serializers.ModelSerializer):
    answers = AnswerSerializer(many=True, read_only=True)
    
    class Meta:
        model = Question
        fields = [
            'id', 'question_text', 'category', 'difficulty', 
            'time_limit', 'answers'
        ]

class QuizSessionCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = QuizSession
        fields = ['user']
        
    def create(self, validated_data):
        # انتخاب تصادفی 10 سوال فعال
        active_questions = list(Question.objects.filter(is_active=True))
        if len(active_questions) < 10:
            raise serializers.ValidationError({
                'error': 'تعداد سوالات فعال کافی نیست. حداقل 10 سوال مورد نیاز است.'
            })
        
        selected_questions = random.sample(active_questions, 10)
        question_ids = [str(q.id) for q in selected_questions]
        
        session = QuizSession.objects.create(
            user=validated_data['user'],
            questions=question_ids,
            status='started'
        )
        
        return session

class QuizSessionSerializer(serializers.ModelSerializer):
    current_question = serializers.SerializerMethodField()
    progress_percentage = serializers.SerializerMethodField()
    
    class Meta:
        model = QuizSession
        fields = [
            'id', 'status', 'current_question_index', 'start_time',
            'current_question', 'progress_percentage', 'total_time_spent'
        ]
    
    def get_current_question(self, obj):
        if obj.current_question_index < len(obj.questions):
            question_id = obj.questions[obj.current_question_index]
            try:
                question = Question.objects.get(id=question_id)
                return QuestionSerializer(question).data
            except Question.DoesNotExist:
                return None
        return None
    
    def get_progress_percentage(self, obj):
        if len(obj.questions) == 0:
            return 0
        return (obj.current_question_index / len(obj.questions)) * 100

class UserAnswerSerializer(serializers.ModelSerializer):
    class Meta:
        model = UserAnswer
        fields = ['session', 'question', 'answer', 'response_time']
        
    def validate(self, data):
        session = data['session']
        question = data['question']
        
        # بررسی اینکه سوال جزو سوالات جلسه باشد
        if str(question.id) not in session.questions:
            raise serializers.ValidationError({
                'question': 'این سوال جزو سوالات این جلسه نیست.'
            })
        
        # بررسی اینکه کاربر قبلاً به این سوال پاسخ نداده باشد
        if UserAnswer.objects.filter(session=session, question=question).exists():
            raise serializers.ValidationError({
                'question': 'شما قبلاً به این سوال پاسخ داده‌اید.'
            })
        
        # بررسی اینکه پاسخ متعلق به همین سوال باشد
        if data['answer'].question != question:
            raise serializers.ValidationError({
                'answer': 'پاسخ انتخاب شده متعلق به این سوال نیست.'
            })
        
        return data

class PersonalityResultSerializer(serializers.ModelSerializer):
    personality_type = PersonalityTypeSerializer(read_only=True)
    user_name = serializers.CharField(source='user.get_full_name', read_only=True)
    
    class Meta:
        model = PersonalityResult
        fields = [
            'id', 'user_name', 'personality_type', 'extraversion_score',
            'introversion_score', 'sensing_score', 'intuition_score',
            'thinking_score', 'feeling_score', 'judging_score',
            'perceiving_score', 'confidence_percentage', 'detailed_analysis',
            'share_code', 'created_at'
        ]

class ResultShareSerializer(serializers.ModelSerializer):
    result_summary = serializers.SerializerMethodField()
    
    class Meta:
        model = ResultShare
        fields = ['id', 'platform', 'shared_at', 'result_summary']
    
    def get_result_summary(self, obj):
        return {
            'personality_type': obj.result.personality_type.type_code,
            'type_name': obj.result.personality_type.type_name,
            'confidence': obj.result.confidence_percentage
        }

class QuizAnalyticsSerializer(serializers.Serializer):
    """سریالایزر برای آمار و تحلیل آزمون‌ها"""
    total_sessions = serializers.IntegerField()
    completed_sessions = serializers.IntegerField()
    completion_rate = serializers.FloatField()
    average_time = serializers.FloatField()
    most_common_type = serializers.CharField()
    personality_distribution = serializers.DictField()
    
class QuestionAnalyticsSerializer(serializers.Serializer):
    """سریالایزر برای آمار سوالات"""
    question_id = serializers.UUIDField()
    question_text = serializers.CharField()
    total_answers = serializers.IntegerField()
    average_response_time = serializers.FloatField()
    answer_distribution = serializers.DictField()
    difficulty_rating = serializers.FloatField()

class PublicResultSerializer(serializers.ModelSerializer):
    """سریالایزر برای نمایش عمومی نتایج"""
    personality_type = PersonalityTypeSerializer(read_only=True)
    
    class Meta:
        model = PersonalityResult
        fields = [
            'personality_type', 'extraversion_score', 'introversion_score',
            'sensing_score', 'intuition_score', 'thinking_score',
            'feeling_score', 'judging_score', 'perceiving_score',
            'confidence_percentage', 'created_at'
        ]