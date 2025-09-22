"""
URL patterns برای سیستم نتایج و گزارش‌گیری
"""

from django.urls import path
from . import views

app_name = 'results'

# URL patterns برای API
urlpatterns = [
    # API endpoints
    path('api/templates/', views.result_templates_api, name='templates-api'),
    path('api/visualizations/', views.result_visualizations_api, name='visualizations-api'),
    path('api/export/<uuid:result_id>/', views.export_result_api, name='export-api'),
    path('api/compare/', views.compare_results_api, name='compare-api'),
    path('api/<uuid:result_id>/insights/', views.result_insights_api, name='insights-api'),
    path('api/<uuid:result_id>/feedback/', views.submit_feedback_api, name='feedback-api'),
    path('api/<uuid:result_id>/analytics/', views.result_analytics_api, name='analytics-api'),
    
    # Web interface
    path('<uuid:result_id>/', views.result_detail_view, name='result-detail'),
    path('user/', views.user_results_view, name='user-results'),
]