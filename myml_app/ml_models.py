import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, confusion_matrix
import yfinance as yf
import pickle
from datetime import datetime, timedelta
import os
from django.conf import settings
import warnings
warnings.filterwarnings('ignore')

class IndianStockPredictor:
    def __init__(self):
        self.model = None
        self.scaler = StandardScaler()
        self.model_path = os.path.join(settings.ML_MODELS_ROOT, 'indian_stock_predictor.pkl')
        self.scaler_path = os.path.join(settings.ML_MODELS_ROOT, 'indian_scaler.pkl')
        
    def fetch_nse_data(self, symbol, start_date, end_date):
        """Fetch data from NSE using yfinance"""
        try:
            # For NSE symbols, we need to add '.NS' for yfinance
            if not symbol.endswith('.NS'):
                symbol += '.NS'
            
            stock = yf.Ticker(symbol)
            df = stock.history(start=start_date, end=end_date)
            
            if df.empty:
                print(f"No data found for {symbol}")
                return None
                
            return df
        except Exception as e:
            print(f"Error fetching data for {symbol}: {e}")
            return None
    
    def clean_data(self, df):
        """Clean the dataframe by handling missing values, infinity, and extreme values"""
        df = df.copy()
        
        # Handle missing values
        df = df.dropna()
        
        # Replace infinity and extreme values with NaN
        df = df.replace([np.inf, -np.inf], np.nan)
        
        # Drop rows with any remaining NaN values
        df = df.dropna()
        
        # Remove extreme outliers (beyond 3 standard deviations)
        numeric_cols = df.select_dtypes(include=[np.number]).columns
        for col in numeric_cols:
            if col not in ['Volume', 'Open', 'High', 'Low', 'Close']:
                continue
                
            mean = df[col].mean()
            std = df[col].std()
            if std > 0:  # Avoid division by zero
                df = df[(df[col] >= mean - 3*std) & (df[col] <= mean + 3*std)]
        
        return df
    
    def create_features(self, df):
        """Create technical indicators for Indian market with robust error handling"""
        if df is None or len(df) < 50:  # Need enough data for indicators
            return None
        
        df = self.clean_data(df)
        if df is None or len(df) == 0:
            return None
        
        try:
            # Price movements (in rupees)
            df['price_change'] = df['Close'].pct_change().replace([np.inf, -np.inf], np.nan)
            df['volume_change'] = df['Volume'].pct_change().replace([np.inf, -np.inf], np.nan)
            
            # Moving averages (common in Indian technical analysis)
            df['ma_5'] = df['Close'].rolling(window=5, min_periods=1).mean()
            df['ma_10'] = df['Close'].rolling(window=10, min_periods=1).mean()
            df['ma_20'] = df['Close'].rolling(window=20, min_periods=1).mean()
            df['ma_50'] = df['Close'].rolling(window=50, min_periods=1).mean()
            
            # Moving average ratios with error handling
            df['ma_5_20_ratio'] = np.where(df['ma_20'] != 0, df['ma_5'] / df['ma_20'], 1)
            df['ma_10_50_ratio'] = np.where(df['ma_50'] != 0, df['ma_10'] / df['ma_50'], 1)
            
            # Volatility (standard deviation)
            df['volatility_20'] = df['Close'].rolling(window=20, min_periods=1).std()
            
            # RSI (Relative Strength Index) with robust calculation
            delta = df['Close'].diff()
            gain = (delta.where(delta > 0, 0)).rolling(window=14, min_periods=1).mean()
            loss = (-delta.where(delta < 0, 0)).rolling(window=14, min_periods=1).mean()
            
            # Handle division by zero in RSI calculation
            rs = np.where(loss != 0, gain / loss, 1)
            df['rsi'] = 100 - (100 / (1 + rs))
            
            # Limit RSI to reasonable range
            df['rsi'] = df['rsi'].clip(0, 100)
            
            # MACD (Moving Average Convergence Divergence)
            exp12 = df['Close'].ewm(span=12, adjust=False, min_periods=1).mean()
            exp26 = df['Close'].ewm(span=26, adjust=False, min_periods=1).mean()
            df['macd'] = exp12 - exp26
            df['macd_signal'] = df['macd'].ewm(span=9, adjust=False, min_periods=1).mean()
            df['macd_histogram'] = df['macd'] - df['macd_signal']
            
            # Bollinger Bands
            df['bb_middle'] = df['Close'].rolling(window=20, min_periods=1).mean()
            bb_std = df['Close'].rolling(window=20, min_periods=1).std()
            df['bb_upper'] = df['bb_middle'] + (bb_std * 2)
            df['bb_lower'] = df['bb_middle'] - (bb_std * 2)
            
            # Bollinger Band percentage with error handling
            bb_range = df['bb_upper'] - df['bb_lower']
            df['bb_percentage'] = np.where(bb_range != 0, (df['Close'] - df['bb_lower']) / bb_range, 0.5)
            df['bb_percentage'] = df['bb_percentage'].clip(0, 1)
            
            # Target: 1 if next day price increases by more than 0.5%, 0 otherwise
            df['next_day_return'] = df['Close'].pct_change().shift(-1)
            df['target'] = (df['next_day_return'] > 0.005).astype(int)
            
            # Drop any remaining NaN values
            df = df.dropna()
            
            # Final check for infinity or extreme values
            numeric_cols = df.select_dtypes(include=[np.number]).columns
            for col in numeric_cols:
                df = df[~df[col].isin([np.inf, -np.inf])]
                df = df[df[col].notna()]
            
            return df
            
        except Exception as e:
            print(f"Error creating features: {e}")
            return None
    
    def prepare_data(self, symbol='RELIANCE.NS', days=365):
        """Prepare training data for Indian stock with robust error handling"""
        end_date = datetime.now()
        start_date = end_date - timedelta(days=days)
        
        df = self.fetch_nse_data(symbol, start_date, end_date)
        if df is None or len(df) == 0:
            print(f"No data available for {symbol}")
            return None, None, None
        
        df = self.create_features(df)
        if df is None or len(df) == 0:
            print(f"Could not create features for {symbol}")
            return None, None, None
        
        try:
            # Features selection for Indian market
            features = [
                'price_change', 'volume_change', 'ma_5_20_ratio', 'ma_10_50_ratio',
                'volatility_20', 'rsi', 'macd', 'macd_histogram', 'bb_percentage'
            ]
            
            # Ensure all features exist in dataframe
            available_features = [f for f in features if f in df.columns]
            
            if len(available_features) < 5:  # Need minimum features
                print(f"Insufficient features for {symbol}")
                return None, None, None
            
            X = df[available_features]
            y = df['target']
            
            # Final check for any remaining issues
            if X.isnull().any().any() or y.isnull().any():
                print(f"NaN values found in features/target for {symbol}")
                return None, None, None
                
            return X, y, df
            
        except Exception as e:
            print(f"Error preparing data for {symbol}: {e}")
            return None, None, None
    
    def train_model(self, symbol='RELIANCE.NS'):
        """Train the ML model for Indian stock with robust error handling"""
        X, y, _ = self.prepare_data(symbol)
        
        if X is None or y is None or len(X) < 50:  # Need minimum samples
            return None, None, "Not enough data to train model"
        
        try:
            # Split data
            X_train, X_test, y_train, y_test = train_test_split(
                X, y, test_size=0.2, random_state=42, shuffle=False
            )
            
            if len(X_train) == 0 or len(X_test) == 0:
                return None, None, "Insufficient data after split"
            
            # Scale features with robust scaler
            X_train_scaled = self.scaler.fit_transform(X_train)
            X_test_scaled = self.scaler.transform(X_test)
            
            # Check for any infinity or NaN in scaled data
            if (np.isinf(X_train_scaled).any() or np.isnan(X_train_scaled).any() or
                np.isinf(X_test_scaled).any() or np.isnan(X_test_scaled).any()):
                return None, None, "Data contains invalid values after scaling"
            
            # Train model with parameters tuned for financial data
            self.model = RandomForestClassifier(
                n_estimators=100,  # Reduced for faster training
                max_depth=8,
                min_samples_split=5,
                min_samples_leaf=2,
                random_state=42,
                class_weight='balanced'
            )
            self.model.fit(X_train_scaled, y_train)
            
            # Evaluate
            train_acc = accuracy_score(y_train, self.model.predict(X_train_scaled))
            test_acc = accuracy_score(y_test, self.model.predict(X_test_scaled))
            
            # Feature importance
            feature_importance = dict(zip(X.columns, self.model.feature_importances_))
            
            # Save model and scaler
            self.save_model()
            
            return train_acc, test_acc, feature_importance
            
        except Exception as e:
            print(f"Error training model for {symbol}: {e}")
            return None, None, f"Training error: {str(e)}"
    
    def predict_next_day(self, symbol='RELIANCE.NS'):
        """Predict next day movement for Indian stock with error handling"""
        try:
            X, y, df = self.prepare_data(symbol)
            
            if X is None or len(X) == 0:
                return {"error": "Not enough data for prediction"}
            
            if self.model is None:
                self.load_model()
            
            if self.model is None:
                return {"error": "Model not trained yet"}
            
            # Get latest data point
            latest_data = X.iloc[-1:].copy()
            latest_scaled = self.scaler.transform(latest_data)
            
            # Check for invalid values in scaled data
            if np.isinf(latest_scaled).any() or np.isnan(latest_scaled).any():
                return {"error": "Invalid values in prediction data"}
            
            prediction = self.model.predict(latest_scaled)[0]
            probability = self.model.predict_proba(latest_scaled)[0]
            
            # Get additional market context
            current_price = float(df['Close'].iloc[-1])
            previous_close = float(df['Close'].iloc[-2]) if len(df) > 1 else current_price
            price_change_pct = ((current_price - previous_close) / previous_close) * 100
            
            return {
                'symbol': symbol.replace('.NS', ''),
                'prediction': 'BUY' if prediction == 1 else 'SELL',
                'confidence': float(max(probability)) * 100,
                'current_price': current_price,
                'price_change': price_change_pct,
                'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                'rsi': float(df['rsi'].iloc[-1]) if 'rsi' in df.columns else 50,
                'volume': int(df['Volume'].iloc[-1]) if 'Volume' in df.columns else 0
            }
            
        except Exception as e:
            print(f"Error predicting for {symbol}: {e}")
            return {"error": f"Prediction error: {str(e)}"}
    
    def backtest_strategy(self, symbol='RELIANCE.NS', initial_capital=100000, 
                         commission=0.001, stop_loss=0.05, take_profit=0.08):
        """Backtest the trading strategy with risk management"""
        try:
            X, y, df = self.prepare_data(symbol)
            if X is None or len(X) < 100:
                return {"error": "Not enough data for backtesting"}
            
            if self.model is None:
                self.load_model()
            if self.model is None:
                return {"error": "Model not trained yet"}
            
            # Scale features
            X_scaled = self.scaler.transform(X)
            
            # Get predictions
            predictions = self.model.predict(X_scaled)
            probabilities = self.model.predict_proba(X_scaled)
            
            # Initialize backtest variables
            capital = initial_capital
            position = 0
            trades = []
            equity_curve = []
            in_position = False
            entry_price = 0
            stop_loss_price = 0
            take_profit_price = 0
            
            # Backtest loop
            for i in range(len(df)):
                current_price = df['Close'].iloc[i]
                current_date = df.index[i]
                confidence = max(probabilities[i]) if i < len(probabilities) else 0
                
                equity_curve.append({
                    'date': current_date,
                    'capital': capital,
                    'price': current_price,
                    'position': position
                })
                
                if in_position:
                    # Check exit conditions
                    if current_price <= stop_loss_price:
                        # Stop loss hit
                        capital = position * current_price * (1 - commission)
                        trades.append({
                            'type': 'SELL',
                            'date': current_date,
                            'price': current_price,
                            'reason': 'Stop Loss',
                            'pnl': (current_price - entry_price) / entry_price * 100
                        })
                        position = 0
                        in_position = False
                        
                    elif current_price >= take_profit_price:
                        # Take profit hit
                        capital = position * current_price * (1 - commission)
                        trades.append({
                            'type': 'SELL',
                            'date': current_date,
                            'price': current_price,
                            'reason': 'Take Profit',
                            'pnl': (current_price - entry_price) / entry_price * 100
                        })
                        position = 0
                        in_position = False
                        
                    elif predictions[i] == 0:  # Sell signal
                        capital = position * current_price * (1 - commission)
                        trades.append({
                            'type': 'SELL',
                            'date': current_date,
                            'price': current_price,
                            'reason': 'Model Signal',
                            'pnl': (current_price - entry_price) / entry_price * 100
                        })
                        position = 0
                        in_position = False
                
                else:
                    # Check entry conditions
                    if predictions[i] == 1 and confidence > 0.6:  # Buy signal with confidence
                        position = capital / current_price
                        capital = 0
                        entry_price = current_price
                        stop_loss_price = entry_price * (1 - stop_loss)
                        take_profit_price = entry_price * (1 + take_profit)
                        in_position = True
                        
                        trades.append({
                            'type': 'BUY',
                            'date': current_date,
                            'price': current_price,
                            'reason': 'Model Signal',
                            'confidence': confidence * 100
                        })
            
            # Calculate performance metrics
            final_capital = capital + (position * df['Close'].iloc[-1] * (1 - commission))
            total_return = (final_capital - initial_capital) / initial_capital
            
            # Buy and hold comparison
            buy_hold_return = (df['Close'].iloc[-1] - df['Close'].iloc[0]) / df['Close'].iloc[0]
            
            # Win rate
            winning_trades = [t for t in trades if t.get('pnl', 0) > 0]
            win_rate = len(winning_trades) / len(trades) if trades else 0
            
            return {
                'initial_capital': initial_capital,
                'final_capital': final_capital,
                'total_return': total_return * 100,
                'buy_hold_return': buy_hold_return * 100,
                'total_trades': len(trades),
                'win_rate': win_rate * 100,
                'trades': trades[-10:],  # Last 10 trades
                'symbol': symbol.replace('.NS', '')
            }
            
        except Exception as e:
            print(f"Backtesting error: {e}")
            return {"error": f"Backtesting failed: {str(e)}"}
    
    def calculate_performance_metrics(self, symbol='RELIANCE.NS'):
        """Calculate various performance metrics"""
        try:
            X, y, df = self.prepare_data(symbol)
            if X is None:
                return {"error": "No data available"}
            
            if self.model is None:
                self.load_model()
            
            # Scale features and get predictions
            X_scaled = self.scaler.transform(X)
            predictions = self.model.predict(X_scaled)
            
            # Calculate accuracy
            accuracy = accuracy_score(y, predictions)
            
            # Precision, Recall, F1 for both classes
            precision = precision_score(y, predictions, zero_division=0)
            recall = recall_score(y, predictions, zero_division=0)
            f1 = f1_score(y, predictions, zero_division=0)
            
            # Confusion matrix
            cm = confusion_matrix(y, predictions)
            
            return {
                'accuracy': accuracy * 100,
                'precision': precision * 100,
                'recall': recall * 100,
                'f1_score': f1 * 100,
                'confusion_matrix': cm.tolist(),
                'total_samples': len(y),
                'buy_signals': sum(predictions),
                'sell_signals': len(predictions) - sum(predictions)
            }
            
        except Exception as e:
            print(f"Performance metrics error: {e}")
            return {"error": f"Metrics calculation failed: {str(e)}"}
    
    def save_model(self):
        """Save model to file"""
        try:
            with open(self.model_path, 'wb') as f:
                pickle.dump(self.model, f)
            with open(self.scaler_path, 'wb') as f:
                pickle.dump(self.scaler, f)
        except Exception as e:
            print(f"Error saving model: {e}")
    
    def load_model(self):
        """Load model from file"""
        try:
            if os.path.exists(self.model_path):
                with open(self.model_path, 'rb') as f:
                    self.model = pickle.load(f)
            if os.path.exists(self.scaler_path):
                with open(self.scaler_path, 'rb') as f:
                    self.scaler = pickle.load(f)
        except Exception as e:
            print(f"Error loading model: {e}")
            self.model = None
            self.scaler = StandardScaler()
    
    def get_popular_indian_stocks(self):
        """List of popular Indian stocks for the dropdown"""
        return [
            {'symbol': 'RELIANCE', 'name': 'Reliance Industries'},
            {'symbol': 'TCS', 'name': 'Tata Consultancy Services'},
            {'symbol': 'HDFCBANK', 'name': 'HDFC Bank'},
            {'symbol': 'INFY', 'name': 'Infosys'},
            {'symbol': 'ICICIBANK', 'name': 'ICICI Bank'},
            {'symbol': 'HINDUNILVR', 'name': 'Hindustan Unilever'},
            {'symbol': 'SBIN', 'name': 'State Bank of India'},
            {'symbol': 'BAJFINANCE', 'name': 'Bajaj Finance'},
            {'symbol': 'BHARTIARTL', 'name': 'Bharti Airtel'},
            {'symbol': 'ITC', 'name': 'ITC Limited'},
            {'symbol': 'KOTAKBANK', 'name': 'Kotak Mahindra Bank'},
            {'symbol': 'AXISBANK', 'name': 'Axis Bank'},
            {'symbol': 'ASIANPAINT', 'name': 'Asian Paints'},
            {'symbol': 'MARUTI', 'name': 'Maruti Suzuki'},
            {'symbol': 'HCLTECH', 'name': 'HCL Technologies'},
            {'symbol': 'TITAN', 'name': 'Titan Company'},
            {'symbol': 'WIPRO', 'name': 'Wipro'},
            {'symbol': 'ONGC', 'name': 'Oil & Natural Gas Corp'},
            {'symbol': 'NTPC', 'name': 'NTPC Limited'},
            {'symbol': 'SUNPHARMA', 'name': 'Sun Pharmaceutical'},
        ]
    
from .database_utils import db_connector
import pandas as pd
from datetime import datetime, timedelta

class MySQLStockPredictor:
    def __init__(self):
        self.db = db_connector
        self.model = None
        self.scaler = StandardScaler()
    
    def fetch_stock_data(self, symbol, start_date, end_date):
        """Fetch data from your MySQL database"""
        try:
            query = """
            SELECT date, open, high, low, close, volume
            FROM your_stock_data_table 
            WHERE symbol = %s AND date BETWEEN %s AND %s
            ORDER BY date
            """
            
            df = self.db.fetch_dataframe(query, (symbol, start_date, end_date))
            
            if df.empty:
                print(f"No data found for {symbol} in the specified date range")
                return None
            
            # Convert date column to datetime index
            df['date'] = pd.to_datetime(df['date'])
            df.set_index('date', inplace=True)
            
            return df
            
        except Exception as e:
            print(f"Error fetching data from MySQL: {e}")
            return None
    
    def get_available_symbols(self):
        """Get list of available stock symbols from your database"""
        try:
            query = "SELECT DISTINCT symbol FROM your_stock_data_table ORDER BY symbol"
            results, _ = self.db.execute_query(query)
            return [symbol[0] for symbol in results] if results else []
        except Exception as e:
            print(f"Error fetching symbols: {e}")
            return []
    
    def get_data_range(self, symbol):
        """Get date range for a symbol"""
        try:
            query = """
            SELECT MIN(date), MAX(date) 
            FROM your_stock_data_table 
            WHERE symbol = %s
            """
            results, _ = self.db.execute_query(query, (symbol,))
            return results[0] if results else (None, None)
        except Exception as e:
            print(f"Error getting date range: {e}")
            return (None, None)
    
    def save_prediction_to_db(self, symbol, prediction_data):
        """Save prediction results to your database"""
        try:
            query = """
            INSERT INTO your_predictions_table 
            (symbol, prediction_date, signal, confidence, price, created_at)
            VALUES (%s, %s, %s, %s, %s, %s)
            """
            
            params = (
                symbol,
                datetime.now().date(),
                prediction_data['prediction'],
                prediction_data['confidence'],
                prediction_data['current_price'],
                datetime.now()
            )
            
            self.db.execute_query(query, params)
            print("Prediction saved to database")
            
        except Exception as e:
            print(f"Error saving prediction: {e}")