from django.contrib import admin
from .models import AqiData


@admin.register(AqiData)
class AqiDataAdmin(admin.ModelAdmin):
    list_display = ['city', 'date', 'airQuality', 'AQI', 'PM25', 'PM10', 'So2', 'No2', 'Co', 'O3']
    list_filter = ['city', 'year', 'month', 'airQuality']
    search_fields = ['city']
    date_hierarchy = 'date'
    list_per_page = 50
