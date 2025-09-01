import MySQLdb
from django.conf import settings
import pandas as pd

class MySQLConnector:
    def __init__(self):
        self.connection = None
        self.connect()
    
    def connect(self):
        """Establish connection to MySQL database"""
        try:
            self.connection = MySQLdb.connect(
                host=settings.DATABASES['default']['HOST'],
                user=settings.DATABASES['default']['USER'],
                password=settings.DATABASES['default']['PASSWORD'],
                database=settings.DATABASES['default']['NAME'],
                port=int(settings.DATABASES['default']['PORT']),
                charset='utf8mb4'
            )
            print("✅ Successfully connected to MySQL database")
        except Exception as e:
            print(f"❌ Database connection failed: {e}")
            self.connection = None
    
    def execute_query(self, query, params=None):
        """Execute SQL query and return results"""
        try:
            if not self.connection:
                self.connect()
            
            cursor = self.connection.cursor()
            cursor.execute(query, params or ())
            
            if query.strip().upper().startswith('SELECT'):
                results = cursor.fetchall()
                columns = [desc[0] for desc in cursor.description]
                return results, columns
            else:
                self.connection.commit()
                return cursor.rowcount
            
        except Exception as e:
            print(f"Query execution error: {e}")
            return None
    
    def fetch_dataframe(self, query, params=None):
        """Fetch data as pandas DataFrame"""
        try:
            results, columns = self.execute_query(query, params)
            if results:
                return pd.DataFrame(results, columns=columns)
            return pd.DataFrame()
        except Exception as e:
            print(f"DataFrame fetch error: {e}")
            return pd.DataFrame()
    
    def get_table_list(self):
        """Get list of all tables in database"""
        query = """
        SELECT TABLE_NAME 
        FROM INFORMATION_SCHEMA.TABLES 
        WHERE TABLE_SCHEMA = DATABASE()
        """
        results, _ = self.execute_query(query)
        return [table[0] for table in results] if results else []
    
    def get_table_schema(self, table_name):
        """Get schema information for a table"""
        query = """
        SELECT COLUMN_NAME, DATA_TYPE, IS_NULLABLE, COLUMN_DEFAULT, COLUMN_KEY
        FROM INFORMATION_SCHEMA.COLUMNS 
        WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = %s
        ORDER BY ORDINAL_POSITION
        """
        results, columns = self.execute_query(query, (table_name,))
        return results, columns
    
    def close(self):
        """Close database connection"""
        if self.connection:
            self.connection.close()
            print("Database connection closed")

# Singleton instance
db_connector = MySQLConnector()