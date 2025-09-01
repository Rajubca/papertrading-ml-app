from django.shortcuts import render, redirect
from django.http import JsonResponse
from django.contrib import messages
from .ml_models import IndianStockPredictor
import json

from django.shortcuts import render, redirect
from django.http import JsonResponse
from django.contrib import messages
from .ml_models import IndianStockPredictor
import json

def format_number(value, decimals=2):
    """Format number with commas and decimal places"""
    try:
        if isinstance(value, float):
            return f"{value:,.{decimals}f}"
        elif isinstance(value, int):
            return f"{value:,}"
        else:
            return str(value)
    except (ValueError, TypeError):
        return value

def home(request):
    """Home page with prediction form for Indian stocks"""
    predictor = IndianStockPredictor()
    prediction = None
    popular_stocks = predictor.get_popular_indian_stocks()
    
    if request.method == 'POST':
        symbol = request.POST.get('symbol', 'RELIANCE').upper()
        if not symbol.endswith('.NS'):
            symbol += '.NS'
        
        try:
            if 'train' in request.POST:
                train_acc, test_acc, feature_importance = predictor.train_model(symbol)
                if train_acc is not None:
                    messages.success(
                        request, 
                        f'Model trained for {symbol.replace(".NS", "")}! '
                        f'Train Accuracy: {train_acc:.2%}, Test Accuracy: {test_acc:.2%}'
                    )
                    # Log feature importance
                    print("Feature Importance:", feature_importance)
                else:
                    messages.error(request, 'Failed to train model. Not enough data.')
            
            elif 'predict' in request.POST:
                prediction = predictor.predict_next_day(symbol)
                if 'error' in prediction:
                    messages.error(request, prediction['error'])
                else:
                    # Format numbers for display
                    prediction['confidence'] = format_number(prediction['confidence'], 1)
                    prediction['current_price'] = format_number(prediction['current_price'], 2)
                    prediction['price_change'] = format_number(prediction['price_change'], 2)
                    prediction['rsi'] = format_number(prediction['rsi'], 1)
                    prediction['volume'] = format_number(prediction['volume'])
                
        except Exception as e:
            messages.error(request, f'Error: {str(e)}')
    
    return render(request, 'myml_app/home.html', {
        'prediction': prediction,
        'default_symbol': 'RELIANCE',
        'popular_stocks': popular_stocks
    })

# ... rest of the views remain the same ...
def predict_ajax(request):
    """AJAX endpoint for predictions"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            symbol = data.get('symbol', 'RELIANCE')
            if not symbol.endswith('.NS'):
                symbol += '.NS'
            
            predictor = IndianStockPredictor()
            result = predictor.predict_next_day(symbol)
            
            return JsonResponse({
                'success': True,
                'result': result
            })
        except Exception as e:
            return JsonResponse({
                'success': False,
                'error': str(e)
            })
    
    return JsonResponse({'success': False, 'error': 'Invalid request'})

def train_model(request):
    """Train model endpoint"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            symbol = data.get('symbol', 'RELIANCE')
            if not symbol.endswith('.NS'):
                symbol += '.NS'
            
            predictor = IndianStockPredictor()
            train_acc, test_acc, feature_importance = predictor.train_model(symbol)
            
            if train_acc is not None:
                return JsonResponse({
                    'success': True,
                    'train_accuracy': train_acc,
                    'test_accuracy': test_acc,
                    'feature_importance': feature_importance
                })
            else:
                return JsonResponse({
                    'success': False,
                    'error': 'Not enough data to train model'
                })
                
        except Exception as e:
            return JsonResponse({
                'success': False,
                'error': str(e)
            })
    
    return JsonResponse({'success': False, 'error': 'Invalid request'})
def backtest(request):
    """Backtesting view"""
    predictor = IndianStockPredictor()
    backtest_results = None
    performance_metrics = None
    
    if request.method == 'POST':
        symbol = request.POST.get('symbol', 'RELIANCE').upper()
        if not symbol.endswith('.NS'):
            symbol += '.NS'
        
        try:
            # First train the model
            train_acc, test_acc, _ = predictor.train_model(symbol)
            
            if train_acc is not None:
                # Run backtest
                backtest_results = predictor.backtest_strategy(symbol)
                
                # Get performance metrics
                performance_metrics = predictor.calculate_performance_metrics(symbol)
                
                messages.success(
                    request, 
                    f'Backtest completed for {symbol.replace(".NS", "")}! '
                    f'Train Accuracy: {train_acc:.2%}, Test Accuracy: {test_acc:.2%}'
                )
            else:
                messages.error(request, 'Failed to train model for backtesting.')
                
        except Exception as e:
            messages.error(request, f'Backtesting error: {str(e)}')
    
    popular_stocks = predictor.get_popular_indian_stocks()
    
    return render(request, 'myml_app/backtest.html', {
        'backtest_results': backtest_results,
        'performance_metrics': performance_metrics,
        'popular_stocks': popular_stocks,
        'default_symbol': 'RELIANCE'
    })

def backtest_ajax(request):
    """AJAX endpoint for backtesting"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            symbol = data.get('symbol', 'RELIANCE')
            if not symbol.endswith('.NS'):
                symbol += '.NS'
            
            predictor = IndianStockPredictor()
            
            # Train model first
            train_acc, test_acc, _ = predictor.train_model(symbol)
            if train_acc is None:
                return JsonResponse({'success': False, 'error': 'Model training failed'})
            
            # Run backtest
            results = predictor.backtest_strategy(symbol)
            
            # Get performance metrics
            metrics = predictor.calculate_performance_metrics(symbol)
            
            return JsonResponse({
                'success': True,
                'backtest_results': results,
                'performance_metrics': metrics,
                'train_accuracy': train_acc,
                'test_accuracy': test_acc
            })
            
        except Exception as e:
            return JsonResponse({'success': False, 'error': str(e)})
    
    return JsonResponse({'success': False, 'error': 'Invalid request'})

from .database_utils import db_connector
from .ml_models import MySQLStockPredictor

def database_dashboard(request):
    """Dashboard showing database information"""
    db_tables = db_connector.get_table_list()
    available_symbols = []
    
    predictor = MySQLStockPredictor()
    if hasattr(predictor, 'get_available_symbols'):
        available_symbols = predictor.get_available_symbols()
    
    # Get sample data counts
    table_stats = []
    for table in db_tables[:5]:  # First 5 tables
        try:
            count_query = f"SELECT COUNT(*) FROM {table}"
            result, _ = db_connector.execute_query(count_query)
            table_stats.append({'name': table, 'count': result[0][0] if result else 0})
        except:
            table_stats.append({'name': table, 'count': 'N/A'})
    
    return render(request, 'myml_app/database_dashboard.html', {
        'db_tables': db_tables,
        'available_symbols': available_symbols,
        'table_stats': table_stats,
        'db_connected': db_connector.connection is not None
    })

def table_data(request, table_name):
    """View data from a specific table"""
    page = int(request.GET.get('page', 1))
    per_page = 50
    offset = (page - 1) * per_page
    
    # Get table data
    query = f"SELECT * FROM {table_name} LIMIT %s OFFSET %s"
    results, columns = db_connector.execute_query(query, (per_page, offset))
    
    # Get total count
    count_query = f"SELECT COUNT(*) FROM {table_name}"
    total_count, _ = db_connector.execute_query(count_query)
    total_count = total_count[0][0] if total_count else 0
    
    return render(request, 'myml_app/table_data.html', {
        'table_name': table_name,
        'columns': columns,
        'data': results,
        'page': page,
        'total_pages': (total_count + per_page - 1) // per_page,
        'total_count': total_count
    })