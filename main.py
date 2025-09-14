#!/usr/bin/env python3
"""
Pixel Trader - G\u0142\u00f3wny plik uruchomieniowy

Program do pobierania i zarz\u0105dzania danymi z gie\u0142dy MEXC.
U\u017cywa CCXT API do pobierania danych OHLCV i przechowuje je w bazie SQLite.

U\u017cycie:
    python main.py

Funkcjonalności:
- Pobieranie danych historycznych z MEXC
- Aktualizacja istniej\u0105cych danych
- Sprawdzanie pokrycia danych w bazie
- Prosty interfejs GUI w Tkinter

Obs\u0142ugiwane symbole: BTCUSDT, ETHUSDT, SOLUSDT, SUIUSDT, XRPUSDT
Obs\u0142ugiwane timeframe: 15m, 1h, 4h
"""

import sys
import logging
from gui import main as gui_main


def setup_logging():
    """
    Konfiguruje logowanie dla aplikacji.
    """
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.StreamHandler(sys.stdout)
        ]
    )


def main():
    """
    G\u0142\u00f3wna funkcja aplikacji Pixel Trader.
    """
    print("=== Pixel Trader - MEXC Data Manager ===")
    print("Uruchamianie aplikacji...")
    
    try:
        # Konfiguruj logowanie
        setup_logging()
        
        # Uruchom GUI
        gui_main()
        
    except KeyboardInterrupt:
        print("\\nAplikacja zako\u0144czona przez u\u017cytkownika")
    except Exception as e:
        print(f"B\u0142\u0105d krytyczny: {e}")
        logging.error(f"B\u0142\u0105d krytyczny aplikacji: {e}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    main()