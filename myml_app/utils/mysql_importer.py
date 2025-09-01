import MySQLdb
from django.conf import settings
from myml_app.models import IndianStock, StockData, TechnicalIndicator

class MySQLDataImporter:
    def __init__(self):
        try:
            self.connection = MySQLdb.connect(
                host=settings.DATABASES['default']['HOST'],
                user=settings.DATABASES['default']['USER'],
                password=settings.DATABASES['default']['PASSWORD'],
                database=settings.DATABASES['default']['NAME'],
                charset='utf8mb4'
            )
            print("✅ Successfully connected to MySQL database")
        except Exception as e:
            print(f"❌ MySQL connection failed: {e}")
            self.connection = None
    
    def get_database_tables(self):
        """Get list of all tables in the database"""
        if not self.connection:
            return []
        
        try:
            cursor = self.connection.cursor()
            cursor.execute("SHOW TABLES")
            tables = [table[0] for table in cursor.fetchall()]
            return tables
        except Exception as e:
            print(f"Error getting tables: {e}")
            return []
    
    def get_table_columns(self, table_name):
        """Get column names for a specific table"""
        if not self.connection:
            return []
        
        try:
            cursor = self.connection.cursor()
            cursor.execute(f"DESCRIBE {table_name}")
            columns = [col[0] for col in cursor.fetchall()]
            return columns
        except Exception as e:
            print(f"Error getting columns for {table_name}: {e}")
            return []
    
    def import_stocks(self):
        """Import stocks from MySQL database"""
        if not self.connection:
            print("No database connection")
            return
        
        try:
            tables = self.get_database_tables()
            print("Available tables:", tables)
            
            # Look for potential stock tables
            stock_tables = [
                table for table in tables 
                if any(keyword in table.lower() for keyword in ['stock', 'company', 'symbol', 'equity'])
            ]
            
            if stock_tables:
                for table_name in stock_tables:
                    print(f"\n📊 Examining table: {table_name}")
                    columns = self.get_table_columns(table_name)
                    print(f"Columns: {columns}")
                    
                    # Try to find symbol and name columns
                    symbol_col = next((col for col in columns if 'symbol' in col.lower()), None)
                    name_col = next((col for col in columns if 'name' in col.lower() or 'company' in col.lower()), None)
                    
                    if symbol_col:
                        # Import data from this table
                        cursor = self.connection.cursor()
                        query = f"SELECT {symbol_col}"
                        if name_col:
                            query += f", {name_col}"
                        else:
                            query += f", {symbol_col} as name"
                        
                        query += f" FROM {table_name} LIMIT 50"
                        
                        cursor.execute(query)
                        stocks_data = cursor.fetchall()
                        
                        for row in stocks_data:
                            if name_col:
                                symbol, name = row
                            else:
                                symbol, name = row[0], row[0]
                            
                            IndianStock.objects.get_or_create(
                                symbol=symbol,
                                defaults={'company_name': name}
                            )
                        
                        print(f"✅ Imported {len(stocks_data)} stocks from {table_name}")
            else:
                print("No obvious stock tables found. Creating sample stocks...")
                self.create_sample_stocks()
                
        except Exception as e:
            print(f"Error importing stocks: {e}")
    
    def create_sample_stocks(self):
        """Create sample Indian stocks for testing"""
        sample_stocks = [
            ('RELIANCE', 'Reliance Industries Ltd.'),
            ('TCS', 'Tata Consultancy Services Ltd.'),
            ('INFY', 'Infosys Ltd.'),
            ('HDFCBANK', 'HDFC Bank Ltd.'),
            ('ICICIBANK', 'ICICI Bank Ltd.'),
            ('HINDUNILVR', 'Hindustan Unilever Ltd.'),
            ('SBIN', 'State Bank of India'),
            ('BAJFINANCE', 'Bajaj Finance Ltd.'),
            ('BHARTIARTL', 'Bharti Airtel Ltd.'),
            ('ITC', 'ITC Ltd.'),
        ]
        
        for symbol, name in sample_stocks:
            IndianStock.objects.get_or_create(
                symbol=symbol,
                defaults={'company_name': name}
            )
        print("✅ Created sample Indian stocks")
    
    def import_price_data(self, symbol, table_name=None):
        """Import price data for a specific symbol"""
        if not self.connection:
            print("No database connection")
            return
        
        try:
            # Get or create the stock
            stock, created = IndianStock.objects.get_or_create(
                symbol=symbol,
                defaults={'company_name': f'{symbol} Company'}
            )
            
            if created:
                print(f"Created new stock: {symbol}")
            
            # Find price data tables
            tables = self.get_database_tables()
            price_tables = [
                table for table in tables 
                if any(keyword in table.lower() for keyword in ['price', 'data', 'historical', 'ohlc', 'eod'])
            ]
            
            if not price_tables:
                print("No price data tables found. Creating sample data...")
                self.create_sample_price_data(stock)
                return
            
            # Use specified table or first found price table
            target_table = table_name or price_tables[0]
            print(f"Using table: {target_table}")
            
            columns = self.get_table_columns(target_table)
            print(f"Table columns: {columns}")
            
            # Try to identify date and price columns
            date_col = next((col for col in columns if 'date' in col.lower()), None)
            symbol_col = next((col for col in columns if 'symbol' in col.lower()), None)
            
            if not date_col:
                print("No date column found in table")
                return
            
            # Build query based on available columns
            select_cols = [date_col]
            price_cols = {}
            
            for col in ['open', 'high', 'low', 'close', 'volume']:
                matching_cols = [c for c in columns if col in c.lower()]
                if matching_cols:
                    price_cols[col] = matching_cols[0]
                    select_cols.append(matching_cols[0])
            
            if not price_cols:
                print("No price columns found")
                return
            
            # Build the query
            query = f"SELECT {', '.join(select_cols)} FROM {target_table}"
            
            if symbol_col:
                query += f" WHERE {symbol_col} = %s"
                params = (symbol,)
            else:
                params = None
                print("No symbol column found - importing all data")
            
            query += " ORDER BY " + date_col + " LIMIT 100"
            
            cursor = self.connection.cursor()
            cursor.execute(query, params)
            price_data = cursor.fetchall()
            
            imported_count = 0
            for row in price_data:
                try:
                    date_value = row[0]
                    price_values = row[1:]
                    
                    # Create price data dictionary
                    price_dict = {}
                    for i, (key, col_name) in enumerate(price_cols.items()):
                        if i < len(price_values):
                            price_dict[key] = price_values[i]
                    
                    # Create or update StockData
                    StockData.objects.update_or_create(
                        stock=stock,
                        date=date_value,
                        defaults=price_dict
                    )
                    imported_count += 1
                    
                except Exception as e:
                    print(f"Error processing row: {e}")
                    continue
            
            print(f"✅ Imported {imported_count} price records for {symbol}")
            
        except Exception as e:
            print(f"Error importing price data: {e}")
    
    def create_sample_price_data(self, stock):
        """Create sample price data for testing"""
        from datetime import datetime, timedelta
        import random
        
        print(f"Creating sample price data for {stock.symbol}...")
        
        # Create 30 days of sample data
        for i in range(30):
            date = datetime.now().date() - timedelta(days=30-i)
            base_price = 1000 + random.randint(-200, 200)
            
            StockData.objects.create(
                stock=stock,
                date=date,
                open_price=base_price,
                high_price=base_price + random.randint(10, 50),
                low_price=base_price - random.randint(10, 50),
                close_price=base_price + random.randint(-20, 20),
                volume=random.randint(100000, 5000000)
            )
        
        print(f"✅ Created sample price data for {stock.symbol}")
    
    def close_connection(self):
        """Close the database connection"""
        if self.connection:
            self.connection.close()
            print("Database connection closed")