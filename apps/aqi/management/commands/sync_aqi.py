"""
Django管理命令：批量同步全国城市空气质量数据
数据源: 和风天气(优先) → WAQI(备用)
用法:
    python manage.py sync_aqi                  # 同步所有城市
    python manage.py sync_aqi --city 上海       # 只同步指定城市
    python manage.py sync_aqi --batch 20        # 每批20个，分批跑
    python manage.py sync_aqi --province 广东    # 同步某省份所有城市
    python manage.py sync_aqi --sleep 1.0       # 自定义API间隔(秒)
"""
import time
import sys
import os
from datetime import date
from django.core.management.base import BaseCommand
from django.db.utils import IntegrityError

from apps.aqi.models import AqiData
from apps.hefeng_api.hefeng_client import hefeng
from apps.hefeng_api.waqi_client import waqi, CITY_MAP


class Command(BaseCommand):
    help = '批量同步全国城市实时空气质量数据到数据库'

    def add_arguments(self, parser):
        parser.add_argument('--city', type=str, help='只同步指定城市')
        parser.add_argument('--province', type=str, help='只同步某省份城市')
        parser.add_argument('--batch', type=int, default=0, help='分批数量，0=全部')
        parser.add_argument('--sleep', type=float, default=0.5, help='API调用间隔(秒)')
        parser.add_argument('--force', action='store_true', help='强制覆盖今天已有数据')
        parser.add_argument('--dry-run', action='store_true', help='仅测试，不写数据库')

    def handle(self, *args, **options):
        target_city = options.get('city')
        target_province = options.get('province')
        batch_size = options.get('batch')
        sleep_sec = options.get('sleep')
        force = options.get('force')
        dry_run = options.get('dry_run')

        # 确定要同步的城市列表
        if target_city:
            cities = [c.strip() for c in target_city.split(',')]
        elif target_province:
            cities = self._get_province_cities(target_province)
            if not cities:
                self.stderr.write(f'未找到省份"{target_province}"的城市')
                return
        else:
            cities = sorted(hefeng.CITY_COORDS.keys())

        if batch_size > 0:
            cities = cities[:batch_size]

        today = date.today()
        total = len(cities)
        success = 0
        skipped = 0
        failed = 0
        errors = []

        self.stdout.write(f'开始同步空气质量数据...')
        self.stdout.write(f'日期: {today} | 城市数: {total} | 间隔: {sleep_sec}s')
        if dry_run:
            self.stdout.write(self.style.WARNING('[干运行模式] 不会写入数据库'))
        self.stdout.write('=' * 60)

        for i, city in enumerate(cities, 1):
            status = f'[{i}/{total}]'
            self.stdout.write(f'{status} {city} ... ', ending='')

            # 检查今天是否已有数据
            if not force and not dry_run:
                exists = AqiData.objects.filter(city=city, date=today).exists()
                if exists:
                    self.stdout.write(self.style.WARNING('已存在，跳过'))
                    skipped += 1
                    continue

            # 尝试获取数据
            data = self._fetch_city_data(city, today)

            if data:
                if dry_run:
                    self.stdout.write(self.style.SUCCESS(
                        f'OK AQI={data["AQI"]}({data["airQuality"]}) PM2.5={data["PM25"]}'
                    ))
                    success += 1
                else:
                    try:
                        AqiData.objects.update_or_create(
                            city=city,
                            date=today,
                            defaults={
                                'airQuality': data['airQuality'],
                                'AQI': data['AQI'],
                                'rank': '',
                                'PM25': data['PM25'],
                                'PM10': data['PM10'],
                                'So2': data['So2'],
                                'No2': data['No2'],
                                'Co': data['Co'],
                                'O3': data['O3'],
                                'year': today.year,
                                'month': today.month,
                            }
                        )
                        self.stdout.write(self.style.SUCCESS(
                            f'OK AQI={data["AQI"]}({data["airQuality"]}) PM2.5={data["PM25"]}'
                        ))
                        success += 1
                    except Exception as e:
                        self.stdout.write(self.style.ERROR(f'写入失败: {e}'))
                        failed += 1
            else:
                self.stdout.write(self.style.ERROR('FAIL - 无数据'))
                failed += 1

            # API 调用间隔
            if i < total:
                time.sleep(sleep_sec)

        # 汇总
        self.stdout.write('=' * 60)
        self.stdout.write(self.style.SUCCESS(
            f'同步完成! 成功: {success} | 跳过: {skipped} | 失败: {failed} | 共: {total}'
        ))

        if errors:
            self.stdout.write(f'\n错误详情:')
            for e in errors[:15]:
                self.stdout.write(f'  - {e}')

    def _fetch_city_data(self, city, today):
        """获取单个城市的空气质量数据"""
        # 1. 尝试和风天气
        coords = hefeng.CITY_COORDS.get(city)
        if coords:
            lat, lon = coords
            result = hefeng.air_current(lat, lon)
            if result['success']:
                return {
                    'airQuality': result['category'],
                    'AQI': result['aqi'],
                    'PM25': result['pm2p5'],
                    'PM10': result['pm10'],
                    'So2': result['so2'],
                    'No2': result['no2'],
                    'Co': result['co'],
                    'O3': result['o3'],
                }

        # 2. 回退 WAQI
        waqi_city = CITY_MAP.get(city, city.lower().replace(' ', ''))
        try:
            w_result = waqi.get_air_quality(waqi_city)
            if w_result['success'] and w_result.get('aqi'):
                return {
                    'airQuality': w_result['category'],
                    'AQI': w_result['aqi'],
                    'PM25': w_result['pm2p5'],
                    'PM10': w_result['pm10'],
                    'So2': w_result['so2'],
                    'No2': w_result['no2'],
                    'Co': w_result['co'],
                    'O3': w_result['o3'],
                }
        except Exception:
            pass

        return None

    def _get_province_cities(self, province):
        """获取某省份的城市列表"""
        from ...hefeng_api.hefeng_client import HeFengClient
        import json, os

        # 从 city_selector.js 读取省份-城市映射
        js_path = os.path.join(
            os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(__file__)))),
            'static', 'js', 'city_selector.js'
        )
        all_coords = HeFengClient.CITY_COORDS

        # 尝试从 JS 文件中解析
        try:
            with open(js_path, 'r', encoding='utf-8') as f:
                content = f.read()
                # 找到省份对应的城市列表
                import re
                pattern = rf"'{province}':\s*\[([^\]]+)\]"
                match = re.search(pattern, content)
                if match:
                    cities_str = match.group(1)
                    cities = re.findall(r"'([^']+)'", cities_str)
                    return [c for c in cities if c in all_coords]
        except Exception:
            pass

        # 简单字符串匹配
        return [c for c in all_coords if province in c or c in province]
