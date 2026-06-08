"""
异步任务：AQI 告警检查 + 模型训练 + 批量同步
"""
from celery import shared_task
from django.conf import settings
from django.contrib.auth.models import User
from datetime import date


@shared_task
def check_aqi_alert():
    """定时检查全国AQI，超标时通知用户（Celery Beat 每小时执行）"""
    from .models import AqiData
    threshold = settings.AQI_ALERT_THRESHOLD

    today_data = AqiData.objects.filter(date=date.today(), AQI__gte=threshold)
    if not today_data.exists():
        return f'[{date.today()}] 无城市AQI超过 {threshold}'

    alerts = []
    for d in today_data[:10]:
        alerts.append(f'{d.city}: AQI {d.AQI} ({d.airQuality})')

    # 输出到日志（后续可扩展邮件/微信推送）
    result = f'[{date.today()}] AQI告警 (阈值>{threshold}): {len(today_data)}城超标 | ' + '; '.join(alerts)

    # 可通过 Django signal 或自定义通知渠道推送给用户
    # 当前阶段输出到 console/log，后续接入邮件/微信
    print(result)
    return result


@shared_task
def train_model_async():
    """异步训练 ML 模型（避免阻塞 web worker）"""
    from . import ml_models
    return ml_models.train_all_models()


@shared_task
def sync_aqi_async():
    """异步同步今日 AQI 数据"""
    import subprocess
    import os
    result = subprocess.run(
        ['python', 'manage.py', 'sync_aqi'],
        cwd=settings.BASE_DIR,
        capture_output=True, text=True
    )
    return {'success': result.returncode == 0, 'output': result.stdout, 'error': result.stderr}
