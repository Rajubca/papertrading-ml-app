# In trading/admin.py
from django.contrib import admin
from .models import IndianStock, StockPrice, TechnicalIndicator

@admin.register(IndianStock)
class IndianStockAdmin(admin.ModelAdmin):
    list_display = ('symbol', 'company_name', 'sector', 'is_active')
    search_fields = ('symbol', 'company_name')
    list_filter = ('sector', 'is_active')

@admin.register(StockPrice)
class StockPriceAdmin(admin.ModelAdmin):
    list_display = ('stock', 'date', 'close', 'volume')
    list_filter = ('date', 'stock')
    date_hierarchy = 'date'

@admin.register(TechnicalIndicator)
class TechnicalIndicatorAdmin(admin.ModelAdmin):
    list_display = ('stock', 'date', 'rsi', 'macd')
    list_filter = ('date', 'stock')