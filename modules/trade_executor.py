"""
Módulo de Execução de Trades - Bot Maria Helena v2
Autor: Marcos - Engenheiro de Software & AI

Melhorias sobre v1:
- Validação de saldo antes de operar
- Retry automático em caso de falha de API
- Log estruturado de todas as operações
- Integração com RiskManager para position sizing
- Suporte a OCO (One-Cancels-Other) para SL/TP automático
"""
import logging
import math
import time
from binance.client import Client
from binance.exceptions import BinanceAPIException
from core.risk_manager import RiskManager
from config.settings import TradingConfig

logger = logging.getLogger('MariaHelena.Executor')


class TradeExecutor:
    """Executor de trades com validações e proteções integradas."""

    def __init__(self, client: Client, risk_manager: RiskManager):
        self.client = client
        self.risk_manager = risk_manager
        self.config = TradingConfig()
        self._symbol_info = None

    def execute(self, decision: str, price: float, sl_pct: float, tp_pct: float) -> dict:
        """
        Executa a decisão de trade com todas as validações.

        Retorna um dict com o resultado da operação:
        {
            'action': 'BUY'|'SELL'|'HOLD',
            'success': bool,
            'pnl': float,
            'details': str
        }
        """
        # 1. Verificar permissão do Risk Manager
        can_trade, reason = self.risk_manager.can_trade()
        if not can_trade:
            logger.warning(f"Trade bloqueado: {reason}")
            return {
                'action': 'BLOCKED',
                'success': False,
                'pnl': 0.0,
                'details': reason,
            }

        # 2. Obter informações do símbolo (cache)
        if not self._symbol_info:
            self._symbol_info = self.client.get_symbol_info(self.config.SYMBOL)

        # 3. Executar a decisão
        if decision == "COMPRA":
            return self._execute_buy(price, sl_pct, tp_pct)
        elif decision == "VENDA":
            return self._execute_sell()
        else:
            return {
                'action': 'HOLD',
                'success': True,
                'pnl': 0.0,
                'details': 'Sem ação necessária',
            }

    def _execute_buy(self, price: float, sl_pct: float, tp_pct: float) -> dict:
        """Executa ordem de compra com OCO para SL/TP."""
        try:
            # Verificar se já está em posição
            btc_balance = float(
                self.client.get_asset_balance(asset=self.config.BASE_ASSET)['free']
            )
            min_btc = 0.00005
            if btc_balance > min_btc:
                return {
                    'action': 'HOLD',
                    'success': True,
                    'pnl': 0.0,
                    'details': f'Já em posição ({btc_balance:.6f} BTC)',
                }

            # Calcular tamanho da posição via Risk Manager
            position_size = self.risk_manager.calculate_position_size(sl_pct)
            if position_size <= 0:
                return {
                    'action': 'BLOCKED',
                    'success': False,
                    'pnl': 0.0,
                    'details': 'Position size calculado como zero',
                }

            # Verificar saldo USDT disponível
            usdt_balance = float(
                self.client.get_asset_balance(asset=self.config.QUOTE_ASSET)['free']
            )
            position_size = min(position_size, usdt_balance * 0.99)  # Margem para taxas

            if position_size < 10:  # Mínimo da Binance
                return {
                    'action': 'BLOCKED',
                    'success': False,
                    'pnl': 0.0,
                    'details': f'Saldo insuficiente: ${usdt_balance:.2f}',
                }

            # Executar compra a mercado (com retry)
            buy_order = self._retry_api_call(
                self.client.order_market_buy,
                symbol=self.config.SYMBOL,
                quoteOrderQty=round(position_size, 2)
            )

            bought_qty = sum(float(fill['qty']) for fill in buy_order['fills'])
            avg_price = sum(
                float(fill['price']) * float(fill['qty'])
                for fill in buy_order['fills']
            ) / bought_qty

            logger.info(
                f"COMPRA executada: {bought_qty:.6f} BTC @ ${avg_price:,.2f} "
                f"(total: ${position_size:,.2f})"
            )

            # Colocar OCO (Stop-Loss + Take-Profit)
            self._place_oco_order(bought_qty, avg_price, sl_pct, tp_pct)

            return {
                'action': 'BUY',
                'success': True,
                'pnl': 0.0,
                'details': (
                    f'Compra: {bought_qty:.6f} BTC @ ${avg_price:,.2f} | '
                    f'SL: {sl_pct*100:.1f}% | TP: {tp_pct*100:.1f}%'
                ),
            }

        except BinanceAPIException as e:
            logger.error(f"Erro API na compra: {e.message}")
            return {
                'action': 'ERROR',
                'success': False,
                'pnl': 0.0,
                'details': f'Erro API: {e.message}',
            }
        except Exception as e:
            logger.error(f"Erro inesperado na compra: {e}")
            return {
                'action': 'ERROR',
                'success': False,
                'pnl': 0.0,
                'details': f'Erro: {e}',
            }

    def _execute_sell(self) -> dict:
        """Executa ordem de venda (saída de posição)."""
        try:
            btc_balance = float(
                self.client.get_asset_balance(asset=self.config.BASE_ASSET)['free']
            )
            min_btc = 0.00005
            if btc_balance <= min_btc:
                return {
                    'action': 'HOLD',
                    'success': True,
                    'pnl': 0.0,
                    'details': 'Sem posição para vender',
                }

            # Cancelar ordens abertas (OCO)
            try:
                open_orders = self.client.get_open_orders(symbol=self.config.SYMBOL)
                if open_orders:
                    self.client.cancel_open_orders(symbol=self.config.SYMBOL)
                    logger.info("Ordens OCO canceladas antes da venda")
                    time.sleep(1)
            except Exception:
                pass

            # Ajustar precisão da quantidade
            qty_precision = self._get_quantity_precision()
            sell_qty = self._adjust_precision(btc_balance, qty_precision)

            # Executar venda a mercado (com retry)
            sell_order = self._retry_api_call(
                self.client.order_market_sell,
                symbol=self.config.SYMBOL,
                quantity=sell_qty
            )

            total_received = sum(
                float(fill['price']) * float(fill['qty'])
                for fill in sell_order['fills']
            )

            logger.info(
                f"VENDA executada: {sell_qty:.6f} BTC | "
                f"Recebido: ${total_received:,.2f}"
            )

            return {
                'action': 'SELL',
                'success': True,
                'pnl': 0.0,  # P&L será calculado pelo TradeLogger
                'details': f'Venda: {sell_qty:.6f} BTC | Recebido: ${total_received:,.2f}',
            }

        except BinanceAPIException as e:
            logger.error(f"Erro API na venda: {e.message}")
            return {
                'action': 'ERROR',
                'success': False,
                'pnl': 0.0,
                'details': f'Erro API: {e.message}',
            }
        except Exception as e:
            logger.error(f"Erro inesperado na venda: {e}")
            return {
                'action': 'ERROR',
                'success': False,
                'pnl': 0.0,
                'details': f'Erro: {e}',
            }

    def _place_oco_order(self, quantity: float, entry_price: float,
                         sl_pct: float, tp_pct: float):
        """Coloca ordem OCO (One-Cancels-Other) para SL e TP."""
        try:
            price_precision = self._get_price_precision()
            qty_precision = self._get_quantity_precision()

            sl_price = self._adjust_precision(
                entry_price * (1 - sl_pct), price_precision
            )
            tp_price = self._adjust_precision(
                entry_price * (1 + tp_pct), price_precision
            )
            adj_qty = self._adjust_precision(quantity, qty_precision)

            self._retry_api_call(
                self.client.create_oco_order,
                symbol=self.config.SYMBOL,
                side='SELL',
                quantity=adj_qty,
                price=tp_price,
                stopPrice=sl_price,
                stopLimitPrice=sl_price,
                stopLimitTimeInForce='GTC'
            )

            logger.info(
                f"OCO colocada: TP=${tp_price:,.2f} ({tp_pct*100:.1f}%) | "
                f"SL=${sl_price:,.2f} ({sl_pct*100:.1f}%)"
            )

        except Exception as e:
            logger.error(f"Erro ao colocar OCO: {e}")

    # ================================================================
    # UTILITÁRIOS
    # ================================================================

    def _retry_api_call(self, func, max_retries=3, **kwargs):
        """Executa chamada de API com retry automático."""
        for attempt in range(max_retries):
            try:
                return func(**kwargs)
            except BinanceAPIException as e:
                if attempt < max_retries - 1:
                    wait_time = (attempt + 1) * 2
                    logger.warning(
                        f"Tentativa {attempt+1}/{max_retries} falhou: {e.message}. "
                        f"Aguardando {wait_time}s..."
                    )
                    time.sleep(wait_time)
                else:
                    raise

    def _get_price_precision(self) -> int:
        """Obtém a precisão de preço do símbolo."""
        if self._symbol_info:
            for f in self._symbol_info.get('filters', []):
                if f['filterType'] == 'PRICE_FILTER':
                    tick_size = f['tickSize']
                    return max(0, len(tick_size.rstrip('0').split('.')[-1]))
        return 2

    def _get_quantity_precision(self) -> int:
        """Obtém a precisão de quantidade do símbolo."""
        if self._symbol_info:
            for f in self._symbol_info.get('filters', []):
                if f['filterType'] == 'LOT_SIZE':
                    step_size = f['stepSize']
                    return max(0, len(step_size.rstrip('0').split('.')[-1]))
        return 6

    @staticmethod
    def _adjust_precision(value: float, precision: int) -> float:
        """Ajusta valor para a precisão desejada (arredondamento para baixo)."""
        factor = 10 ** precision
        return math.floor(value * factor) / factor
