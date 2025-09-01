from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='ml_home'),
    path('predict/', views.predict_ajax, name='predict_ajax'),
    path('train/', views.train_model, name='train_model'),
    path('backtest/', views.backtest, name='backtest'),
    path('database/', views.database_dashboard, name='database_dashboard'),
    path('database/table/<str:table_name>/', views.table_data, name='table_data'),
]