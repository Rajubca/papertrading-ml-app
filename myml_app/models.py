from django.db import models

class IndianStock(models.Model):
    symbol = models.CharField(max_length=20, unique=True)
    company_name = models.CharField(max_length=200)
    sector = models.CharField(max_length=100, blank=True)
    is_active = models.BooleanField(default=True)
    
    def __str__(self):
        return f"{self.symbol} - {self.company_name}"

class StockPrice(models.Model):
    stock = models.ForeignKey(IndianStock, on_delete=models.CASCADE)
    date = models.DateField()
    open = models.DecimalField(max_digits=12, decimal_places=2)
    high = models.DecimalField(max_digits=12, decimal_places=2)
    low = models.DecimalField(max_digits=12, decimal_places=2)
    close = models.DecimalField(max_digits=12, decimal_places=2)
    volume = models.BigIntegerField()
    
    class Meta:
        unique_together = ('stock', 'date')
        ordering = ['-date']
    
    def __str__(self):
        return f"{self.stock.symbol} - {self.date}"

class TechnicalIndicator(models.Model):
    stock = models.ForeignKey(IndianStock, on_delete=models.CASCADE)
    date = models.DateField()
    rsi = models.FloatField(null=True, blank=True)
    macd = models.FloatField(null=True, blank=True)
    moving_avg_20 = models.FloatField(null=True, blank=True)
    moving_avg_50 = models.FloatField(null=True, blank=True)
    bollinger_upper = models.FloatField(null=True, blank=True)
    bollinger_lower = models.FloatField(null=True, blank=True)
    
    class Meta:
        unique_together = ('stock', 'date')

# Example models - adjust based on your actual table structure
class StockData(models.Model):
    symbol = models.CharField(max_length=20)
    date = models.DateField()
    open_price = models.DecimalField(max_digits=10, decimal_places=2)
    high_price = models.DecimalField(max_digits=10, decimal_places=2)
    low_price = models.DecimalField(max_digits=10, decimal_places=2)
    close_price = models.DecimalField(max_digits=10, decimal_places=2)
    volume = models.BigIntegerField()
    
    class Meta:
        db_table = 'your_stock_data_table'  # Your actual table name
        unique_together = ('symbol', 'date')
    
    def __str__(self):
        return f"{self.symbol} - {self.date}"

class TechnicalIndicators(models.Model):
    symbol = models.CharField(max_length=20)
    date = models.DateField()
    rsi = models.DecimalField(max_digits=6, decimal_places=2)
    macd = models.DecimalField(max_digits=10, decimal_places=4)
    moving_avg_20 = models.DecimalField(max_digits=10, decimal_places=2)
    moving_avg_50 = models.DecimalField(max_digits=10, decimal_places=2)
    bollinger_upper = models.DecimalField(max_digits=10, decimal_places=2)
    bollinger_lower = models.DecimalField(max_digits=10, decimal_places=2)
    
    class Meta:
        db_table = 'your_indicators_table'  # Your actual table name
        unique_together = ('symbol', 'date')

class TradingSignals(models.Model):
    symbol = models.CharField(max_length=20)
    signal_date = models.DateField()
    signal_type = models.CharField(max_length=10)  # BUY/SELL/HOLD
    confidence = models.DecimalField(max_digits=5, decimal_places=2)
    strategy_name = models.CharField(max_length=100)
    
    class Meta:
        db_table = 'your_signals_table'  # Your actual table name