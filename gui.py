import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
from datetime import datetime, date
import threading
from data_manager import DataManager
import logging

class PixelGUI:
    def __init__(self, root):
        """
        Inicjalizuje interfejs graficzny aplikacji Pixel.
        
        Args:
            root: G\u0142\u00f3wne okno tkinter
        """
        self.root = root
        self.root.title("Pixel Trader")
        self.root.geometry("800x600")
        self.root.resizable(True, True)
        
        # Inicjalizuj mened\u017cer danych
        self.data_manager = DataManager()
        
        # Konfiguracja logowania
        self.setup_logging()
        
        # Tworzenie interfejsu
        self.create_widgets()
        
        # Sprawdz po\u0142\u0105czenie z gie\u0142d\u0105
        self.check_connection()
    
    def setup_logging(self):
        """
        Konfiguruje logowanie do widg\u00f3et\u00f3w GUI.
        """
        # Handler do wysy\u0142ania log\u00f3w do GUI
        self.log_handler = GUILogHandler(self)
        self.log_handler.setLevel(logging.INFO)
        
        formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
        self.log_handler.setFormatter(formatter)
        
        # Dodaj handler do root logger
        logging.getLogger().addHandler(self.log_handler)
        logging.getLogger().setLevel(logging.INFO)
    
    def create_widgets(self):
        """
        Tworzy widgety interfejsu u\u017cytkownika.
        """
        # G\u0142\u00f3wna ramka
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky="nsew")
        
        # Konfiguracja grid
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)
        
        # Tytu\u0142
        title_label = ttk.Label(main_frame, text="Pixel Trader - MEXC Data Manager", 
                               font=('Arial', 14, 'bold'))
        title_label.grid(row=0, column=0, columnspan=3, pady=(0, 20))
        
        # Sekcja wyboru danych
        data_frame = ttk.LabelFrame(main_frame, text="Parametry pobierania", padding="10")
        data_frame.grid(row=1, column=0, columnspan=3, sticky="ew", pady=(0, 10))
        data_frame.columnconfigure(1, weight=1)
        
        # Wybor symbolu
        ttk.Label(data_frame, text="Symbol:").grid(row=0, column=0, sticky=tk.W, padx=(0, 10))
        self.symbol_var = tk.StringVar()
        symbol_combo = ttk.Combobox(data_frame, textvariable=self.symbol_var, 
                                   values=['BTCUSDT', 'ETHUSDT', 'SOLUSDT', 'SUIUSDT', 'XRPUSDT'],
                                   state='readonly', width=15)
        symbol_combo.grid(row=0, column=1, sticky=tk.W, padx=(0, 20))
        symbol_combo.set('BTCUSDT')
        
        # Wybor timeframe
        ttk.Label(data_frame, text="Timeframe:").grid(row=0, column=2, sticky=tk.W, padx=(0, 10))
        self.timeframe_var = tk.StringVar()
        timeframe_combo = ttk.Combobox(data_frame, textvariable=self.timeframe_var,
                                      values=['15m', '1h', '4h'], state='readonly', width=10)
        timeframe_combo.grid(row=0, column=3, sticky=tk.W)
        timeframe_combo.set('1h')
        
        # Wybor daty pocz\u0105tkowej
        ttk.Label(data_frame, text="Data pocz\u0105tkowa:").grid(row=1, column=0, sticky=tk.W, 
                                                             padx=(0, 10), pady=(10, 0))
        
        date_frame = ttk.Frame(data_frame)
        date_frame.grid(row=1, column=1, sticky=tk.W, pady=(10, 0))
        
        # Rok
        current_year = datetime.now().year
        years = [str(year) for year in range(2020, current_year + 1)]
        self.year_var = tk.StringVar()
        year_combo = ttk.Combobox(date_frame, textvariable=self.year_var,
                                 values=years, state='readonly', width=8)
        year_combo.grid(row=0, column=0, padx=(0, 5))
        year_combo.set(str(current_year))
        year_combo.bind('<<ComboboxSelected>>', self.on_year_change)
        
        # Miesi\u0105c
        months = [f"{i:02d}" for i in range(1, 13)]
        self.month_var = tk.StringVar()
        month_combo = ttk.Combobox(date_frame, textvariable=self.month_var,
                                  values=months, state='readonly', width=5)
        month_combo.grid(row=0, column=1, padx=(0, 5))
        month_combo.set(f"{datetime.now().month:02d}")
        month_combo.bind('<<ComboboxSelected>>', self.on_month_change)
        
        # Dzie\u0144
        self.day_var = tk.StringVar()
        self.day_combo = ttk.Combobox(date_frame, textvariable=self.day_var,
                                     state='readonly', width=5)
        self.day_combo.grid(row=0, column=2)
        self.update_days()
        self.day_combo.set("01")
        
        # Przyciski akcji
        button_frame = ttk.Frame(main_frame)
        button_frame.grid(row=2, column=0, columnspan=3, pady=10)
        
        self.download_button = ttk.Button(button_frame, text="Sci\u0105gnij dane", 
                                         command=self.download_data)
        self.download_button.grid(row=0, column=0, padx=5)
        
        self.check_button = ttk.Button(button_frame, text="Sprawd\u017a dane", 
                                      command=self.check_data)
        self.check_button.grid(row=0, column=1, padx=5)
        
        self.update_button = ttk.Button(button_frame, text="Aktualizuj dane", 
                                       command=self.update_data)
        self.update_button.grid(row=0, column=2, padx=5)
        
        # Status po\u0142\u0105czenia
        self.status_label = ttk.Label(main_frame, text="Status: \u0141\u0105czenie...", 
                                     foreground="orange")
        self.status_label.grid(row=3, column=0, columnspan=3, sticky=tk.W, pady=(0, 10))
        
        # Pole tekstowe dla wynik\u00f3w i log\u00f3w
        log_frame = ttk.LabelFrame(main_frame, text="Logi i wyniki", padding="5")
        log_frame.grid(row=4, column=0, columnspan=3, sticky="nsew", pady=(0, 10))
        log_frame.columnconfigure(0, weight=1)
        log_frame.rowconfigure(0, weight=1)
        main_frame.rowconfigure(4, weight=1)
        
        self.log_text = scrolledtext.ScrolledText(log_frame, height=15, width=80)
        self.log_text.grid(row=0, column=0, sticky="nsew")
        
        # Przycisk czyszczenia log\u00f3w
        clear_button = ttk.Button(log_frame, text="Wyczy\u015b\u0107 logi", 
                                 command=self.clear_logs)
        clear_button.grid(row=1, column=0, sticky=tk.E, pady=(5, 0))
        
        self.log("Aplikacja Pixel Trader uruchomiona")
    
    def on_year_change(self, event=None):
        """
        Wywo\u0142ywane gdy zmieni si\u0119 rok.
        """
        self.update_days()
    
    def on_month_change(self, event=None):
        """
        Wywo\u0142ywane gdy zmieni si\u0119 miesi\u0105c.
        """
        self.update_days()
    
    def update_days(self):
        """
        Aktualizuje list\u0119 dni w zale\u017cno\u015bci od wybranego roku i miesi\u0105ca.
        """
        try:
            year = int(self.year_var.get())
            month = int(self.month_var.get())
            
            # Liczba dni w miesi\u0105cu
            if month == 2:  # Luty
                if year % 4 == 0 and (year % 100 != 0 or year % 400 == 0):
                    days_in_month = 29
                else:
                    days_in_month = 28
            elif month in [4, 6, 9, 11]:  # Kwiecie\u0144, czerwiec, wrzesie\u0144, listopad
                days_in_month = 30
            else:
                days_in_month = 31
            
            days = [f"{i:02d}" for i in range(1, days_in_month + 1)]
            self.day_combo['values'] = days
            
            # Ustaw pierwszy dzie\u0144 je\u015bli aktualny jest niepoprawny
            current_day = self.day_var.get()
            if not current_day or int(current_day) > days_in_month:
                self.day_combo.set("01")
                
        except (ValueError, tk.TclError):
            # Je\u015bli rok/miesi\u0105c nie s\u0105 jeszcze ustawione
            pass
    
    def check_connection(self):
        """
        Sprawdza po\u0142\u0105czenie z gie\u0142d\u0105 w osobnym w\u0105tku.
        """
        def check():
            if self.data_manager.is_connected():
                self.root.after(0, lambda: self.update_status("Po\u0142\u0105czony z MEXC", "green"))
                self.root.after(0, lambda: self.log("Po\u0142\u0105czenie z MEXC nawi\u0105zane pomy\u015blnie"))
            else:
                self.root.after(0, lambda: self.update_status("B\u0142\u0105d po\u0142\u0105czenia z MEXC", "red"))
                self.root.after(0, lambda: self.log("B\u0142\u0105d: Nie mo\u017cna po\u0142\u0105czy\u0107 si\u0119 z MEXC", "ERROR"))
        
        threading.Thread(target=check, daemon=True).start()
    
    def update_status(self, message, color):
        """
        Aktualizuje status po\u0142\u0105czenia.
        
        Args:
            message: Komunikat statusu
            color: Kolor tekstu
        """
        self.status_label.config(text=f"Status: {message}", foreground=color)
    
    def log(self, message, level="INFO"):
        """
        Dodaje wpis do log\u00f3w.
        
        Args:
            message: Komunikat do zalogowania
            level: Poziom logu
        """
        timestamp = datetime.now().strftime("%H:%M:%S")
        log_entry = f"[{timestamp}] {level}: {message}\n"
        
        self.log_text.insert(tk.END, log_entry)
        self.log_text.see(tk.END)  # Przewi\u0144 do ko\u0144ca
    
    def clear_logs(self):
        """
        Czy\u015bci zawarto\u015b\u0107 log\u00f3w.
        """
        self.log_text.delete(1.0, tk.END)
        self.log("Logi wyczyszczone")
    
    def get_selected_date(self):
        """
        Zwraca wybran\u0105 dat\u0119 jako obiekt datetime.
        
        Returns:
            Obiekt datetime z wybran\u0105 dat\u0105
        """
        try:
            year = int(self.year_var.get())
            month = int(self.month_var.get())
            day = int(self.day_var.get())
            return datetime(year, month, day)
        except ValueError as e:
            raise ValueError(f"Niepoprawna data: {e}")
    
    def disable_buttons(self):
        """
        Wy\u0142\u0105cza przyciski podczas operacji.
        """
        self.download_button.config(state='disabled')
        self.update_button.config(state='disabled')
    
    def enable_buttons(self):
        """
        W\u0142\u0105cza przyciski po operacji.
        """
        self.download_button.config(state='normal')
        self.update_button.config(state='normal')
    
    def download_data(self):
        """
        Pobiera dane z gie\u0142dy w osobnym w\u0105tku.
        """
        def download():
            try:
                self.root.after(0, self.disable_buttons)
                
                # Pobierz parametry
                symbol = self.symbol_var.get()
                timeframe = self.timeframe_var.get()
                start_date = self.get_selected_date()
                
                # Konwertuj symbol do formatu CCXT
                ccxt_symbol = self.data_manager.convert_symbol_to_ccxt(symbol)
                
                self.root.after(0, lambda: self.log(f"Rozpoczynam pobieranie {symbol} ({ccxt_symbol}) {timeframe} od {start_date.strftime('%Y-%m-%d')}"))
                
                # Pobierz dane
                count = self.data_manager.fetch_ohlcv_data(ccxt_symbol, timeframe, start_date)
                
                self.root.after(0, lambda: self.log(f"Pobrano {count} nowych rekord\u00f3w", "SUCCESS"))
                self.root.after(0, lambda: messagebox.showinfo("Sukces", f"Pobrano {count} nowych rekord\u00f3w dla {symbol} {timeframe}"))
                
            except Exception as e:
                error_msg = str(e)
                self.root.after(0, lambda: self.log(f"B\u0142\u0105d podczas pobierania: {error_msg}", "ERROR"))
                self.root.after(0, lambda: messagebox.showerror("B\u0142\u0105d", f"B\u0142\u0105d podczas pobierania danych: {error_msg}"))
            finally:
                self.root.after(0, self.enable_buttons)
        
        if not self.data_manager.is_connected():
            messagebox.showerror("B\u0142\u0105d", "Brak po\u0142\u0105czenia z MEXC")
            return
        
        threading.Thread(target=download, daemon=True).start()
    
    def update_data(self):
        """
        Aktualizuje istniej\u0105ce dane w osobnym w\u0105tku.
        """
        def update():
            try:
                self.root.after(0, self.disable_buttons)
                
                # Pobierz parametry
                symbol = self.symbol_var.get()
                timeframe = self.timeframe_var.get()
                
                # Konwertuj symbol do formatu CCXT
                ccxt_symbol = self.data_manager.convert_symbol_to_ccxt(symbol)
                
                self.root.after(0, lambda: self.log(f"Rozpoczynam aktualizacj\u0119 {symbol} ({ccxt_symbol}) {timeframe}"))
                
                # Aktualizuj dane
                count = self.data_manager.update_data(ccxt_symbol, timeframe)
                
                self.root.after(0, lambda: self.log(f"Zaktualizowano {count} nowych rekord\u00f3w", "SUCCESS"))
                self.root.after(0, lambda: messagebox.showinfo("Sukces", f"Zaktualizowano {count} nowych rekord\u00f3w dla {symbol} {timeframe}"))
                
            except Exception as e:
                error_msg = str(e)
                self.root.after(0, lambda: self.log(f"B\u0142\u0105d podczas aktualizacji: {error_msg}", "ERROR"))
                self.root.after(0, lambda: messagebox.showerror("B\u0142\u0105d", f"B\u0142\u0105d podczas aktualizacji: {error_msg}"))
            finally:
                self.root.after(0, self.enable_buttons)
        
        if not self.data_manager.is_connected():
            messagebox.showerror("B\u0142\u0105d", "Brak po\u0142\u0105czenia z MEXC")
            return
        
        threading.Thread(target=update, daemon=True).start()
    
    def check_data(self):
        """
        Sprawdza pokrycie danych w bazie.
        """
        try:
            symbol = self.symbol_var.get()
            timeframe = self.timeframe_var.get()
            
            # Konwertuj symbol do formatu CCXT dla zapytania do bazy
            ccxt_symbol = self.data_manager.convert_symbol_to_ccxt(symbol)
            
            self.log(f"Sprawdzam dane dla {symbol} ({ccxt_symbol}) {timeframe}")
            
            # Pobierz informacje o pokryciu dla konkretnego symbolu/timeframe
            coverage_info = self.data_manager.get_data_coverage_info(ccxt_symbol, timeframe)
            
            if coverage_info:
                info = coverage_info[0]
                if info['has_data']:
                    message = f"\\n=== POKRYCIE DANYCH {symbol} {timeframe} ===\\n"
                    message += f"Liczba rekord\u00f3w: {info['count']}\\n"
                    message += f"Od: {info['earliest_date'].strftime('%Y-%m-%d %H:%M:%S')}\\n"
                    message += f"Do: {info['latest_date'].strftime('%Y-%m-%d %H:%M:%S')}\\n"
                else:
                    message = f"\\nBrak danych dla {symbol} {timeframe}\\n"
            else:
                message = f"\\nBrak danych dla {symbol} {timeframe}\\n"
            
            # Pobierz tak\u017ce og\u00f3lne informacje o wszystkich danych
            all_coverage = self.data_manager.get_data_coverage_info()
            if all_coverage:
                message += "\\n=== WSZYSTKIE DANE W BAZIE ===\\n"
                for info in all_coverage:
                    display_symbol = self.data_manager.convert_symbol_to_display(info['symbol'])
                    message += f"{display_symbol} ({info['timeframe']}): {info['count']} rekord\u00f3w\\n"
            
            self.log(message)
            
        except Exception as e:
            error_msg = str(e)
            self.log(f"B\u0142\u0105d podczas sprawdzania danych: {error_msg}", "ERROR")
            messagebox.showerror("B\u0142\u0105d", f"B\u0142\u0105d podczas sprawdzania danych: {error_msg}")


class GUILogHandler(logging.Handler):
    """
    Custom logging handler do wysy\u0142ania log\u00f3w do GUI.
    """
    def __init__(self, gui):
        super().__init__()
        self.gui = gui
    
    def emit(self, record):
        """
        Wysy\u0142a log do GUI.
        
        Args:
            record: Rekord logu
        """
        try:
            message = self.format(record)
            # U\u017cyj root.after \u017ceby bezpiecznie wywo\u0142a\u0107 z w\u0105tku
            self.gui.root.after(0, lambda: self.gui.log(message, record.levelname))
        except Exception:
            # Ignoruj b\u0142\u0119dy logu \u017ceby nie blokowa\u0107 aplikacji
            pass


def main():
    """
    G\u0142\u00f3wna funkcja uruchamiaj\u0105ca aplikacj\u0119.
    """
    root = tk.Tk()
    app = PixelGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()