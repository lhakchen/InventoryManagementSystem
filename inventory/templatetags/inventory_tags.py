from django import template
from nepali_datetime import datetime as nepali_datetime

register = template.Library()

@register.filter
def nepali_date(value):
    """
    Convert English date to Nepali date
    Usage: {{ sale.sale_date|nepali_date }}
    Returns: "2081 Mangsir 22"
    """
    if not value:
        return ''
    
    try:
        nepali_date_obj = nepali_datetime.from_datetime_datetime(value)
        return nepali_date_obj.strftime('%Y %B %d')
    except:
        return str(value)
