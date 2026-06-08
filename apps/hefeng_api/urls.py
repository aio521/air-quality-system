from django.urls import path
from . import views

app_name = 'hefeng'

urlpatterns = [
    # 页面
    path('', views.realtime_view, name='realtime'),
    path('forecast/', views.forecast_view, name='forecast'),

    # API 接口
    path('api/now/', views.air_now_api, name='air_now_api'),
    path('api/forecast/', views.air_forecast_api, name='air_forecast_api'),
    path('api/city-search/', views.city_search_api, name='city_search_api'),
    path('api/multi-city/', views.multi_city_api, name='multi_city_api'),
]
