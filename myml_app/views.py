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