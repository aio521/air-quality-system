/**
 * 空气质量公共工具 — AQI等级/颜色映射（JS端统一引用）
 * 与中国国标 GB 3095-2012 一致
 */
var AQI_LEVELS = [
    [0, 50, '优', '#009966', '空气质量令人满意，基本无空气污染'],
    [51, 100, '良', '#FFDE33', '空气质量可接受，少数敏感人群减少户外活动'],
    [101, 150, '轻度污染', '#FF9933', '易感人群症状有轻度加剧'],
    [151, 200, '中度污染', '#CC0033', '进一步加剧易感人群症状'],
    [201, 300, '重度污染', '#660099', '心脏病和肺病患者症状显著加剧'],
    [301, 9999, '严重污染', '#7E0023', '健康人群运动耐受力降低']
];

function getAQICategory(aqi) {
    for (var i = 0; i < AQI_LEVELS.length; i++) {
        if (aqi <= AQI_LEVELS[i][1]) {
            return {category: AQI_LEVELS[i][2], color: AQI_LEVELS[i][3], description: AQI_LEVELS[i][4]};
        }
    }
    return {category: '严重污染', color: '#7E0023', description: '健康人群运动耐受力降低'};
}

function getAQIColor(aqi) {
    for (var i = 0; i < AQI_LEVELS.length; i++) {
        if (aqi <= AQI_LEVELS[i][1]) return AQI_LEVELS[i][3];
    }
    return '#7E0023';
}

function getCat(aqi) {
    var cat = getAQICategory(aqi);
    return {name: cat.category, color: cat.color};
}
