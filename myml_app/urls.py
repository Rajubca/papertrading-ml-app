from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='ml_home'),
    path('predict/', views.predict_ajax, name='predict_ajax'),
    path('train/', views.train_model, name='train_model'),
    path('backtest/', views.backtest, name='backtest'),  # New backtest URL
    path('backtest/ajax/', views.backtest_ajax, name='backtest_ajax'),
]