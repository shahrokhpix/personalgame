# نمایش‌های سیستم نتایج
from django.shortcuts import render, get_object_or_404, redirect
from django.http import JsonResponse, HttpResponse
from django.contrib.auth.decorators import login_required
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.contrib import messages
from django.utils import timezone
from django.db.models import Count, Avg, Q
from django.core.paginator import Paginator
from datetime import timedelta
import json
import csv
from io import StringIO

from quiz.models import PersonalityResult, QuizSession
from .models import ResultTemplate, ResultVisualization, ResultFeedback, ResultAnalytics


# API Views

@csrf_exempt
@require_http_methods(["GET"])
def result_templates_api(request):
    """دریافت قالب‌های نتایج - API"""
    try:
        templates = ResultTemplate.objects.filter(is_active=True)
        
        data = []
        for template in templates:
            data.append({
                'id': template.id,
                'name': template.name,
                'description': template.description,
                'template_type': template.template_type,
                'config': template.config,
                'created_at': template.created_at.isoformat()
            })
        
        return JsonResponse({
            'success': True,
            'templates': data
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': f'خطا در دریافت قالب‌ها: {str(e)}'
        }, status=400)


@csrf_exempt
@require_http_methods(["GET"])
def result_visualizations_api(request, result_id):
    """دریافت تصاویر نتایج - API"""
    try:
        result = get_object_or_404(PersonalityResult, id=result_id)
        visualizations = ResultVisualization.objects.filter(result=result)
        
        data = []
        for viz in visualizations:
            data.append({
                'id': viz.id,
                'chart_type': viz.chart_type,
                'chart_data': viz.chart_data,
                'chart_config': viz.chart_config,
                'created_at': viz.created_at.isoformat()
            })
        
        return JsonResponse({
            'success': True,
            'visualizations': data
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': f'خطا در دریافت تصاویر: {str(e)}'
        }, status=400)


@csrf_exempt
@require_http_methods(["GET"])
def export_result_api(request, result_id):
    """صادرات نتایج - API"""
    try:
        result = get_object_or_404(PersonalityResult, id=result_id)
        export_format = request.GET.get('format', 'json')
        
        # داده‌های نتیجه
        result_data = {
            'id': result.id,
            'personality_type': result.personality_type,
            'scores': result.scores,
            'completed_at': result.completed_at.isoformat(),
            'user_id': result.user.id if result.user else None
        }
        
        if export_format == 'csv':
            # صادرات CSV
            output = StringIO()
            writer = csv.writer(output)
            
            # سرتیتر
            writer.writerow(['ID', 'نوع شخصیت', 'امتیازها', 'تاریخ تکمیل'])
            
            # داده‌ها
            writer.writerow([
                result.id,
                result.personality_type,
                str(result.scores),
                result.completed_at.strftime('%Y-%m-%d %H:%M:%S')
            ])
            
            response = HttpResponse(output.getvalue(), content_type='text/csv')
            response['Content-Disposition'] = f'attachment; filename="result_{result.id}.csv"'
            return response
            
        elif export_format == 'pdf':
            # TODO: پیاده‌سازی صادرات PDF
            return JsonResponse({
                'success': False,
                'error': 'صادرات PDF هنوز پیاده‌سازی نشده است'
            }, status=501)
        
        # پیش‌فرض: JSON
        return JsonResponse({
            'success': True,
            'result': result_data
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': f'خطا در صادرات: {str(e)}'
        }, status=400)


@csrf_exempt
@require_http_methods(["POST"])
def compare_results_api(request):
    """مقایسه نتایج - API"""
    try:
        data = json.loads(request.body)
        result_ids = data.get('result_ids', [])
        
        if len(result_ids) < 2:
            return JsonResponse({
                'success': False,
                'error': 'حداقل دو نتیجه برای مقایسه لازم است'
            }, status=400)
        
        results = PersonalityResult.objects.filter(id__in=result_ids)
        
        comparison_data = []
        for result in results:
            comparison_data.append({
                'id': result.id,
                'personality_type': result.personality_type,
                'scores': result.scores,
                'completed_at': result.completed_at.isoformat()
            })
        
        # محاسبه شباهت‌ها
        similarities = {}
        for i, result1 in enumerate(comparison_data):
            for j, result2 in enumerate(comparison_data[i+1:], i+1):
                similarity = calculate_similarity(result1['scores'], result2['scores'])
                similarities[f"{result1['id']}-{result2['id']}"] = similarity
        
        return JsonResponse({
            'success': True,
            'comparison': {
                'results': comparison_data,
                'similarities': similarities
            }
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': f'خطا در مقایسه: {str(e)}'
        }, status=400)


@csrf_exempt
@require_http_methods(["GET"])
def result_insights_api(request, result_id):
    """تحلیل‌های نتیجه - API"""
    try:
        result = get_object_or_404(PersonalityResult, id=result_id)
        
        # تولید بینش‌ها
        insights = generate_insights(result)
        
        return JsonResponse({
            'success': True,
            'insights': insights
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': f'خطا در تولید بینش‌ها: {str(e)}'
        }, status=400)


@csrf_exempt
@require_http_methods(["POST"])
def submit_feedback_api(request, result_id):
    """ثبت بازخورد - API"""
    try:
        result = get_object_or_404(PersonalityResult, id=result_id)
        data = json.loads(request.body)
        
        feedback = ResultFeedback.objects.create(
            result=result,
            user=request.user if request.user.is_authenticated else None,
            rating=data.get('rating'),
            comment=data.get('comment', ''),
            feedback_type=data.get('feedback_type', 'general')
        )
        
        return JsonResponse({
            'success': True,
            'feedback_id': feedback.id,
            'message': 'بازخورد شما ثبت شد'
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': f'خطا در ثبت بازخورد: {str(e)}'
        }, status=400)


@csrf_exempt
@require_http_methods(["GET"])
def result_analytics_api(request):
    """آمار نتایج - API"""
    try:
        # آمار کلی
        total_results = PersonalityResult.objects.count()
        
        # توزیع انواع شخصیت
        personality_distribution = PersonalityResult.objects.values('personality_type').annotate(
            count=Count('id'),
            percentage=Count('id') * 100.0 / total_results
        ).order_by('-count')
        
        # آمار زمانی
        last_week = timezone.now() - timedelta(days=7)
        weekly_results = PersonalityResult.objects.filter(
            completed_at__gte=last_week
        ).count()
        
        # میانگین امتیازات
        avg_scores = {}
        for result in PersonalityResult.objects.all():
            if result.scores:
                for trait, score in result.scores.items():
                    if trait not in avg_scores:
                        avg_scores[trait] = []
                    avg_scores[trait].append(score)
        
        # محاسبه میانگین
        for trait in avg_scores:
            avg_scores[trait] = sum(avg_scores[trait]) / len(avg_scores[trait])
        
        return JsonResponse({
            'success': True,
            'analytics': {
                'total_results': total_results,
                'weekly_results': weekly_results,
                'personality_distribution': list(personality_distribution),
                'average_scores': avg_scores
            }
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': f'خطا در دریافت آمار: {str(e)}'
        }, status=400)


# Helper Functions

def calculate_similarity(scores1, scores2):
    """محاسبه شباهت بین دو مجموعه امتیاز"""
    if not scores1 or not scores2:
        return 0
    
    common_traits = set(scores1.keys()) & set(scores2.keys())
    if not common_traits:
        return 0
    
    total_diff = 0
    for trait in common_traits:
        diff = abs(scores1[trait] - scores2[trait])
        total_diff += diff
    
    # تبدیل به درصد شباهت
    max_possible_diff = len(common_traits) * 100
    similarity = (1 - (total_diff / max_possible_diff)) * 100
    return round(similarity, 2)


def generate_insights(result):
    """تولید بینش‌های شخصی‌سازی شده"""
    insights = []
    
    if not result.scores:
        return insights
    
    # بینش‌های بر اساس امتیازات
    for trait, score in result.scores.items():
        if score > 80:
            insights.append({
                'type': 'strength',
                'trait': trait,
                'message': f'شما در ویژگی {trait} بسیار قوی هستید',
                'score': score
            })
        elif score < 30:
            insights.append({
                'type': 'improvement',
                'trait': trait,
                'message': f'می‌توانید در ویژگی {trait} بهبود یابید',
                'score': score
            })
    
    # بینش‌های مقایسه‌ای
    avg_user_score = sum(result.scores.values()) / len(result.scores)
    if avg_user_score > 70:
        insights.append({
            'type': 'general',
            'message': 'شما دارای شخصیت متعادل و قوی هستید',
            'score': avg_user_score
        })
    
    return insights


# Web Views (اختیاری)

def result_detail_view(request, result_id):
    """نمایش جزئیات نتیجه"""
    result = get_object_or_404(PersonalityResult, id=result_id)
    
    # بررسی دسترسی
    if result.user and result.user != request.user and not request.user.is_staff:
        messages.error(request, 'شما دسترسی به این نتیجه ندارید.')
        return redirect('quiz:home')
    
    context = {
        'result': result,
        'insights': generate_insights(result)
    }
    
    return render(request, 'results/detail.html', context)


@login_required
def user_results_view(request):
    """نمایش نتایج کاربر"""
    results = PersonalityResult.objects.filter(
        user=request.user
    ).order_by('-completed_at')
    
    paginator = Paginator(results, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'results': page_obj,
        'total_results': results.count()
    }
    
    return render(request, 'results/user_results.html', context)

# Removed DRF imports and class-based views since we're not using DRF anymore
# The views will be converted to function-based views as needed


# Placeholder functions for API endpoints referenced in URLs
def result_templates_api(request):
    """API endpoint for result templates"""
    pass

def result_visualizations_api(request):
    """API endpoint for result visualizations"""
    pass

def export_result_api(request, result_id):
    """API endpoint for exporting results"""
    pass

def compare_results_api(request):
    """API endpoint for comparing results"""
    pass

def result_insights_api(request, result_id):
    """API endpoint for result insights"""
    pass

def submit_feedback_api(request, result_id):
    """API endpoint for submitting feedback"""
    pass

def result_analytics_api(request, result_id):
    """API endpoint for result analytics"""
    pass
