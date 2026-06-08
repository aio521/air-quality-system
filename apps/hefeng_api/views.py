"""
和风天气 + WAQI 双数据源 - 视图
数据源优先级: 和风天气(有坐标) > WAQI(映射) > WAQI(直接查询)
"""
from django.shortcuts import render
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required

from .hefeng_client import hefeng
from .waqi_client import waqi, CITY_MAP, _city_to_waqi_name

# 所有可查询的城市
from .hefeng_client import HeFengClient as _HFC
DEFAULT_CITIES = sorted(_HFC.CITY_COORDS.keys())


def _build_waqi_result(w_result, city_name, waqi_name=None):
    """将 WAQI 数据转换为统一格式"""
    now = {
        'aqi': w_result['aqi'],
        'level': w_result['level'],
        'category': w_result['category'],
        'primary': w_result['primary'],
        'pm2p5': w_result['pm2p5'], 'pm10': w_result['pm10'],
        'so2': w_result['so2'], 'no2': w_result['no2'],
        'co': w_result['co'], 'o3': w_result['o3'],
        'pub_time': w_result.get('pub_time', ''),
        'station_name': w_result.get('station_name', 'WAQI监测站'),
        'update_time': w_result.get('update_time', ''),
    }
    forecasts = w_result.get('forecast', [])
    return {
        'success': True,
        'city': {'name': w_result.get('city', city_name), 'id': '', 'adm1': '', 'adm2': '',
                 'lat': w_result.get('lat', 0), 'lon': w_result.get('lon', 0)},
        'now': now,
        'forecast': {'forecasts': forecasts},
        'now_success': True,
        'forecast_success': len(forecasts) > 0,
    }


def _get_city_air_data(city_name):
    """获取城市空气数据（三路径兜底）"""
    # 1. 和风天气（有坐标的城市）
    result = hefeng.get_full_air_data(city_name)
    if result['success'] and result.get('now_success'):
        return result, '和风天气'

    # 2. WAQI 映射表
    waqi_city = _city_to_waqi_name(city_name)
    w_result = waqi.get_air_quality(waqi_city)
    if w_result['success'] and w_result.get('aqi', 0) > 0:
        return _build_waqi_result(w_result, city_name), 'WAQI'

    # 3. WAQI 直接拼音查询（无坐标城市的最后兜底）
    if waqi_city != city_name:
        w_result = waqi.get_air_quality(city_name)
        if w_result['success'] and w_result.get('aqi', 0) > 0:
            return _build_waqi_result(w_result, city_name), 'WAQI'

    return None, None


def _get_city_forecast_data(city_name):
    """获取预报数据"""
    coords = hefeng.CITY_COORDS.get(city_name)
    lat, lon = coords if coords else (None, None)

    if lat and lon:
        r = hefeng.air_forecast_v1(lat, lon)
        if r['success'] and r.get('forecasts'):
            return r, {'name': city_name}, '和风天气'

    city_result = hefeng.city_lookup(city_name)
    if city_result['success'] and city_result['cities']:
        r = hefeng.air_5d_v7(city_result['cities'][0]['id'])
        if r['success'] and r.get('forecasts'):
            return r, city_result['cities'][0], '和风天气'

    waqi_city = _city_to_waqi_name(city_name)
    w_result = waqi.get_air_quality(waqi_city)
    if w_result['success'] and w_result.get('forecast'):
        return {'forecasts': w_result['forecast']}, {'name': w_result.get('city', city_name)}, 'WAQI'

    return None, None, None


def _get_user_default_city(request):
    """获取当前用户的默认城市"""
    if request.user.is_authenticated:
        try:
            dc = request.user.profile.default_city
            if dc: return dc
        except Exception:
            pass
    return None


@login_required
def realtime_view(request):
    city = request.GET.get('city') or _get_user_default_city(request) or '上海'
    data, source = _get_city_air_data(city) if city else (None, None)
    error_msg = None if data else f'无法获取"{city}"的空气质量数据'
    weather_data = hefeng.get_city_weather(city) if data else None
    return render(request, 'hefeng/realtime.html', {
        'default_cities': DEFAULT_CITIES, 'selected_city': city,
        'data': data, 'data_source': source, 'error_msg': error_msg,
        'weather': weather_data,
    })


@login_required
def forecast_view(request):
    city = request.GET.get('city') or _get_user_default_city(request) or '上海'
    fc, ci, src = _get_city_forecast_data(city) if city else (None, None, None)
    error_msg = None if fc else f'无法获取"{city}"的预报数据'
    return render(request, 'hefeng/forecast.html', {
        'default_cities': DEFAULT_CITIES, 'selected_city': city,
        'forecast_data': fc, 'city_info': ci, 'data_source': src, 'error_msg': error_msg,
    })


def air_now_api(request):
    city = request.GET.get('city') or _get_user_default_city(request) or '上海'
    data, source = _get_city_air_data(city) if city else (None, None)
    return JsonResponse({'success': True, 'data': data, 'source': source} if data else
                        {'success': False, 'message': f'无法获取"{city}"的数据'})


def multi_city_api(request):
    cities = [c.strip() for c in request.GET.get('cities', '').split(',') if c.strip()][:6]
    results = []
    for city in cities:
        data, source = _get_city_air_data(city)
        if data and data['now_success']:
            results.append({'city': city, 'aqi': data['now']['aqi'],
                           'category': data['now']['category'],
                           'pm2p5': data['now']['pm2p5'], 'pm10': data['now']['pm10'],
                           'source': source, 'success': True})
        else:
            results.append({'city': city, 'success': False})
    return JsonResponse({'success': True, 'results': results})


def air_forecast_api(request):
    city = request.GET.get('city', '')
    fc, ci, src = _get_city_forecast_data(city) if city else (None, None, None)
    return JsonResponse({'success': True, 'data': fc, 'city': ci, 'source': src} if fc else
                        {'success': False, 'message': f'无法获取预报'})


def city_search_api(request):
    keyword = request.GET.get('keyword', '')
    if not keyword:
        return JsonResponse({'success': False, 'message': '请输入搜索关键词'})
    return JsonResponse(hefeng.city_lookup(keyword))
