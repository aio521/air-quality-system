from django.urls import path
from . import views

app_name = 'ai_app'

urlpatterns = [
    path('', views.ai_analysis_view, name='ai_analysis'),
    path('analyze/', views.ai_analyze_api, name='ai_analyze_api'),
    path('health-advice/', views.health_advice_api, name='health_advice_api'),
]
