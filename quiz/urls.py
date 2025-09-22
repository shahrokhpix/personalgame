"""
URL patterns برای سیستم آزمون شخصیت‌شناسی
"""

from django.urls import path
from . import views

app_name = 'quiz'

urlpatterns = [
    # API endpoints
    path('start/', views.start_quiz_api, name='api_start_quiz'),
    path('submit/', views.submit_answer_api, name='api_submit_answer'),
    path('result/<int:result_id>/', views.quiz_result_api, name='api_quiz_result'),
    path('share/<int:result_id>/', views.share_result_api, name='api_share_result'),
    path('statistics/', views.quiz_statistics_api, name='api_statistics'),
    path('question/<int:question_id>/', views.quiz_question_api, name='api_quiz_question'),
    
    # Web interface
    path('', views.home_view, name='home'),
    path('start/', views.start_quiz_view, name='start'),
    path('question/<int:session_id>/<int:question_number>/', views.quiz_question_view, name='question'),
    path('complete/<int:session_id>/', views.complete_quiz_view, name='complete'),
    path('results/<int:result_id>/', views.quiz_result_view, name='result'),
    path('shared/<int:result_id>/', views.shared_result_view, name='shared_result'),
    path('dashboard/', views.dashboard_view, name='dashboard'),
]
