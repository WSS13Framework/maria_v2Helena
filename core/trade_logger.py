"""
Módulo de Logging e Persistência - Bot Maria Helena v2
Autor: Marcos - Engenheiro de Software & AI

Responsabilidades:
- Logging estruturado em arquivo e console
- Persistência de trades em banco SQLite
- Geração de relatórios de performance
"""
import logging
import sqlite3
import os
from datetime import datetime
from config.settings import SystemConfig


def setup_logging(investor_id: str = "system") -> logging.Logger:
    """
    Configura o sistema de logging com saída para arquivo e console.
    Cada investidor tem seu próprio arquivo de log.
    """
    os.makedirs(SystemConfig.LOG_DIR, exist_ok=True)

    logger = logging.getLogger('MariaHelena')
    logger.setLevel(logging.DEBUG)

    # Evitar duplicação de handlers
    if logger.handlers:
        return logger

    # Formato do log
    formatter = logging.Formatter(
        '%(asctime)s | %(name)s | %(levelname)s | %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )

    # Handler para arquivo
    log_file = os.path.join(SystemConfig.LOG_DIR, f'{investor_id}_{datetime.now():%Y%m%d}.log')
    file_handler = logging.FileHandler(log_file, encoding='utf-8')
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(formatter)

    # Handler para console
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(formatter)

    logger.addHandler(file_handler)
    logger.addHandler(console_handler)

    return logger


class TradeDatabase:
    """Banco de dados SQLite para persistência de trades e performance."""

    def __init__(self):
        os.makedirs(SystemConfig.DATA_DIR, exist_ok=True)
        self.db_path = SystemConfig.TRADES_DB
        self._init_db()

    def _init_db(self):
        """Cria as tabelas se não existirem."""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute('''
                CREATE TABLE IF NOT EXISTS trades (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    investor_id TEXT NOT NULL,
                    timestamp TEXT NOT NULL,
                    action TEXT NOT NULL,
                    symbol TEXT NOT NULL,
                    quantity REAL,
                    price REAL,
                    total_usd REAL,
                    stop_loss REAL,
                    take_profit REAL,
                    pnl REAL DEFAULT 0,
                    status TEXT DEFAULT 'OPEN',
                    ta_score INTEGER,
                    sentiment_score INTEGER,
                    details TEXT
                )
            ''')
            conn.execute('''
                CREATE TABLE IF NOT EXISTS daily_summary (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    investor_id TEXT NOT NULL,
                    date TEXT NOT NULL,
                    starting_capital REAL,
                    ending_capital REAL,
                    daily_pnl REAL,
                    trades_count INTEGER,
                    wins INTEGER,
                    losses INTEGER,
                    max_drawdown_pct REAL,
                    UNIQUE(investor_id, date)
                )
            ''')
            conn.execute('''
                CREATE TABLE IF NOT EXISTS investors (
                    id TEXT PRIMARY KEY,
                    name TEXT,
                    initial_capital REAL,
                    join_date TEXT,
                    status TEXT DEFAULT 'ACTIVE'
                )
            ''')
            conn.commit()

    def log_trade(self, investor_id: str, action: str, symbol: str,
                  quantity: float = 0, price: float = 0, total_usd: float = 0,
                  stop_loss: float = 0, take_profit: float = 0,
                  ta_score: int = 0, sentiment_score: int = 0,
                  details: str = ""):
        """Registra um trade no banco de dados."""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute('''
                INSERT INTO trades
                (investor_id, timestamp, action, symbol, quantity, price,
                 total_usd, stop_loss, take_profit, ta_score, sentiment_score, details)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                investor_id,
                datetime.now().isoformat(),
                action, symbol, quantity, price, total_usd,
                stop_loss, take_profit, ta_score, sentiment_score, details
            ))
            conn.commit()

    def save_daily_summary(self, investor_id: str, starting_capital: float,
                           ending_capital: float, daily_pnl: float,
                           trades_count: int, wins: int, losses: int,
                           max_drawdown_pct: float):
        """Salva o resumo diário de performance."""
        today = datetime.now().strftime('%Y-%m-%d')
        with sqlite3.connect(self.db_path) as conn:
            conn.execute('''
                INSERT OR REPLACE INTO daily_summary
                (investor_id, date, starting_capital, ending_capital,
                 daily_pnl, trades_count, wins, losses, max_drawdown_pct)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                investor_id, today, starting_capital, ending_capital,
                daily_pnl, trades_count, wins, losses, max_drawdown_pct
            ))
            conn.commit()

    def register_investor(self, investor_id: str, name: str, initial_capital: float):
        """Registra um novo investidor VIP."""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute('''
                INSERT OR IGNORE INTO investors (id, name, initial_capital, join_date)
                VALUES (?, ?, ?, ?)
            ''', (investor_id, name, initial_capital, datetime.now().isoformat()))
            conn.commit()

    def get_investor_performance(self, investor_id: str) -> dict:
        """Retorna métricas de performance de um investidor."""
        with sqlite3.connect(self.db_path) as conn:
            # Total de trades
            cursor = conn.execute(
                'SELECT COUNT(*) FROM trades WHERE investor_id = ? AND action IN ("BUY", "SELL")',
                (investor_id,)
            )
            total_trades = cursor.fetchone()[0]

            # Trades dos últimos 30 dias
            cursor = conn.execute('''
                SELECT SUM(daily_pnl), COUNT(*), SUM(wins), SUM(losses)
                FROM daily_summary WHERE investor_id = ?
            ''', (investor_id,))
            row = cursor.fetchone()

            return {
                'investor_id': investor_id,
                'total_trades': total_trades,
                'total_pnl': row[0] or 0,
                'total_days': row[1] or 0,
                'total_wins': row[2] or 0,
                'total_losses': row[3] or 0,
            }
