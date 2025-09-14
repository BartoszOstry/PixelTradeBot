import sqlite3
from datetime import datetime
from typing import List, Tuple, Dict, Optional, Any, Union
import os

class DatabaseManager:
    def __init__(self, db_path: str = "pixel_data.db"):
        """
        Inicjalizuje mened\u017cera bazy danych.
        
        Args:
            db_path: \u015acie\u017cka do pliku bazy danych
        """
        self.db_path = db_path
        self.init_database()
    
    def init_database(self):
        """
        Tworzy tabele w bazie danych je\u015bli nie istniej\u0105.
        """
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            # Tabela dla danych OHLCV
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS ohlcv_data (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    symbol TEXT NOT NULL,
                    timeframe TEXT NOT NULL,
                    timestamp INTEGER NOT NULL,
                    open REAL NOT NULL,
                    high REAL NOT NULL,
                    low REAL NOT NULL,
                    close REAL NOT NULL,
                    volume REAL NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(symbol, timeframe, timestamp)
                )
            """)
            
            # Indeksy dla szybszych zapyta\u0144
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_symbol_timeframe_timestamp 
                ON ohlcv_data(symbol, timeframe, timestamp)
            """)
            
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_symbol_timeframe 
                ON ohlcv_data(symbol, timeframe)
            """)
            
            conn.commit()
    
    def insert_ohlcv_data(self, symbol: str, timeframe: str, data: List[List]) -> int:
        """
        Wstawia dane OHLCV do bazy danych.
        
        Args:
            symbol: Symbol waluty (np. BTCUSDT)
            timeframe: Timeframe (15m, 60m, 4h)
            data: Lista z danymi [timestamp, open, high, low, close, volume]
            
        Returns:
            Liczba faktycznie wstawionych nowych rekordów
        """
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            processed_data = []
            for candle in data:
                if len(candle) >= 6:  # timestamp, o, h, l, c, v
                    processed_data.append((
                        symbol,
                        timeframe,
                        int(candle[0]),  # timestamp
                        float(candle[1]),  # open
                        float(candle[2]),  # high
                        float(candle[3]),  # low
                        float(candle[4]),  # close
                        float(candle[5])   # volume
                    ))
            
            if processed_data:
                # Sprawdź liczbę rekordów przed wstawieniem
                cursor.execute("""
                    SELECT COUNT(*) FROM ohlcv_data 
                    WHERE symbol = ? AND timeframe = ?
                """, (symbol, timeframe))
                count_before = cursor.fetchone()[0]
                
                # Wstaw dane
                cursor.executemany("""
                    INSERT OR IGNORE INTO ohlcv_data 
                    (symbol, timeframe, timestamp, open, high, low, close, volume)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """, processed_data)
                
                # Sprawdź liczbę rekordów po wstawieniu
                cursor.execute("""
                    SELECT COUNT(*) FROM ohlcv_data 
                    WHERE symbol = ? AND timeframe = ?
                """, (symbol, timeframe))
                count_after = cursor.fetchone()[0]
                
                conn.commit()
                return count_after - count_before
        
        return 0
    
    def get_latest_timestamp(self, symbol: str, timeframe: str) -> Optional[int]:
        """
        Zwraca najnowszy timestamp dla danego symbolu i timeframe.
        
        Args:
            symbol: Symbol waluty
            timeframe: Timeframe
            
        Returns:
            Najnowszy timestamp lub None je\u015bli brak danych
        """
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT MAX(timestamp) FROM ohlcv_data 
                WHERE symbol = ? AND timeframe = ?
            """, (symbol, timeframe))
            
            result = cursor.fetchone()
            return result[0] if result[0] is not None else None
    
    def get_earliest_timestamp(self, symbol: str, timeframe: str) -> Optional[int]:
        """
        Zwraca najstarszy timestamp dla danego symbolu i timeframe.
        
        Args:
            symbol: Symbol waluty
            timeframe: Timeframe
            
        Returns:
            Najstarszy timestamp lub None je\u015bli brak danych
        """
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT MIN(timestamp) FROM ohlcv_data 
                WHERE symbol = ? AND timeframe = ?
            """, (symbol, timeframe))
            
            result = cursor.fetchone()
            return result[0] if result[0] is not None else None
    
    def get_data_coverage(self, symbol: str, timeframe: str) -> Dict[str, Any]:
        """
        Zwraca informacje o pokryciu danych dla symbolu i timeframe.
        
        Args:
            symbol: Symbol waluty
            timeframe: Timeframe
            
        Returns:
            S\u0142ownik z informacjami o pokryciu danych
        """
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT 
                    COUNT(*) as count,
                    MIN(timestamp) as earliest,
                    MAX(timestamp) as latest
                FROM ohlcv_data 
                WHERE symbol = ? AND timeframe = ?
            """, (symbol, timeframe))
            
            result = cursor.fetchone()
            
            if result and result[0] > 0:
                earliest_dt = datetime.fromtimestamp(result[1] / 1000) if result[1] else None
                latest_dt = datetime.fromtimestamp(result[2] / 1000) if result[2] else None
                
                return {
                    'count': result[0],
                    'earliest_timestamp': result[1],
                    'latest_timestamp': result[2],
                    'earliest_date': earliest_dt,
                    'latest_date': latest_dt,
                    'has_data': True
                }
            else:
                return {
                    'count': 0,
                    'earliest_timestamp': None,
                    'latest_timestamp': None,
                    'earliest_date': None,
                    'latest_date': None,
                    'has_data': False
                }
    
    def get_all_data_coverage(self) -> List[Dict]:
        """
        Zwraca informacje o pokryciu danych dla wszystkich symbol\u00f3w i timeframe\u00f3w.
        
        Returns:
            Lista s\u0142ownik\u00f3w z informacjami o pokryciu
        """
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT 
                    symbol,
                    timeframe,
                    COUNT(*) as count,
                    MIN(timestamp) as earliest,
                    MAX(timestamp) as latest
                FROM ohlcv_data 
                GROUP BY symbol, timeframe
                ORDER BY symbol, timeframe
            """)
            
            results = cursor.fetchall()
            coverage_list = []
            
            for row in results:
                symbol, timeframe, count, earliest, latest = row
                
                earliest_dt = datetime.fromtimestamp(earliest / 1000) if earliest else None
                latest_dt = datetime.fromtimestamp(latest / 1000) if latest else None
                
                coverage_list.append({
                    'symbol': symbol,
                    'timeframe': timeframe,
                    'count': count,
                    'earliest_timestamp': earliest,
                    'latest_timestamp': latest,
                    'earliest_date': earliest_dt,
                    'latest_date': latest_dt
                })
            
            return coverage_list
    
    def get_ohlcv_data(self, symbol: str, timeframe: str, 
                      start_timestamp: Optional[int] = None, 
                      end_timestamp: Optional[int] = None) -> List[Tuple]:
        """
        Pobiera dane OHLCV z bazy danych.
        
        Args:
            symbol: Symbol waluty
            timeframe: Timeframe
            start_timestamp: Pocz\u0105tkowy timestamp (opcjonalny)
            end_timestamp: Ko\u0144cowy timestamp (opcjonalny)
            
        Returns:
            Lista krotek z danymi OHLCV
        """
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            query = """
                SELECT timestamp, open, high, low, close, volume
                FROM ohlcv_data 
                WHERE symbol = ? AND timeframe = ?
            """
            params: List[Union[str, int]] = [symbol, timeframe]
            
            if start_timestamp:
                query += " AND timestamp >= ?"
                params.append(start_timestamp)
            
            if end_timestamp:
                query += " AND timestamp <= ?"
                params.append(end_timestamp)
            
            query += " ORDER BY timestamp ASC"
            
            cursor.execute(query, params)
            return cursor.fetchall()