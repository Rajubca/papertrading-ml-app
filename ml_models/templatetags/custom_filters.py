from django import template

register = template.Library()

@register.filter
def intcomma(value):
    """Format number with commas"""
    try:
        return f"{int(value):,}"
    except (ValueError, TypeError):
        return value

@register.filter
def floatformat(value, digits=2):
    """Format float with specific decimal places"""
    try:
        return f"{float(value):.{digits}f}"
    except (ValueError, TypeError):
        return value