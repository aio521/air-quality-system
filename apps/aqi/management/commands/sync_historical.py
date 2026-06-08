"""
获取最近10天和风天气历史数据并存储
用法: python manage.py sync_historical --days 10
"""
import time
import requests
from datetime import date, timedelta
from django.conf import settings
from django.core.management.base import BaseCommand
from apps.aqi.models import AqiData
from apps.hefeng_api.hefeng_client import HeFengClient

LOCATION_IDS = HeFengClient.LOCATION_IDS
API_KEY = settings.HEFENG_API_KEY
API_HOST = 'https://ny6apyg2qy.re.qweatherapi.com'


class Command(BaseCommand):
    help = '从和风天气v7获取最近10天历史数据'

    def add_arguments(self, parser):
        parser.add_argument('--days', type=int, default=10)
        parser.add_argument('--dry-run', action='store_true')
        parser.add_argument('--city', type=str, help='只获取指定城市')

    def handle(self, *args, **options):
        days = options['days']
        dry = options['dry_run']
        city_filter = options.get('city')

        today = date.today()
        cities = [city_filter] if city_filter else sorted(LOCATION_IDS.keys())

        # 从昨天开始往前N天（不包含今天）
        dates = [(today - timedelta(days=i)).strftime('%Y%m%d') for i in range(1, days + 1)]

        self.stdout.write(f'获取 {len(cities)} 个城市 × {len(dates)} 天历史数据')
        total = len(cities) * len(dates)
        done = 0
        success = 0
        failed = 0
        skipped = 0

        # 外层日期、内层城市：保证同一天不同城市的请求均匀间隔
        for date_str in dates:
            target_date = date(int(date_str[:4]), int(date_str[4:6]), int(date_str[6:8]))

            for city in cities:
                done += 1
                loc_id = LOCATION_IDS.get(city)
                if not loc_id:
                    skipped += 1
                    continue

                # 检查是否已存在
                if not dry and AqiData.objects.filter(city=city, date=target_date).exists():
                    skipped += 1
                    continue

                try:
                    r = requests.get(
                        f'{API_HOST}/v7/historical/air',
                        params={'location': loc_id, 'date': date_str, 'key': API_KEY},
                        timeout=15
                    )
                    if r.status_code != 200:
                        failed += 1
                        continue

                    data = r.json()
                    if data.get('code') != '200':
                        failed += 1
                        continue

                    # 聚合24小时数据取日均值
                    hourly = data.get('airHourly', [])
                    if not hourly:
                        failed += 1
                        continue

                    n = len(hourly)
                    avg_aqi = sum(int(h.get('aqi', 0)) for h in hourly) / n
                    avg_pm25 = sum(float(h.get('pm2p5', 0)) for h in hourly) / n
                    avg_pm10 = sum(float(h.get('pm10', 0)) for h in hourly) / n
                    avg_so2 = sum(float(h.get('so2', 0)) for h in hourly) / n
                    avg_no2 = sum(float(h.get('no2', 0)) for h in hourly) / n
                    avg_co = sum(float(h.get('co', 0)) for h in hourly) / n
                    avg_o3 = sum(float(h.get('o3', 0)) for h in hourly) / n

                    aqi = round(avg_aqi)
                    if aqi <= 50: quality = '优'
                    elif aqi <= 100: quality = '良'
                    elif aqi <= 150: quality = '轻度污染'
                    elif aqi <= 200: quality = '中度污染'
                    elif aqi <= 300: quality = '重度污染'
                    else: quality = '严重污染'

                    if not dry:
                        AqiData.objects.create(
                            city=city, date=target_date,
                            airQuality=quality, AQI=aqi, rank='',
                            PM25=round(avg_pm25, 1), PM10=round(avg_pm10, 1),
                            So2=round(avg_so2, 1), No2=round(avg_no2, 1),
                            Co=round(avg_co, 2), O3=round(avg_o3, 1),
                            year=target_date.year, month=target_date.month,
                        )
                    success += 1

                except Exception as e:
                    failed += 1
                    if hasattr(e, 'response') and e.response is not None and e.response.status_code == 429:
                        self.stdout.write(f'  ⚠ 触发限流，等待 5 秒...')
                        time.sleep(5)

                if done % 50 == 0:
                    self.stdout.write(f'  [{done}/{total}] OK={success} SKIP={skipped} FAIL={failed}')

                # 每个请求间隔 1 秒
                time.sleep(1.0)

        self.stdout.write(self.style.SUCCESS(
            f'\n完成！成功={success} 跳过={skipped} 失败={failed} 总计={total}'
        ))
