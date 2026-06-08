"""
空气质量数据分析模块
实现了文档中描述的10个核心分析维度
"""
from django.core.cache import cache
from django.db.models import Avg, Max, Min, Count, Case, When, IntegerField, Q
from .models import AqiData


def get_all_cities():
    """获取所有城市列表（缓存1小时）"""
    key = 'all_cities'
    result = cache.get(key)
    if result is None:
        result = list(AqiData.objects.values_list('city', flat=True).distinct().order_by('city'))
        cache.set(key, result, 3600)
    return result


def get_all_years():
    """获取所有年份列表（缓存1小时）"""
    key = 'all_years'
    result = cache.get(key)
    if result is None:
        result = list(AqiData.objects.values_list('year', flat=True).distinct().order_by('year'))
        cache.set(key, result, 3600)
    return result


# ==================== 需求一：城市平均AQI分析 ====================
def analysis_city_avg_aqi(city=None, year=None):
    """各城市平均AQI指数对比分析"""
    qs = AqiData.objects.all()
    if city:
        qs = qs.filter(city=city)
    if year:
        qs = qs.filter(year=year)

    data = list(qs.values('city').annotate(
        avg_aqi=Avg('AQI'),
        avg_pm25=Avg('PM25'),
        avg_pm10=Avg('PM10')
    ).order_by('-avg_aqi'))

    return {
        'title': '城市平均AQI分析',
        'data': data,
        'cities': [d['city'] for d in data],
        'aqi_values': [round(d['avg_aqi'], 1) for d in data],
        'pm25_values': [round(d['avg_pm25'], 1) for d in data],
        'pm10_values': [round(d['avg_pm10'], 1) for d in data],
    }


# ==================== 需求二：各污染物平均值分析 ====================
def analysis_pollutant_avg(city=None, year=None):
    """各污染物平均值分析"""
    qs = AqiData.objects.all()
    if city:
        qs = qs.filter(city=city)
    if year:
        qs = qs.filter(year=year)

    agg = qs.aggregate(
        avg_aqi=Avg('AQI'),
        avg_pm25=Avg('PM25'),
        avg_pm10=Avg('PM10'),
        avg_so2=Avg('So2'),
        avg_no2=Avg('No2'),
        avg_co=Avg('Co'),
        avg_o3=Avg('O3'),
    )

    return {
        'title': '各污染物平均值分析',
        'labels': ['AQI', 'PM2.5', 'PM10', 'SO₂', 'NO₂', 'CO', 'O₃'],
        'values': [
            round(agg['avg_aqi'] or 0, 2),
            round(agg['avg_pm25'] or 0, 2),
            round(agg['avg_pm10'] or 0, 2),
            round(agg['avg_so2'] or 0, 2),
            round(agg['avg_no2'] or 0, 2),
            round(agg['avg_co'] or 0, 2),
            round(agg['avg_o3'] or 0, 2),
        ],
    }


# ==================== 需求三：年度空气质量趋势分析 ====================
def analysis_yearly_trend(city=None):
    """年度空气质量趋势分析"""
    qs = AqiData.objects.all()
    if city:
        qs = qs.filter(city=city)

    data = list(qs.values('year').annotate(
        avg_aqi=Avg('AQI'),
        avg_pm25=Avg('PM25'),
        avg_pm10=Avg('PM10'),
        avg_so2=Avg('So2'),
        avg_no2=Avg('No2'),
    ).order_by('year'))

    return {
        'title': '年度空气质量趋势分析',
        'data': data,
        'years': [d['year'] for d in data],
        'aqi_trend': [round(d['avg_aqi'], 1) for d in data],
        'pm25_trend': [round(d['avg_pm25'], 1) for d in data],
        'pm10_trend': [round(d['avg_pm10'], 1) for d in data],
        'so2_trend': [round(d['avg_so2'], 2) for d in data],
        'no2_trend': [round(d['avg_no2'], 2) for d in data],
    }


# ==================== 需求四：PM污染物月度分析 ====================
def analysis_pm_monthly(city=None, year=None):
    """PM2.5和PM10月度变化分析"""
    qs = AqiData.objects.all()
    if city:
        qs = qs.filter(city=city)
    if year:
        qs = qs.filter(year=year)

    data = list(qs.values('month').annotate(
        avg_pm25=Avg('PM25'),
        avg_pm10=Avg('PM10'),
    ).order_by('month'))

    month_names = ['1月', '2月', '3月', '4月', '5月', '6月',
                   '7月', '8月', '9月', '10月', '11月', '12月']

    return {
        'title': 'PM污染物月度分析',
        'months': [month_names[d['month'] - 1] for d in data],
        'pm25_values': [round(d['avg_pm25'], 1) for d in data],
        'pm10_values': [round(d['avg_pm10'], 1) for d in data],
    }


# ==================== 需求五：优质空气天数统计 ====================
def analysis_good_air_days(city=None, year=None):
    """优质空气天数统计 - 单次查询条件聚合"""
    qs = AqiData.objects.all()
    if city: qs = qs.filter(city=city)
    if year: qs = qs.filter(year=year)

    agg = qs.aggregate(
        total=Count('id'),
        excellent=Count('id', filter=Q(AQI__lte=50)),
        good=Count('id', filter=Q(AQI__gt=50, AQI__lte=100)),
        light=Count('id', filter=Q(AQI__gt=100, AQI__lte=150)),
        moderate=Count('id', filter=Q(AQI__gt=150, AQI__lte=200)),
        heavy=Count('id', filter=Q(AQI__gt=200, AQI__lte=300)),
        severe=Count('id', filter=Q(AQI__gt=300)),
    )
    total = agg['total']
    return {
        'title': '优质空气天数统计', 'total': total,
        'labels': ['优(0-50)','良(51-100)','轻度污染(101-150)','中度污染(151-200)','重度污染(201-300)','严重污染(>300)'],
        'values': [agg['excellent'], agg['good'], agg['light'], agg['moderate'], agg['heavy'], agg['severe']],
        'excellent_rate': round(agg['excellent']/total*100,1) if total else 0,
        'good_rate': round((agg['excellent']+agg['good'])/total*100,1) if total else 0,
    }


# ==================== 需求六：SO₂和NO₂极值分析 ====================
def analysis_so2_no2_extreme():
    """各城市SO₂和NO₂极值对比分析"""
    data = list(AqiData.objects.values('city').annotate(
        max_so2=Max('So2'),
        max_no2=Max('No2'),
        avg_so2=Avg('So2'),
        avg_no2=Avg('No2'),
    ).order_by('city'))

    return {
        'title': 'SO₂和NO₂极值分析',
        'cities': [d['city'] for d in data],
        'max_so2': [round(d['max_so2'], 2) for d in data],
        'max_no2': [round(d['max_no2'], 2) for d in data],
        'avg_so2': [round(d['avg_so2'], 2) for d in data],
        'avg_no2': [round(d['avg_no2'], 2) for d in data],
    }


# ==================== 需求七：CO浓度分类统计 ====================
def analysis_co_classification(city=None, year=None):
    """CO浓度分类统计 - 单次查询"""
    qs = AqiData.objects.all()
    if city: qs = qs.filter(city=city)
    if year: qs = qs.filter(year=year)
    agg = qs.aggregate(
        total=Count('id'),
        low=Count('id', filter=Q(Co__lt=0.5)),
        normal=Count('id', filter=Q(Co__gte=0.5, Co__lt=1.0)),
        moderate=Count('id', filter=Q(Co__gte=1.0, Co__lt=1.5)),
        high=Count('id', filter=Q(Co__gte=1.5)),
    )
    return {'title':'CO浓度分类统计','labels':['低浓度(≤0.5)','正常(0.5-1.0)','中等(1.0-1.5)','偏高(≥1.5)'],'values':[agg['low'],agg['normal'],agg['moderate'],agg['high']],'total':agg['total']}


def analysis_o3_classification(city=None, year=None):
    """O3浓度分类统计 - 单次查询"""
    qs = AqiData.objects.all()
    if city: qs = qs.filter(city=city)
    if year: qs = qs.filter(year=year)
    agg = qs.aggregate(
        total=Count('id'),
        low=Count('id', filter=Q(O3__lt=50)),
        normal=Count('id', filter=Q(O3__gte=50, O3__lt=100)),
        moderate=Count('id', filter=Q(O3__gte=100, O3__lt=160)),
        high=Count('id', filter=Q(O3__gte=160)),
    )
    return {'title':'O3浓度分类统计','labels':['低浓度(≤50)','正常(50-100)','中等(100-160)','偏高(≥160)'],'values':[agg['low'],agg['normal'],agg['moderate'],agg['high']],'total':agg['total']}


# ==================== 需求九：月度平均AQI分析 ====================
def analysis_monthly_aqi(city=None, year=None):
    """月度平均AQI趋势分析"""
    qs = AqiData.objects.all()
    if city:
        qs = qs.filter(city=city)
    if year:
        qs = qs.filter(year=year)

    data = list(qs.values('month').annotate(
        avg_aqi=Avg('AQI'),
        max_aqi=Max('AQI'),
        min_aqi=Min('AQI'),
    ).order_by('month'))

    month_names = ['1月', '2月', '3月', '4月', '5月', '6月',
                   '7月', '8月', '9月', '10月', '11月', '12月']

    return {
        'title': '月度平均AQI分析',
        'months': [month_names[d['month'] - 1] for d in data],
        'avg_aqi': [round(d['avg_aqi'], 1) for d in data],
        'max_aqi': [d['max_aqi'] for d in data],
        'min_aqi': [d['min_aqi'] for d in data],
    }


# ==================== 同比对比分析 ====================
def analysis_compare_yoy(city=None):
    """同比分析：今年每月 vs 去年每月"""
    from datetime import date
    today = date.today()
    this_year = today.year
    last_year = this_year - 1

    qs = AqiData.objects.all()
    if city:
        qs = qs.filter(city=city)

    # 今年数据
    this_data = list(qs.filter(year=this_year).values('month').annotate(
        avg_aqi=Avg('AQI'), avg_pm25=Avg('PM25')
    ).order_by('month'))
    # 去年数据
    last_data = list(qs.filter(year=last_year).values('month').annotate(
        avg_aqi=Avg('AQI'), avg_pm25=Avg('PM25')
    ).order_by('month'))

    month_names = ['1月','2月','3月','4月','5月','6月',
                   '7月','8月','9月','10月','11月','12月']

    this_map = {d['month']: round(d['avg_aqi'], 1) for d in this_data}
    last_map = {d['month']: round(d['avg_aqi'], 1) for d in last_data}

    return {
        'title': '同比AQI对比分析',
        'months': month_names[:len(this_data) if this_data else 6],
        'this_year': this_year,
        'last_year': last_year,
        'this_aqi': [this_map.get(m, 0) for m in range(1, len(this_data)+1)] if this_data else [],
        'last_aqi': [last_map.get(m, 0) for m in range(1, len(this_data)+1)] if this_data else [],
    }


# ==================== 需求十：日度AQI详细分析 ====================
def analysis_daily_aqi(city=None, year=None, month=None):
    """日度AQI详细波动分析"""
    qs = AqiData.objects.all()
    if city:
        qs = qs.filter(city=city)
    if year:
        qs = qs.filter(year=year)
    if month:
        qs = qs.filter(month=month)

    data = list(qs.values('date').annotate(
        aqi=Avg('AQI'),
        pm25=Avg('PM25'),
    ).order_by('date'))

    return {
        'title': '日度AQI详细分析',
        'dates': [d['date'].strftime('%Y-%m-%d') for d in data],
        'aqi_values': [round(d['aqi'], 1) for d in data],
        'pm25_values': [round(d['pm25'], 1) for d in data],
    }


