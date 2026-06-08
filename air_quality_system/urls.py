"""
URL configuration for air_quality_system project.
"""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('apps.aqi.urls')),
    path('users/', include('apps.users.urls')),
    path('ai/', include('apps.ai_app.urls')),
    path('hefeng/', include('apps.hefeng_api.urls')),
]

# 开发环境下提供媒体文件服务
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
