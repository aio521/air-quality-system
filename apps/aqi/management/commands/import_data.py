"""
Django管理命令：从CSV文件导入空气质量数据
用法: python manage.py import_data [--csv path/to/data.csv]
"""
import csv
import os
from datetime import datetime
from django.core.management.base import BaseCommand
from apps.aqi.models import AqiData


class Command(BaseCommand):
    help = '从CSV文件导入空气质量数据到数据库'

    def add_arguments(self, parser):
        parser.add_argument(
            '--csv',
            type=str,
            help='CSV文件路径（默认为项目根目录下的data.csv）',
        )
        parser.add_argument(
            '--clear',
            action='store_true',
            help='导入前清空现有数据',
        )

    def handle(self, *args, **options):
        csv_path = options.get('csv')
        if not csv_path:
            from django.conf import settings
            csv_path = os.path.join(settings.BASE_DIR, 'data.csv')

        if not os.path.exists(csv_path):
            self.stderr.write(self.style.ERROR(f'文件不存在: {csv_path}'))
            self.stdout.write('请先运行 spiderAQI.py 爬取数据，或指定 --csv 参数')
            return

        if options.get('clear'):
            count = AqiData.objects.count()
            AqiData.objects.all().delete()
            self.stdout.write(self.style.WARNING(f'已清空 {count} 条旧数据'))

        imported = 0
        skipped = 0
        errors = []

        with open(csv_path, 'r', encoding='utf-8-sig') as f:
            reader = csv.DictReader(f)
            for row_num, row in enumerate(reader, start=1):
                try:
                    city = row.get('city', '').strip()
                    date_str = row.get('date', '').strip()
                    air_quality = row.get('airQuality', '').strip()

                    if not city or not date_str:
                        skipped += 1
                        continue

                    # 解析日期
                    try:
                        date = datetime.strptime(date_str, '%Y-%m-%d').date()
                    except ValueError:
                        try:
                            date = datetime.strptime(date_str, '%Y/%m/%d').date()
                        except ValueError:
                            skipped += 1
                            continue

                    # 检查重复
                    if AqiData.objects.filter(city=city, date=date).exists():
                        skipped += 1
                        continue

                    aqi_val = int(float(row.get('AQI', 0) or 0))
                    pm25_val = float(row.get('PM2.5', 0) or 0)
                    pm10_val = float(row.get('PM10', 0) or 0)

                    # 数据范围校验
                    if aqi_val < 0 or aqi_val > 500:
                        errors.append(f'第{row_num}行: AQI={aqi_val} 超出有效范围 0-500')
                        skipped += 1
                        continue
                    if pm25_val < 0 or pm10_val < 0:
                        errors.append(f'第{row_num}行: PM2.5/PM10 不能为负数')
                        skipped += 1
                        continue

                    AqiData.objects.create(
                        city=city,
                        date=date,
                        airQuality=air_quality,
                        AQI=aqi_val,
                        rank=row.get('rank', ''),
                        PM25=pm25_val,
                        PM10=pm10_val,
                        So2=float(row.get('So2', 0) or 0),
                        No2=float(row.get('No2', 0) or 0),
                        Co=float(row.get('Co', 0) or 0),
                        O3=float(row.get('O3', 0) or 0),
                        year=date.year,
                        month=date.month,
                    )
                    imported += 1

                    if imported % 100 == 0:
                        self.stdout.write(f'  已导入 {imported} 条...')

                except Exception as e:
                    errors.append(f'第{row_num}行: {str(e)}')
                    skipped += 1

        self.stdout.write(self.style.SUCCESS(
            f'\n导入完成！成功: {imported} 条, 跳过: {skipped} 条'
        ))

        if errors:
            self.stdout.write(self.style.WARNING(f'\n错误详情 ({len(errors)} 条):'))
            for err in errors[:10]:
                self.stdout.write(f'  - {err}')
            if len(errors) > 10:
                self.stdout.write(f'  ... 还有 {len(errors) - 10} 条错误')
