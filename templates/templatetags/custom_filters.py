from django import template

register = template.Library()


@register.filter
def get_item(dictionary, key):
    """获取字典中的值"""
    return dictionary.get(key)


@register.filter
def nurse_shift(schedules, nurse_id):
    """获取护士某天的班次"""
    return schedules.get(nurse_id, '')


@register.filter
def weekday_name(weekday):
    """将数字星期转换为中文"""
    names = ['周日', '周一', '周二', '周三', '周四', '周五', '周六']
    return names[int(weekday)]


@register.simple_tag
def add_days(date, days):
    """日期加天数"""
    from datetime import timedelta
    return date + timedelta(days=days)
