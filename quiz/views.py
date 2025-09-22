"""
ویوهای سیستم آزمون شخصیت‌شناسی
"""

from django.shortcuts import render, get_object_or_404, redirect
from django.http import JsonResponse, HttpResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.contrib.auth.decorators import login_required
from django.utils.decorators import method_decorator
from django.views import View
from django.core.paginator import Paginator
from django.db.models import Q, Count, Avg
from django.utils import timezone
from django.contrib import messages
import json
import random
from datetime import datetime, timedelta

from .models import Question, QuizSession, Answer, PersonalityResult, PersonalityType, UserAnswer
from .algorithms import calculate_personality_scores, generate_recommendations
from results.models import ResultTemplate


# Pagination class removed since we're not using DRF anymore


# API Views for Quiz System

@csrf_exempt
@require_http_methods(["POST"])
def start_quiz_api(request):
    """شروع آزمون جدید - API"""
    try:
        data = json.loads(request.body)
        quiz_type = data.get('quiz_type', 'mbti')
        
        # ایجاد جلسه آزمون جدید
        session = QuizSession.objects.create(
            user=request.user if request.user.is_authenticated else None,
            quiz_type=quiz_type,
            started_at=timezone.now()
        )
        
        # انتخاب سوالات تصادفی
        questions = Question.objects.filter(
            quiz_type=quiz_type,
            is_active=True
        ).order_by('?')[:20]  # 20 سوال تصادفی
        
        questions_data = []
        for i, question in enumerate(questions):
            questions_data.append({
                'id': question.id,
                'text': question.text,
                'order': i + 1,
                'options': [
                    {'value': 1, 'text': question.option_1},
                    {'value': 2, 'text': question.option_2},
                    {'value': 3, 'text': question.option_3},
                    {'value': 4, 'text': question.option_4},
                ]
            })
        
        return JsonResponse({
            'success': True,
            'session_id': session.id,
            'questions': questions_data,
            'total_questions': len(questions_data)
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': f'خطا در شروع آزمون: {str(e)}'
        }, status=400)


@csrf_exempt
@require_http_methods(["POST"])
def submit_answer_api(request):
    """ثبت پاسخ سوال - API"""
    try:
        data = json.loads(request.body)
        session_id = data.get('session_id')
        question_id = data.get('question_id')
        answer_value = data.get('answer')
        
        session = get_object_or_404(QuizSession, id=session_id)
        question = get_object_or_404(Question, id=question_id)
        
        # ثبت پاسخ
        answer, created = Answer.objects.get_or_create(
            session=session,
            question=question,
            defaults={'answer_value': answer_value}
        )
        
        if not created:
            answer.answer_value = answer_value
            answer.save()
        
        # بررسی تکمیل آزمون
        total_answers = Answer.objects.filter(session=session).count()
        is_completed = total_answers >= 20  # فرض بر این که 20 سوال داریم
        
        if is_completed:
            session.completed_at = timezone.now()
            session.save()
            
            # محاسبه نتایج
            scores = calculate_personality_scores(session)
            
            # ایجاد نتیجه شخصیت
            result = PersonalityResult.objects.create(
                session=session,
                user=session.user,
                personality_type=scores.get('type', 'UNKNOWN'),
                scores=scores,
                completed_at=timezone.now()
            )
            
            return JsonResponse({
                'success': True,
                'completed': True,
                'result_id': result.id,
                'redirect_url': f'/quiz/results/{result.id}/'
            })
        
        return JsonResponse({
            'success': True,
            'completed': False,
            'progress': (total_answers / 20) * 100
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': f'خطا در ثبت پاسخ: {str(e)}'
        }, status=400)


@csrf_exempt
@require_http_methods(["GET"])
def quiz_question_api(request, question_id):
    """دریافت سوال خاص - API"""
    try:
        question = get_object_or_404(Question, id=question_id, is_active=True)
        
        question_data = {
            'id': question.id,
            'text': question.text,
            'options': [
                {'value': 1, 'text': question.option_1},
                {'value': 2, 'text': question.option_2},
                {'value': 3, 'text': question.option_3},
                {'value': 4, 'text': question.option_4},
            ],
            'quiz_type': question.quiz_type,
            'dimension': question.dimension
        }
        
        return JsonResponse({
            'success': True,
            'question': question_data
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': f'خطا در دریافت سوال: {str(e)}'
        }, status=400)


def quiz_result_api(request, result_id):
    """نمایش نتایج آزمون - API"""
    try:
        result = get_object_or_404(PersonalityResult, id=result_id)
        
        # تولید توصیه‌ها
        recommendations = generate_recommendations(result.personality_type)
        
        # آمار کلی
        total_users = PersonalityResult.objects.count()
        same_type_count = PersonalityResult.objects.filter(
            personality_type=result.personality_type
        ).count()
        
        percentage = (same_type_count / total_users * 100) if total_users > 0 else 0
        
        data = {
            'id': result.id,
            'personality_type': result.personality_type,
            'scores': result.scores,
            'completed_at': result.completed_at.isoformat(),
            'recommendations': recommendations,
            'statistics': {
                'percentage': round(percentage, 1),
                'total_users': total_users,
                'same_type_count': same_type_count
            }
        }
        
        return JsonResponse({
            'success': True,
            'result': data
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': f'خطا در دریافت نتایج: {str(e)}'
        }, status=400)


@csrf_exempt
@require_http_methods(["POST"])
def share_result_api(request, result_id):
    """اشتراک‌گذاری نتایج - API"""
    try:
        result = get_object_or_404(PersonalityResult, id=result_id)
        data = json.loads(request.body)
        platform = data.get('platform', 'general')
        
        # ایجاد لینک اشتراک‌گذاری
        share_url = f"{request.build_absolute_uri('/')[:-1]}/quiz/shared/{result.id}/"
        
        # متن اشتراک‌گذاری
        share_text = f"من در آزمون شخصیت‌شناسی نوع {result.personality_type} هستم! شما هم آزمون دهید:"
        
        share_data = {
            'url': share_url,
            'text': share_text,
            'platform': platform
        }
        
        # URLs مختلف برای پلتفرم‌های مختلف
        if platform == 'telegram':
            share_data['telegram_url'] = f"https://t.me/share/url?url={share_url}&text={share_text}"
        elif platform == 'whatsapp':
            share_data['whatsapp_url'] = f"https://wa.me/?text={share_text} {share_url}"
        elif platform == 'twitter':
            share_data['twitter_url'] = f"https://twitter.com/intent/tweet?text={share_text}&url={share_url}"
        
        return JsonResponse({
            'success': True,
            'share_data': share_data
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': f'خطا در اشتراک‌گذاری: {str(e)}'
        }, status=400)


def quiz_statistics_api(request):
    """آمار کلی آزمون‌ها - API"""
    try:
        # آمار کلی
        total_sessions = QuizSession.objects.count()
        completed_sessions = QuizSession.objects.filter(completed_at__isnull=False).count()
        total_results = PersonalityResult.objects.count()
        
        # آمار انواع شخصیت
        personality_stats = PersonalityResult.objects.values('personality_type').annotate(
            count=Count('id')
        ).order_by('-count')
        
        # آمار روزانه (7 روز گذشته)
        week_ago = timezone.now() - timedelta(days=7)
        daily_stats = []
        
        for i in range(7):
            date = week_ago + timedelta(days=i)
            day_count = PersonalityResult.objects.filter(
                completed_at__date=date.date()
            ).count()
            daily_stats.append({
                'date': date.strftime('%Y-%m-%d'),
                'count': day_count
            })
        
        return JsonResponse({
            'success': True,
            'statistics': {
                'total_sessions': total_sessions,
                'completed_sessions': completed_sessions,
                'completion_rate': (completed_sessions / total_sessions * 100) if total_sessions > 0 else 0,
                'total_results': total_results,
                'personality_distribution': list(personality_stats),
                'daily_stats': daily_stats
            }
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': f'خطا در دریافت آمار: {str(e)}'
        }, status=400)


# Web Views for Quiz System

def home_view(request):
    """صفحه اصلی"""
    # آمار کلی برای نمایش
    total_users = PersonalityResult.objects.count()
    personality_types = PersonalityResult.objects.values('personality_type').annotate(
        count=Count('id')
    ).order_by('-count')[:4]  # 4 نوع پرطرفدار
    
    context = {
        'total_users': total_users,
        'popular_types': personality_types,
    }
    return render(request, 'home.html', context)


def start_quiz_view(request):
    """صفحه شروع آزمون"""
    if request.method == 'POST':
        quiz_type = request.POST.get('quiz_type', 'mbti')
        
        # ایجاد جلسه آزمون
        session = QuizSession.objects.create(
            user=request.user if request.user.is_authenticated else None,
            quiz_type=quiz_type,
            started_at=timezone.now()
        )
        
        return redirect('quiz:question', session_id=session.id, question_number=1)
    
    return render(request, 'quiz/start.html')


def quiz_question_view(request, session_id, question_number):
    """صفحه سوال آزمون"""
    session = get_object_or_404(QuizSession, id=session_id)
    
    # دریافت سوالات
    questions = Question.objects.filter(
        quiz_type=session.quiz_type,
        is_active=True
    ).order_by('id')[:20]
    
    if question_number > len(questions):
        return redirect('quiz:complete', session_id=session.id)
    
    current_question = questions[question_number - 1]
    
    # پردازش پاسخ
    if request.method == 'POST':
        answer_value = request.POST.get('answer')
        if answer_value:
            Answer.objects.update_or_create(
                session=session,
                question=current_question,
                defaults={'answer_value': int(answer_value)}
            )
        
        # رفتن به سوال بعدی
        if question_number < len(questions):
            return redirect('quiz:question', session_id=session.id, question_number=question_number + 1)
        else:
            return redirect('quiz:complete', session_id=session.id)
    
    # دریافت پاسخ قبلی (اگر وجود دارد)
    previous_answer = Answer.objects.filter(
        session=session,
        question=current_question
    ).first()
    
    context = {
        'session': session,
        'question': current_question,
        'question_number': question_number,
        'total_questions': len(questions),
        'progress': (question_number / len(questions)) * 100,
        'previous_answer': previous_answer.answer_value if previous_answer else None,
    }
    
    return render(request, 'quiz/question.html', context)


def complete_quiz_view(request, session_id):
    """تکمیل آزمون و محاسبه نتایج"""
    session = get_object_or_404(QuizSession, id=session_id)
    
    # بررسی تکمیل آزمون
    answers_count = Answer.objects.filter(session=session).count()
    if answers_count < 20:  # حداقل 20 سوال
        messages.error(request, 'لطفاً تمام سوالات را پاسخ دهید.')
        return redirect('quiz:question', session_id=session.id, question_number=answers_count + 1)
    
    # محاسبه نتایج
    session.completed_at = timezone.now()
    session.save()
    
    scores = calculate_personality_scores(session)
    
    # ایجاد یا به‌روزرسانی نتیجه
    result, created = PersonalityResult.objects.get_or_create(
        session=session,
        defaults={
            'user': session.user,
            'personality_type': scores.get('type', 'UNKNOWN'),
            'scores': scores,
            'completed_at': timezone.now()
        }
    )
    
    return redirect('quiz:result', result_id=result.id)


def quiz_result_view(request, result_id):
    """نمایش نتایج آزمون"""
    result = get_object_or_404(PersonalityResult, id=result_id)
    
    # تولید توصیه‌ها
    recommendations = generate_recommendations(result.personality_type)
    
    # آمار مقایسه‌ای
    total_users = PersonalityResult.objects.count()
    same_type_count = PersonalityResult.objects.filter(
        personality_type=result.personality_type
    ).count()
    
    percentage = (same_type_count / total_users * 100) if total_users > 0 else 0
    
    context = {
        'result': result,
        'recommendations': recommendations,
        'percentage': round(percentage, 1),
        'total_users': total_users,
    }
    
    return render(request, 'quiz/results.html', context)


def shared_result_view(request, result_id):
    """نمایش نتایج اشتراک‌گذاری شده"""
    result = get_object_or_404(PersonalityResult, id=result_id)
    
    context = {
        'result': result,
        'is_shared': True,
    }
    
    return render(request, 'quiz/shared_result.html', context)


@login_required
def dashboard_view(request):
    """داشبورد کاربر"""
    user_results = PersonalityResult.objects.filter(
        user=request.user
    ).order_by('-completed_at')
    
    # آمار کاربر
    total_tests = user_results.count()
    recent_result = user_results.first()
    
    context = {
        'user_results': user_results[:5],  # 5 نتیجه اخیر
        'total_tests': total_tests,
        'recent_result': recent_result,
    }
    
    return render(request, 'dashboard.html', context)
