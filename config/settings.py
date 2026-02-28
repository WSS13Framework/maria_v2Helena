"""
Configurações Centrais do Bot Maria Helena v2
Autor: Marcos - Engenheiro de Software & AI

Todas as regras de risco imutáveis do plano VIP estão definidas aqui.
"""
import os
from dotenv import load_dotenv

load_dotenv(override=True)

# ============================================================
# REGRAS DE RISCO IMUTÁVEIS (NÃO ALTERAR SEM APROVAÇÃO)
# Baseadas no Plano de Negócios MVP VIP
# ============================================================

class RiskRules:
    """Regras de risco imutáveis do programa VIP."""

    # Risco por trade: máximo 2% do capital
    MAX_RISK_PER_TRADE_PCT = 0.02

    # Stop-Loss padrão: 1.5% a 3% (adaptativo via ATR)
    DEFAULT_STOP_LOSS_PCT = 0.02
    MIN_STOP_LOSS_PCT = 0.015
    MAX_STOP_LOSS_PCT = 0.03

    # Take-Profit padrão: relação risco/recompensa mínima de 1:2
    MIN_RISK_REWARD_RATIO = 2.0
    DEFAULT_TAKE_PROFIT_PCT = 0.04

    # Drawdown diário máximo: 5% do capital
    MAX_DAILY_DRAWDOWN_PCT = 0.05

    # Drawdown total máximo: 15% do capital
    MAX_TOTAL_DRAWDOWN_PCT = 0.15

    # Máximo de operações por dia
    MAX_DAILY_TRADES = 8

    # Capital mínimo para ENTRAR no programa VIP
    MIN_CAPITAL_ENTRY_USD = 300.0
    # Capital mínimo para OPERAR (margem de segurança)
    MIN_CAPITAL_USD = 250.0
    MAX_CAPITAL_USD = 50000.0

    # Alavancagem: PROIBIDA
    LEVERAGE_ALLOWED = False

    # Período de saque: a cada 30 dias
    WITHDRAWAL_PERIOD_DAYS = 30


# ============================================================
# CONFIGURAÇÕES DE TRADING
# ============================================================

class TradingConfig:
    """Configurações operacionais de trading."""

    SYMBOL = 'BTCUSDT'
    BASE_ASSET = 'BTC'
    QUOTE_ASSET = 'USDT'
    INTERVAL = '15m'
    LOOP_INTERVAL_SECONDS = 300  # 5 minutos

    # Indicadores técnicos
    EMA_FAST = 12
    EMA_SLOW = 26
    RSI_PERIOD = 14
    RSI_OVERBOUGHT = 70
    RSI_OVERSOLD = 30
    ATR_PERIOD = 14
    BOLLINGER_PERIOD = 20
    BOLLINGER_STD = 2
    VOLUME_MA_PERIOD = 20


# ============================================================
# CONFIGURAÇÕES DE API
# ============================================================

class APIConfig:
    """Configurações de APIs externas."""

    BINANCE_API_KEY = os.getenv("BINANCE_API_KEY")
    BINANCE_API_SECRET = os.getenv("BINANCE_API_SECRET")
    NEWS_API_KEY = os.getenv("NEWS_API_KEY")
    TWITTER_BEARER_TOKEN = os.getenv("TWITTER_BEARER_TOKEN")

    # IDs de contas influentes para monitorar
    TWITTER_USER_IDS = ["44196397", "943801494293430272"]


# ============================================================
# CONFIGURAÇÕES DO SISTEMA
# ============================================================

class SystemConfig:
    """Configurações do sistema e logging."""

    LOG_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'logs')
    DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'data')
    INVESTORS_FILE = os.path.join(DATA_DIR, 'investors.json')
    TRADES_DB = os.path.join(DATA_DIR, 'trades.db')

    # Máximo de investidores VIP
    MAX_VIP_INVESTORS = 10
