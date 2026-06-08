from django.urls import path
from . import views

app_name = 'aqi'

urlpatterns = [
    # 页面路由
    path('', views.index_view, name='index'),
    path('data-list/', views.data_list_view, name='data_list'),
    path('analysis/', views.analysis_view, name='analysis'),
    path('prediction/', views.prediction_view, name='prediction'),

    # 数据导出
    path('export-csv/', views.export_csv_view, name='export_csv'),

    # API接口
    path('api/predict/', views.predict_api, name='predict_api'),
    path('api/train/', views.train_model_api, name='train_model_api'),
    path('api/model-status/', views.model_status_api, name='model_status_api'),
    path('api/analysis-data/', views.analysis_data_api, name='analysis_data_api'),
]
