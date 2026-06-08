"""
空气质量分析模块 — 单元测试
用法: python manage.py test apps.aqi
"""
from datetime import date
from django.test import TestCase
from django.db.models import Avg, Count, Q

from .models import AqiData
from . import analysis


class AnalysisTestCase(TestCase):
    """分析函数测试"""

    @classmethod
    def setUpTestData(cls):
        """创建测试数据"""
        cities = ['北京', '上海', '广州']
        test_date = date(2026, 6, 8)
        for i, city in enumerate(cities):
            AqiData.objects.create(
                city=city, date=test_date,
                airQuality='良', AQI=60 + i * 20,
                PM25=30 + i * 10, PM10=50 + i * 15,
                So2=8.0 + i, No2=25.0 + i * 5,
                Co=0.5 + i * 0.1, O3=80.0 + i * 10,
                year=2026, month=6,
            )
        # 再添加一条重度污染数据
        AqiData.objects.create(
            city='北京', date=date(2026, 6, 7),
            airQuality='重度污染', AQI=250,
            PM25=180, PM10=300, So2=15.0, No2=60.0,
            Co=1.5, O3=120.0,
            year=2026, month=6,
        )

    def test_get_all_cities(self):
        """测试获取城市列表"""
        cities = analysis.get_all_cities()
        self.assertIn('北京', cities)
        self.assertIn('上海', cities)
        self.assertEqual(len(cities), 3)

    def test_get_all_years(self):
        """测试获取年份列表"""
        years = analysis.get_all_years()
        self.assertIn(2026, years)

    def test_city_avg_aqi(self):
        """测试城市平均AQI分析"""
        result = analysis.analysis_city_avg_aqi()
        self.assertIn('cities', result)
        self.assertIn('aqi_values', result)
        self.assertTrue(len(result['cities']) > 0)

    def test_pollutant_avg(self):
        """测试各污染物平均值"""
        result = analysis.analysis_pollutant_avg()
        self.assertIn('labels', result)
        self.assertIn('values', result)
        self.assertEqual(len(result['labels']), 7)
        self.assertTrue(all(v >= 0 for v in result['values']))

    def test_good_air_days(self):
        """测试优质空气天数统计"""
        result = analysis.analysis_good_air_days()
        self.assertIn('labels', result)
        self.assertIn('values', result)
        self.assertEqual(sum(result['values']), result['total'])

    def test_good_air_days_filter_city(self):
        """测试按城市过滤"""
        result = analysis.analysis_good_air_days(city='北京')
        self.assertEqual(result['total'], 2)

    def test_daily_aqi(self):
        """测试日度AQI分析"""
        result = analysis.analysis_daily_aqi()
        self.assertIn('dates', result)
        self.assertIn('aqi_values', result)

    def test_monthly_aqi(self):
        """测试月度AQI分析"""
        result = analysis.analysis_monthly_aqi(year=2026)
        self.assertIn('months', result)
        self.assertIn('avg_aqi', result)

    def test_yearly_trend(self):
        """测试年度趋势"""
        result = analysis.analysis_yearly_trend()
        self.assertIn('years', result)
        self.assertIn('aqi_trend', result)

    def test_co_classification(self):
        """测试CO浓度分类"""
        result = analysis.analysis_co_classification()
        self.assertIn('labels', result)
        self.assertIn('values', result)

    def test_so2_no2_extreme(self):
        """测试SO2/NO2极值分析"""
        result = analysis.analysis_so2_no2_extreme()
        self.assertIn('cities', result)
        self.assertIn('max_so2', result)

    def test_pm_monthly(self):
        """测试PM月度分析"""
        result = analysis.analysis_pm_monthly()
        self.assertIn('pm25_values', result)
        self.assertIn('pm10_values', result)

    def test_empty_city_returns_empty(self):
        """测试不存在的城市返回空结果"""
        result = analysis.analysis_daily_aqi(city='火星')
        self.assertEqual(len(result['dates']), 0)


class ModelTestCase(TestCase):
    """模型测试"""

    def test_aqi_data_creation(self):
        """测试数据创建"""
        record = AqiData.objects.create(
            city='测试城', date=date(2026, 6, 8),
            airQuality='优', AQI=42,
            PM25=15.0, PM10=30.0,
            So2=5.0, No2=20.0, Co=0.3, O3=60.0,
            year=2026, month=6,
        )
        self.assertEqual(record.city, '测试城')
        self.assertEqual(record.AQI, 42)
        self.assertIn('测试城', str(record))

    def test_unique_constraint(self):
        """测试城市+日期唯一约束"""
        AqiData.objects.create(
            city='唯一城', date=date(2026, 6, 8),
            airQuality='良', AQI=55,
            PM25=20.0, PM10=40.0,
            So2=6.0, No2=22.0, Co=0.4, O3=70.0,
            year=2026, month=6,
        )
        from django.db import IntegrityError
        with self.assertRaises(IntegrityError):
            AqiData.objects.create(
                city='唯一城', date=date(2026, 6, 8),
                airQuality='良', AQI=60,
                PM25=22.0, PM10=42.0,
                So2=7.0, No2=24.0, Co=0.5, O3=75.0,
                year=2026, month=6,
            )
