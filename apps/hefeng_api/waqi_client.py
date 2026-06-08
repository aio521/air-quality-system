"""
WAQI (World Air Quality Index) 客户端
注册token: https://aqicn.org/data-platform/token/
"""
import requests
from django.conf import settings


class WaqiClient:
    """WAQI API 客户端"""

    def __init__(self):
        self.token = settings.WAQI_TOKEN
        self.base_url = settings.WAQI_BASE_URL

    def _get(self, path, params=None):
        url = f"{self.base_url}{path}"
        if params is None:
            params = {}
        params['token'] = self.token

        try:
            resp = requests.get(url, params=params, timeout=10)
            resp.raise_for_status()
            data = resp.json()
            if data.get('status') == 'ok':
                return {'success': True, 'data': data['data']}
            else:
                return {
                    'success': False,
                    'message': data.get('data', 'Unknown error'),
                }
        except Exception as e:
            return {'success': False, 'message': f'请求失败: {str(e)}'}

    def get_air_quality(self, city_name):
        """
        获取城市空气质量
        支持城市名（中文自动转英文/拼音）
        """
        # 中文城市名自动转换
        waqi_name = _city_to_waqi_name(city_name) if any('一' <= c <= '鿿' for c in city_name) else city_name
        result = self._get(f'/feed/{waqi_name}/')

        if result['success']:
            data = result['data']
            iaqi = data.get('iaqi', {})

            aqi_val = self._parse_aqi(data.get('aqi', 0))
            return {
                'success': True,
                'city': data.get('city', {}).get('name', city_name),
                'aqi': aqi_val,
                'level': self._aqi_to_level(aqi_val),
                'category': self._aqi_to_category(aqi_val),
                'pm2p5': float(iaqi.get('pm25', {}).get('v', 0)) if iaqi.get('pm25') else 0,
                'pm10': float(iaqi.get('pm10', {}).get('v', 0)) if iaqi.get('pm10') else 0,
                'so2': float(iaqi.get('so2', {}).get('v', 0)) if iaqi.get('so2') else 0,
                'no2': float(iaqi.get('no2', {}).get('v', 0)) if iaqi.get('no2') else 0,
                'co': float(iaqi.get('co', {}).get('v', 0)) if iaqi.get('co') else 0,
                'o3': float(iaqi.get('o3', {}).get('v', 0)) if iaqi.get('o3') else 0,
                'primary': '',  # WAQI doesn't provide primary pollutant
                'pub_time': data.get('time', {}).get('s', ''),
                'station_name': data.get('attributions', [{}])[0].get('name', '') if data.get('attributions') else '',
                'update_time': data.get('time', {}).get('iso', ''),
                'lat': data.get('city', {}).get('geo', [0, 0])[0],
                'lon': data.get('city', {}).get('geo', [0, 0])[1],
                'forecast': self._parse_forecast(data.get('forecast', {}).get('daily', {})),
            }
        return result

    def _parse_forecast(self, daily):
        """解析WAQI预报数据"""
        if not daily:
            return []

        forecasts = []
        for pollutant, values in daily.items():
            for item in values:
                day = item.get('day', '')
                # 查找是否已有该日期的记录
                existing = next((f for f in forecasts if f['date'] == day), None)
                if existing:
                    if pollutant == 'pm25':
                        existing['pm2p5'] = int(item.get('avg', 0))
                    elif pollutant == 'pm10':
                        existing['pm10'] = int(item.get('avg', 0))
                    elif pollutant == 'o3':
                        existing['o3'] = int(item.get('avg', 0))
                else:
                    entry = {
                        'date': day,
                        'aqi': 0, 'level': '', 'category': '', 'primary': '',
                        'pm2p5': 0, 'pm10': 0, 'so2': 0, 'no2': 0, 'co': 0, 'o3': 0,
                    }
                    if pollutant == 'pm25':
                        entry['pm2p5'] = int(item.get('avg', 0))
                    elif pollutant == 'pm10':
                        entry['pm10'] = int(item.get('avg', 0))
                    elif pollutant == 'o3':
                        entry['o3'] = int(item.get('avg', 0))
                    forecasts.append(entry)

        # 估算AQI（基于PM2.5）
        for f in forecasts:
            if f['pm2p5'] > 0:
                f['aqi'] = self._pm25_to_aqi(f['pm2p5'])
                f['category'] = self._aqi_to_category(f['aqi'])
                f['level'] = self._aqi_to_level(f['aqi'])

        return forecasts[:5]  # 最多5天

    def _parse_aqi(self, val):
        """安全解析AQI值，处理 '-' 等异常值"""
        try:
            v = int(val)
            return v if v > 0 else 0
        except (ValueError, TypeError):
            return 0

    def _aqi_to_level(self, aqi):
        from apps.aqi.aqi_utils import aqi_to_level
        return aqi_to_level(aqi)

    def _aqi_to_category(self, aqi):
        from apps.aqi.aqi_utils import aqi_to_category
        return aqi_to_category(aqi)

    def _pm25_to_aqi(self, pm25):
        from apps.aqi.aqi_utils import pm25_to_aqi
        return pm25_to_aqi(pm25)


# 城市名映射：中文 → WAQI 英文名（覆盖116个主要城市）
CITY_MAP = {
    '上海': 'shanghai', '北京': 'beijing', '广州': 'guangzhou',
    '深圳': 'shenzhen', '成都': 'chengdu', '杭州': 'hangzhou',
    '南京': 'nanjing', '武汉': 'wuhan', '重庆': 'chongqing',
    '西安': 'xian', '合肥': 'hefei', '天津': 'tianjin',
    '苏州': 'suzhou', '宁波': 'ningbo', '温州': 'wenzhou',
    '常州': 'changzhou', '嘉兴': 'jiaxing', '绍兴': 'shaoxing',
    '马鞍山': 'maanshan', '安庆': 'anqing', '亳州': 'bozhou',
    '湖州': 'huzhou', '长沙': 'changsha', '郑州': 'zhengzhou',
    '济南': 'jinan', '青岛': 'qingdao', '大连': 'dalian',
    '厦门': 'xiamen', '福州': 'fuzhou', '昆明': 'kunming',
    '贵阳': 'guiyang', '南宁': 'nanning', '海口': 'haikou',
    '拉萨': 'lhasa', '银川': 'yinchuan', '兰州': 'lanzhou',
    '西宁': 'xining', '乌鲁木齐': 'urumqi', '哈尔滨': 'haerbin',
    '长春': 'changchun', '沈阳': 'shenyang', '呼和浩特': 'hohhot',
    '石家庄': 'shijiazhuang', '太原': 'taiyuan', '南昌': 'nanchang',
    '佛山': 'foshan', '东莞': 'dongguan', '珠海': 'zhuhai',
    '汕头': 'shantou', '湛江': 'zhanjiang', '中山': 'zhongshan',
    '惠州': 'huizhou', '江门': 'jiangmen', '肇庆': 'zhaoqing',
    '清远': 'qingyuan', '无锡': 'wuxi', '南通': 'nantong',
    '徐州': 'xuzhou', '扬州': 'yangzhou', '镇江': 'zhenjiang',
    '盐城': 'yancheng', '淮安': 'huaian', '连云港': 'lianyungang',
    '台州': 'taizhou', '金华': 'jinhua', '芜湖': 'wuhu',
    '蚌埠': 'bengbu', '泉州': 'quanzhou', '莆田': 'putian',
    '漳州': 'zhangzhou', '九江': 'jiujiang', '烟台': 'yantai',
    '威海': 'weihai', '潍坊': 'weifang', '淄博': 'zibo',
    '临沂': 'linyi', '济宁': 'jining', '泰安': 'taian',
    '洛阳': 'luoyang', '开封': 'kaifeng', '南阳': 'nanyang',
    '宜昌': 'yichang', '襄阳': 'xiangyang', '黄石': 'huangshi',
    '荆州': 'jingzhou', '株洲': 'zhuzhou', '湘潭': 'xiangtan',
    '岳阳': 'yueyang', '桂林': 'guilin', '柳州': 'liuzhou',
    '北海': 'beihai', '三亚': 'sanya', '绵阳': 'mianyang',
    '德阳': 'deyang', '宜宾': 'yibin', '泸州': 'luzhou',
    '南充': 'nanchong', '遵义': 'zunyi', '大理': 'dali',
    '丽江': 'lijiang', '曲靖': 'qujing', '咸阳': 'xianyang',
    '宝鸡': 'baoji', '延安': 'yanan', '天水': 'tianshui',
    '香港': 'hongkong', '澳门': 'macau',
    '伊犁': 'yili', '伊宁': 'yili', '阿里': 'ali',
    '阿克苏': 'akesu', '喀什': 'kashgar', '日喀则': 'shigatse',
    '吐鲁番': 'turpan', '哈密': 'hami', '昌吉': 'changji',
    '克拉玛依': 'kelamayi', '石河子': 'shihezi', '库尔勒': 'korla',
    '和田': 'hetian', '塔城': 'tacheng', '阿勒泰': 'aletai',
    '博乐': 'bole', '昌都': 'changdu', '林芝': 'linzhi',
    '山南': 'shannan', '那曲': 'naqu',
}

def _city_to_waqi_name(city_name):
    """将中文城市名转为 WAQI 查询名"""
    if city_name in CITY_MAP:
        return CITY_MAP[city_name]
    # 自动拼音转换（覆盖所有中文城市名）
    try:
        from pypinyin import lazy_pinyin
        name = ''.join(lazy_pinyin(city_name))
        if name != city_name:
            return name
    except ImportError:
        pass
    return city_name.lower().replace(' ', '-')

waqi = WaqiClient()
