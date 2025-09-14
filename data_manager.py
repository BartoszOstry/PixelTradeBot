import ccxt
import time
from datetime import datetime, timedelta
from typing import List, Dict, Optional, Tuple
from database import DatabaseManager
import logging

class DataManager:
    def __init__(self, db_path: str = "pixel_data.db"):
        """
        Inicjalizuje mened\u017cera danych.
        
        Args:
            db_path: \u015acie\u017cka do pliku bazy danych
        """
        self.db = DatabaseManager(db_path)
        self.exchange = None
        # Format CCXT dla symboli (wymagany przez MEXC)
        self.supported_symbols = ['BTC/USDT', 'ETH/USDT', 'SOL/USDT', 'SUI/USDT', 'XRP/USDT']
        self.supported_timeframes = ['15m', '1h', '4h']
        
        # Mapowanie między nazwami display (dla GUI) a formatem CCXT
        self.symbol_mapping = {
            'BTCUSDT': 'BTC/USDT',
            'ETHUSDT': 'ETH/USDT', 
            'SOLUSDT': 'SOL/USDT',
            'SUIUSDT': 'SUI/USDT',
            'XRPUSDT': 'XRP/USDT'
        }
        
        # Odwrotne mapowanie
        self.ccxt_to_display = {v: k for k, v in self.symbol_mapping.items()}
        
        # Mapowanie timeframe\u00f3w na milisekundy
        self.timeframe_to_ms = {
            '15m': 15 * 60 * 1000,
            '1h': 60 * 60 * 1000,
            '4h': 4 * 60 * 60 * 1000
        }
        
        self.init_exchange()
    
    def init_exchange(self):
        """
        Inicjalizuje po\u0142\u0105czenie z gie\u0142d\u0105 MEXC.
        """
        try:
            self.exchange = ccxt.mexc({
                'sandbox': False,  # U\u017cyj true dla test\u00f3w
                'enableRateLimit': True,  # W\u0142\u0105cz rate limiting
                'timeout': 30000,  # 30 sekund timeout
            })
            
            # Testuj po\u0142\u0105czenie
            self.exchange.load_markets()
            logging.info("Po\u0142\u0105czenie z MEXC zainicjowane pomy\u015blnie")
            
        except Exception as e:
            logging.error(f"B\u0142\u0105d podczas inicjalizacji MEXC: {e}")
            self.exchange = None
    
    def is_connected(self) -> bool:
        """
        Sprawdza czy po\u0142\u0105czenie z gie\u0142d\u0105 jest aktywne.
        
        Returns:
            True je\u015bli po\u0142\u0105czenie jest aktywne
        """
        return self.exchange is not None
    
    def fetch_ohlcv_data(self, symbol: str, timeframe: str, 
                        start_date: datetime, end_date: Optional[datetime] = None) -> int:
        """
        Pobiera dane OHLCV z gie\u0142dy i zapisuje do bazy danych.
        
        Args:
            symbol: Symbol waluty (np. BTCUSDT)
            timeframe: Timeframe (15m, 1h, 4h)
            start_date: Data pocz\u0105tkowa
            end_date: Data ko\u0144cowa (domy\u015blnie dzisiaj)
            
        Returns:
            Liczba pobranych rekord\u00f3w
        """
        if not self.is_connected():
            raise Exception("Brak po\u0142\u0105czenia z gie\u0142d\u0105 MEXC")
        
        if symbol not in self.supported_symbols:
            raise Exception(f"Nieobs\u0142ugiwany symbol: {symbol}")
        
        if timeframe not in self.supported_timeframes:
            raise Exception(f"Nieobs\u0142ugiwany timeframe: {timeframe}")
        
        if end_date is None:
            end_date = datetime.now()
        
        try:
            # Przekszta\u0142\u0107 daty na timestampy w milisekundach
            start_timestamp = int(start_date.timestamp() * 1000)
            end_timestamp = int(end_date.timestamp() * 1000)
            
            all_data = []
            current_timestamp = start_timestamp
            
            # MEXC API ma limit 1000 \u015bwiec na zapytanie
            limit = 1000
            timeframe_ms = self.timeframe_to_ms[timeframe]
            
            logging.info(f"Pobieranie danych {symbol} {timeframe} od {start_date} do {end_date}")
            
            while current_timestamp < end_timestamp:
                try:
                    # Pobierz dane z gie\u0142dy
                    if not self.exchange:
                        raise Exception("Brak po\u0142\u0105czenia z gie\u0142d\u0105")
                    
                    ohlcv = self.exchange.fetch_ohlcv(
                        symbol=symbol,
                        timeframe=timeframe,
                        since=current_timestamp,
                        limit=limit
                    )
                    
                    if not ohlcv:
                        break
                    
                    # Filtruj dane w zakresie dat
                    filtered_data = [
                        candle for candle in ohlcv 
                        if start_timestamp <= candle[0] <= end_timestamp
                    ]
                    
                    if filtered_data:
                        all_data.extend(filtered_data)
                        
                        # Aktualizuj timestamp dla nast\u0119pnego zapytania
                        last_timestamp = filtered_data[-1][0]
                        current_timestamp = last_timestamp + timeframe_ms
                        
                        logging.info(f"Pobrano {len(filtered_data)} \u015bwiec dla {symbol} {timeframe}")
                    else:
                        break
                    
                    # Pauza \u017ceby nie przekroczy\u0107 rate limit
                    time.sleep(0.1)
                    
                    # Sprawd\u017a czy nie przeskoczy\u0142i\u015bmy ko\u0144cowej daty
                    if current_timestamp >= end_timestamp:
                        break
                
                except Exception as e:
                    logging.error(f"B\u0142\u0105d podczas pobierania danych: {e}")
                    time.sleep(1)  # D\u0142u\u017csza pauza przy b\u0142\u0119dzie
                    continue
            
            # Zapisz dane do bazy
            if all_data:
                # Usu\u0144 duplikaty i posortuj
                unique_data = {}
                for candle in all_data:
                    unique_data[candle[0]] = candle
                
                sorted_data = sorted(unique_data.values())
                
                inserted_count = self.db.insert_ohlcv_data(symbol, timeframe, sorted_data)
                logging.info(f"Zapisano {inserted_count} nowych rekord\u00f3w do bazy danych")
                return inserted_count
            else:
                logging.info("Brak nowych danych do zapisania")
                return 0
                
        except Exception as e:
            logging.error(f"B\u0142\u0105d podczas pobierania danych OHLCV: {e}")
            raise
    
    def update_data(self, symbol: str, timeframe: str) -> int:
        """
        Aktualizuje dane dla symbolu i timeframe - pobiera tylko brakuj\u0105ce dane.
        
        Args:
            symbol: Symbol waluty
            timeframe: Timeframe
            
        Returns:
            Liczba pobranych nowych rekord\u00f3w
        """
        try:
            # Sprawd\u017a najnowszy timestamp w bazie danych
            latest_timestamp = self.db.get_latest_timestamp(symbol, timeframe)
            
            if latest_timestamp is None:
                raise Exception(f"Brak danych w bazie dla {symbol} {timeframe}. U\u017cyj funkcji pobierania danych.")
            
            # Konwertuj timestamp na date (dodaj 1 jednostk\u0119 timeframe \u017ceby unikn\u0105\u0107 duplikat\u00f3w)
            timeframe_ms = self.timeframe_to_ms[timeframe]
            start_timestamp = latest_timestamp + timeframe_ms
            start_date = datetime.fromtimestamp(start_timestamp / 1000)
            
            # Aktualizuj do teraz
            end_date = datetime.now()
            
            logging.info(f"Aktualizowanie danych {symbol} {timeframe} od {start_date}")
            
            return self.fetch_ohlcv_data(symbol, timeframe, start_date, end_date)
            
        except Exception as e:
            logging.error(f"B\u0142\u0105d podczas aktualizacji danych: {e}")
            raise
    
    def get_data_coverage_info(self, symbol: Optional[str] = None, timeframe: Optional[str] = None) -> List[Dict]:
        """
        Pobiera informacje o pokryciu danych.
        
        Args:
            symbol: Symbol waluty (opcjonalny)
            timeframe: Timeframe (opcjonalny)
            
        Returns:
            Lista informacji o pokryciu danych
        """
        if symbol and timeframe:
            coverage = self.db.get_data_coverage(symbol, timeframe)
            return [coverage] if coverage['has_data'] else []
        else:
            return self.db.get_all_data_coverage()
    
    def get_supported_symbols(self) -> List[str]:
        """
        Zwraca list\u0119 obs\u0142ugiwanych symbol\u00f3w.
        
        Returns:
            Lista obs\u0142ugiwanych symbol\u00f3w
        """
        return self.supported_symbols.copy()
    
    def get_supported_timeframes(self) -> List[str]:
        """
        Zwraca list\u0119 obs\u0142ugiwanych timeframe\u00f3w.
        
        Returns:
            Lista obs\u0142ugiwanych timeframe\u00f3w
        """
        return self.supported_timeframes.copy()
    
    def format_coverage_info(self, coverage_list: List[Dict]) -> str:
        """
        Formatuje informacje o pokryciu danych do czytelnego tekstu.
        
        Args:
            coverage_list: Lista informacji o pokryciu
            
        Returns:
            Sformatowany tekst z informacjami
        """
        if not coverage_list:
            return "Brak danych w bazie"
        
        lines = []
        lines.append("=== POKRYCIE DANYCH ===")
        lines.append("")
        
        for info in coverage_list:
            if 'symbol' in info:  # Informacje dla wszystkich danych
                lines.append(f"{info['symbol']} ({info['timeframe']}):")
                lines.append(f"  Liczba rekord\u00f3w: {info['count']}")
                if info['earliest_date'] and info['latest_date']:
                    lines.append(f"  Od: {info['earliest_date'].strftime('%Y-%m-%d %H:%M:%S')}")
                    lines.append(f"  Do: {info['latest_date'].strftime('%Y-%m-%d %H:%M:%S')}")
                lines.append("")
            else:  # Informacje dla konkretnego symbolu/timeframe
                if info['has_data']:
                    lines.append(f"Liczba rekord\u00f3w: {info['count']}")
                    if info['earliest_date'] and info['latest_date']:
                        lines.append(f"Od: {info['earliest_date'].strftime('%Y-%m-%d %H:%M:%S')}")
                        lines.append(f"Do: {info['latest_date'].strftime('%Y-%m-%d %H:%M:%S')}")
                else:
                    lines.append("Brak danych")
        
        return "\n".join(lines)
    
    def convert_symbol_to_ccxt(self, display_symbol: str) -> str:
        """
        Konwertuje symbol z formatu display (BTCUSDT) na format CCXT (BTC/USDT).
        
        Args:
            display_symbol: Symbol w formacie display (np. BTCUSDT)
            
        Returns:
            Symbol w formacie CCXT (np. BTC/USDT)
        """
        if display_symbol in self.symbol_mapping:
            return self.symbol_mapping[display_symbol]
        
        # Jeśli jest już w formacie CCXT, zwróć bez zmian
        if display_symbol in self.supported_symbols:
            return display_symbol
            
        raise Exception(f"Nieobsługiwany symbol: {display_symbol}")
    
    def convert_symbol_to_display(self, ccxt_symbol: str) -> str:
        """
        Konwertuje symbol z formatu CCXT (BTC/USDT) na format display (BTCUSDT).
        
        Args:
            ccxt_symbol: Symbol w formacie CCXT (np. BTC/USDT)
            
        Returns:
            Symbol w formacie display (np. BTCUSDT)
        """
        if ccxt_symbol in self.ccxt_to_display:
            return self.ccxt_to_display[ccxt_symbol]
            
        raise Exception(f"Nieznany symbol CCXT: {ccxt_symbol}")
    
    def validate_symbol(self, symbol: str) -> str:
        """
        Waliduje symbol i zwraca w formacie CCXT.
        
        Args:
            symbol: Symbol w formacie display lub CCXT
            
        Returns:
            Symbol w formacie CCXT
        """
        # Sprawdź czy symbol jest już w formacie CCXT
        if symbol in self.supported_symbols:
            return symbol
            
        # Spróbuj skonwertować z formatu display
        try:
            return self.convert_symbol_to_ccxt(symbol)
        except:
            raise Exception(f"Nieobsługiwany symbol: {symbol}")