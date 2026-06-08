from django.db import models


class AqiData(models.Model):
    """空气质量数据表 (对应文档中的 aqi_data 表)"""
    city = models.CharField(max_length=50, verbose_name='城市')
    date = models.DateField(verbose_name='日期')
    airQuality = models.CharField(max_length=20, verbose_name='空气质量等级')
    AQI = models.IntegerField(verbose_name='空气质量指数')
    rank = models.CharField(max_length=10, blank=True, null=True, verbose_name='排名')
    PM25 = models.FloatField(verbose_name='PM2.5')
    PM10 = models.FloatField(verbose_name='PM10')
    So2 = models.FloatField(verbose_name='二氧化硫')
    No2 = models.FloatField(verbose_name='二氧化氮')
    Co = models.FloatField(verbose_name='一氧化碳')
    O3 = models.FloatField(verbose_name='臭氧')
    year = models.IntegerField(verbose_name='年份')
    month = models.IntegerField(verbose_name='月份')
    is_synthetic = models.BooleanField(default=False, verbose_name='是否合成数据')

    class Meta:
        db_table = 'aqi_data'
        verbose_name = '空气质量数据'
        verbose_name_plural = verbose_name
        ordering = ['-date']
        constraints = [
            models.UniqueConstraint(fields=['city', 'date'], name='unique_city_date'),
        ]
        indexes = [
            models.Index(fields=['city', 'date']),
            models.Index(fields=['year', 'month']),
            models.Index(fields=['airQuality'], name='idx_aqi_quality'),
            models.Index(fields=['date'], name='idx_aqi_date'),
            models.Index(fields=['AQI'], name='idx_aqi_aqi'),
        ]

    def __str__(self):
        return f'{self.city} - {self.date} - AQI:{self.AQI}'
