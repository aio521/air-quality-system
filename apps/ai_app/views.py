"""
AI智能分析 - 视图
提供AI分析页面和API接口
"""
import json
from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.db.models import Avg

from apps.aqi.models import AqiData
from apps.aqi.analysis import get_all_cities
from .deepseek_client import analyze_air_quality_realtime, get_health_advice
from apps.hefeng_api.hefeng_client import hefeng


@login_required
def ai_analysis_view(request):
    """AI智能分析页面"""
    # 获取所有可查询城市（和风天气坐标 + DB城市 合并去重）
    from apps.hefeng_api.hefeng_client import HeFengClient as HFC
    all_cities = sorted(set(list(HFC.CITY_COORDS.keys()) + list(get_all_cities())))

    # 获取用户的默认城市
    user_default = ''
    if request.user.is_authenticated:
        try:
            user_default = request.user.profile.default_city or ''
        except Exception:
            pass

    recent_summary = None
    if all_cities:
        default_city = request.GET.get('city') or user_default or all_cities[0]
        recent = AqiData.objects.filter(
            city=default_city
        ).order_by('-date')[:30]

        if recent.exists():
            avg_data = recent.aggregate(
                avg_aqi=Avg('AQI'), avg_pm25=Avg('PM25'),
                avg_pm10=Avg('PM10'), avg_so2=Avg('So2'),
                avg_no2=Avg('No2'), avg_co=Avg('Co'), avg_o3=Avg('O3'),
            )
            recent_summary = {
                'city': default_city,
                'days': recent.count(),
                'avg_aqi': round(avg_data['avg_aqi'] or 0, 1),
                'avg_pm25': round(avg_data['avg_pm25'] or 0, 2),
                'avg_pm10': round(avg_data['avg_pm10'] or 0, 2),
                'avg_so2': round(avg_data['avg_so2'] or 0, 2),
                'avg_no2': round(avg_data['avg_no2'] or 0, 2),
                'avg_co': round(avg_data['avg_co'] or 0, 2),
                'avg_o3': round(avg_data['avg_o3'] or 0, 2),
            }

    context = {
        'cities': all_cities,
        'default_city': request.GET.get('city') or user_default or (all_cities[0] if all_cities else ''),
        'recent_summary': recent_summary,
    }
    return render(request, 'ai_app/ai_analysis.html', context)


def ai_analyze_api(request):
    """AI数据分析API接口 - 优先使用和风天气实时数据"""
    if request.method != 'POST':
        return JsonResponse({'success': False, 'message': '仅支持POST请求'})

    city = request.POST.get('city', '上海')
    days = request.POST.get('days', '10')

    try:
        days_int = int(days)
    except (ValueError, TypeError):
        days_int = 30

    # ===== 1. 获取和风天气实时数据 =====
    from datetime import date

    realtime_data = None
    forecast_data = None
    coords = hefeng.CITY_COORDS.get(city)
    if coords:
        lat, lon = coords
        now_result = hefeng.air_current(lat, lon)
        if now_result['success']:
            realtime_data = now_result
        fc_result = hefeng.air_forecast_v1(lat, lon)
        if fc_result['success']:
            forecast_data = fc_result

    # ===== 2. 获取近期数据库数据（历史趋势参考） =====
    # 注意：先转成 list 避免 QuerySet 切片后 .exists() 导致的值类型问题
    db_records = list(AqiData.objects.filter(
        city=city
    ).order_by('-date')[:days_int].values(
        'city', 'date', 'airQuality', 'AQI', 'PM25', 'PM10', 'So2', 'No2', 'Co', 'O3'
    ))

    # ===== 3. 构建分析数据包 =====
    today_str = date.today().strftime('%Y-%m-%d')

    # 构造给AI的结构化数据
    analysis_data = {
        'city': city,
        'analysis_date': today_str,
        'realtime': None,
        'forecast': None,
        'historical_days': len(db_records),
    }

    if realtime_data:
        analysis_data['realtime'] = {
            'aqi': realtime_data['aqi'],
            'category': realtime_data['category'],
            'pm2p5': realtime_data['pm2p5'],
            'pm10': realtime_data['pm10'],
            'so2': realtime_data['so2'],
            'no2': realtime_data['no2'],
            'co': realtime_data['co'],
            'o3': realtime_data['o3'],
            'primary_pollutant': realtime_data.get('primary', ''),
            'station': realtime_data.get('station_name', ''),
            'obs_time': realtime_data.get('pub_time', ''),
            'health_effect': realtime_data.get('health_effect', ''),
        }
    if forecast_data and forecast_data.get('forecasts'):
        analysis_data['forecast'] = forecast_data['forecasts']

    # 历史数据摘要（最近N天）
    if db_records:
        # 计算平均值
        n = len(db_records)
        avg_aqi = sum(r['AQI'] for r in db_records) / n if n else 0
        avg_pm25 = sum(r['PM25'] for r in db_records) / n if n else 0
        avg_pm10 = sum(r['PM10'] for r in db_records) / n if n else 0

        latest_7 = sorted(db_records, key=lambda r: r['date'], reverse=True)[:7]
        analysis_data['historical_summary'] = {
            'avg_aqi': round(avg_aqi, 1),
            'avg_pm25': round(avg_pm25, 2),
            'avg_pm10': round(avg_pm10, 2),
            'latest_7_days': [{
                'date': rec['date'].strftime('%Y-%m-%d'),
                'AQI': rec['AQI'],
                'quality': rec['airQuality'],
                'PM25': rec['PM25'],
            } for rec in latest_7],
        }

    data_json = json.dumps(analysis_data, ensure_ascii=False, indent=2)

    # ===== 4. 调用DeepSeek分析（使用更新的提示词） =====
    result = analyze_air_quality_realtime(data_json, city, today_str)

    # 附加数据源信息
    if realtime_data:
        result['data_source'] = '和风天气实时数据'
    else:
        result['data_source'] = '数据库历史数据'

    return JsonResponse(result)


def health_advice_api(request):
    """健康建议API接口"""
    if request.method != 'POST':
        return JsonResponse({'success': False, 'message': '仅支持POST请求'})

    try:
        aqi_value = float(request.POST.get('aqi', 0))
    except (ValueError, TypeError):
        return JsonResponse({'success': False, 'message': '请提供有效的AQI值'})

    result = get_health_advice(aqi_value)
    return JsonResponse(result)
