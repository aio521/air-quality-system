"""
Celery 异步任务配置
启动: celery -A air_quality_system worker -l info
定时: celery -A air_quality_system beat -l info
"""
import os
from celery import Celery

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'air_quality_system.settings')

app = Celery('air_quality_system')
app.config_from_object('django.conf:settings', namespace='CELERY')
app.autodiscover_tasks()
