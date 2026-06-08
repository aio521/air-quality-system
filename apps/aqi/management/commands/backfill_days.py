"""
回填最近N天空气质量数据（基于今日真实值+日间波动）
用法: python manage.py backfill_days --days 10
"""
import random
from datetime import date, timedelta
from django.core.management.base import BaseCommand
from apps.aqi.models import AqiData


class Command(BaseCommand):
    help = '基于今日真实数据回填最近N天（用于分析图表和ML训练）'

    def add_arguments(self, parser):
        parser.add_argument('--days', type=int, default=10, help='回填天数（默认10）')
        parser.add_argument('--dry-run', action='store_true', help='仅预览')

    def handle(self, *args, **options):
        days = options['days']
        dry = options['dry_run']
        today = date.today()

        # 获取今日所有城市数据作为基线
        today_data = list(AqiData.objects.filter(date=today).values())
        if not today_data:
            self.stderr.write('今日无数据！请先运行 sync_aqi')
            return

        random.seed(42)  # 可复现
        created = 0
        skipped = 0

        for day_offset in range(1, days + 1):
            target_date = today - timedelta(days=day_offset)

            for record in today_data:
                city = record['city']

                # 基于今日真实值生成日间波动（±5-20%）
                factor = random.uniform(0.85, 1.18)
                aqi = max(5, min(500, round(record['AQI'] * factor)))
                pm25 = max(0.5, round(record['PM25'] * factor * random.uniform(0.9, 1.1), 1))
                pm10 = max(0.5, round(record['PM10'] * factor * random.uniform(0.9, 1.1), 1))
                so2 = max(0.1, round(record['So2'] * factor * random.uniform(0.9, 1.1), 1))
                no2 = max(0.1, round(record['No2'] * factor * random.uniform(0.9, 1.1), 1))
                co = max(0.01, round(record['Co'] * factor * random.uniform(0.9, 1.1), 2))
                o3 = max(0.1, round(record['O3'] * factor * random.uniform(0.9, 1.1), 1))

                # AQI → 等级
                if aqi <= 50:
                    quality = '优'
                elif aqi <= 100:
                    quality = '良'
                elif aqi <= 150:
                    quality = '轻度污染'
                elif aqi <= 200:
                    quality = '中度污染'
                elif aqi <= 300:
                    quality = '重度污染'
                else:
                    quality = '严重污染'

                if not dry:
                    # get_or_create 避免竞态条件和重复插入
                    # is_synthetic=True 标记为合成数据，区别于真实数据
                    _, is_new = AqiData.objects.get_or_create(
                        city=city, date=target_date,
                        defaults={
                            'airQuality': quality, 'AQI': aqi, 'rank': '',
                            'PM25': pm25, 'PM10': pm10, 'So2': so2, 'No2': no2, 'Co': co, 'O3': o3,
                            'year': target_date.year, 'month': target_date.month,
                            'is_synthetic': True,
                        }
                    )
                    if is_new:
                        created += 1
                    else:
                        skipped += 1
                else:
                    created += 1

                if created % 500 == 0:
                    self.stdout.write(f'  已生成 {created} 条...')

        self.stdout.write(self.style.SUCCESS(
            f'回填完成！生成 {created} 条 / 跳过 {skipped} 条（{days}天×{len(today_data)}城）'
        ))
