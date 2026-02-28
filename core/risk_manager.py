"""
Módulo de Gerenciamento de Risco - Bot Maria Helena v2
Autor: Marcos - Engenheiro de Software & AI

Este módulo implementa TODAS as regras de risco imutáveis do plano VIP.
É o coração da proteção de capital dos investidores.
"""
import logging
from datetime import datetime, date
from config.settings import RiskRules

logger = logging.getLogger('MariaHelena.RiskManager')


class RiskManager:
    """
    Gerenciador de risco que implementa as regras imutáveis do MVP VIP.

    Responsabilidades:
    - Controlar drawdown diário (máx 5%)
    - Controlar drawdown total (máx 15%)
    - Calcular position sizing dinâmico (máx 2% por trade)
    - Limitar número de trades diários (máx 8)
    - Validar capital mínimo/máximo
    - Circuit breaker automático
    """

    def __init__(self, investor_id: str, initial_capital: float):
        self.investor_id = investor_id
        self.initial_capital = initial_capital
        self.high_water_mark = initial_capital
        self.current_capital = initial_capital

        # Tracking diário
        self._daily_start_capital = initial_capital
        self._daily_trades_count = 0
        self._daily_pnl = 0.0
        self._current_date = date.today()

        # Estado do circuit breaker
        self._daily_breaker_active = False
        self._total_breaker_active = False

        logger.info(
            f"[{investor_id}] RiskManager inicializado | "
            f"Capital: ${initial_capital:,.2f}"
        )

    # ================================================================
    # VALIDAÇÕES PRÉ-TRADE
    # ================================================================

    def validate_capital(self) -> tuple[bool, str]:
        """Valida se o capital está dentro dos limites VIP."""
        if self.current_capital < RiskRules.MIN_CAPITAL_USD:
            return False, (
                f"Capital ${self.current_capital:,.2f} abaixo do mínimo "
                f"${RiskRules.MIN_CAPITAL_USD:,.2f}"
            )
        if self.current_capital > RiskRules.MAX_CAPITAL_USD:
            return False, (
                f"Capital ${self.current_capital:,.2f} acima do máximo "
                f"${RiskRules.MAX_CAPITAL_USD:,.2f}"
            )
        return True, "Capital dentro dos limites"

    def can_trade(self) -> tuple[bool, str]:
        """
        Verifica TODAS as condições antes de permitir uma operação.
        Retorna (pode_operar, motivo).
        """
        self._check_new_day()

        # 1. Circuit breaker diário
        if self._daily_breaker_active:
            return False, (
                f"CIRCUIT BREAKER DIÁRIO ATIVO | "
                f"Perda diária: ${abs(self._daily_pnl):,.2f} "
                f"(limite: {RiskRules.MAX_DAILY_DRAWDOWN_PCT*100}%)"
            )

        # 2. Circuit breaker total
        if self._total_breaker_active:
            return False, (
                f"CIRCUIT BREAKER TOTAL ATIVO | "
                f"Drawdown total: {self._get_total_drawdown_pct()*100:.2f}% "
                f"(limite: {RiskRules.MAX_TOTAL_DRAWDOWN_PCT*100}%)"
            )

        # 3. Limite de trades diários
        if self._daily_trades_count >= RiskRules.MAX_DAILY_TRADES:
            return False, (
                f"Limite diário de trades atingido: "
                f"{self._daily_trades_count}/{RiskRules.MAX_DAILY_TRADES}"
            )

        # 4. Validação de capital
        valid, msg = self.validate_capital()
        if not valid:
            return False, msg

        return True, "Todas as verificações OK"

    # ================================================================
    # POSITION SIZING DINÂMICO
    # ================================================================

    def calculate_position_size(self, stop_loss_pct: float) -> float:
        """
        Calcula o tamanho da posição com base na regra dos 2%.

        Fórmula: position_size = (capital * max_risk) / stop_loss_pct

        Exemplo: Capital $300, risco 2%, SL 2%
        -> ($300 * 0.02) / 0.02 = $300 (posição máxima)

        Exemplo: Capital $300, risco 2%, SL 3%
        -> ($300 * 0.02) / 0.03 = $200 (posição reduzida)
        """
        if stop_loss_pct <= 0:
            logger.warning(f"[{self.investor_id}] Stop-loss inválido: {stop_loss_pct}")
            return 0.0

        max_risk_amount = self.current_capital * RiskRules.MAX_RISK_PER_TRADE_PCT
        position_size = max_risk_amount / stop_loss_pct

        # Nunca investir mais do que o capital disponível
        position_size = min(position_size, self.current_capital * 0.95)

        logger.info(
            f"[{self.investor_id}] Position sizing: "
            f"Capital=${self.current_capital:,.2f} | "
            f"Risco={RiskRules.MAX_RISK_PER_TRADE_PCT*100}% | "
            f"SL={stop_loss_pct*100:.1f}% | "
            f"Posição=${position_size:,.2f}"
        )
        return round(position_size, 2)

    def calculate_adaptive_stop_loss(self, atr_value: float, current_price: float) -> float:
        """
        Calcula stop-loss adaptativo baseado no ATR (Average True Range).
        O ATR mede a volatilidade real do mercado.

        SL = 1.5 * ATR / preço_atual (convertido em percentual)
        Limitado entre MIN_STOP_LOSS_PCT e MAX_STOP_LOSS_PCT.
        """
        if atr_value <= 0 or current_price <= 0:
            return RiskRules.DEFAULT_STOP_LOSS_PCT

        sl_pct = (1.5 * atr_value) / current_price
        sl_pct = max(RiskRules.MIN_STOP_LOSS_PCT, min(sl_pct, RiskRules.MAX_STOP_LOSS_PCT))

        logger.info(
            f"[{self.investor_id}] SL adaptativo: "
            f"ATR=${atr_value:,.2f} | SL={sl_pct*100:.2f}%"
        )
        return sl_pct

    def calculate_take_profit(self, stop_loss_pct: float) -> float:
        """
        Calcula take-profit com relação risco/recompensa mínima de 1:2.
        """
        tp_pct = stop_loss_pct * RiskRules.MIN_RISK_REWARD_RATIO
        return max(tp_pct, RiskRules.DEFAULT_TAKE_PROFIT_PCT)

    # ================================================================
    # TRACKING DE P&L E DRAWDOWN
    # ================================================================

    def register_trade_result(self, pnl: float):
        """
        Registra o resultado de um trade e atualiza todos os controles.
        pnl: lucro/perda em USD (positivo = lucro, negativo = perda)
        """
        self._check_new_day()

        self.current_capital += pnl
        self._daily_pnl += pnl
        self._daily_trades_count += 1

        # Atualizar high water mark
        if self.current_capital > self.high_water_mark:
            self.high_water_mark = self.current_capital

        # Verificar drawdown diário
        daily_dd_pct = abs(self._daily_pnl) / self._daily_start_capital if self._daily_pnl < 0 else 0
        if daily_dd_pct >= RiskRules.MAX_DAILY_DRAWDOWN_PCT:
            self._daily_breaker_active = True
            logger.critical(
                f"[{self.investor_id}] CIRCUIT BREAKER DIÁRIO ATIVADO! "
                f"Perda diária: {daily_dd_pct*100:.2f}% "
                f"(limite: {RiskRules.MAX_DAILY_DRAWDOWN_PCT*100}%)"
            )

        # Verificar drawdown total
        total_dd_pct = self._get_total_drawdown_pct()
        if total_dd_pct >= RiskRules.MAX_TOTAL_DRAWDOWN_PCT:
            self._total_breaker_active = True
            logger.critical(
                f"[{self.investor_id}] CIRCUIT BREAKER TOTAL ATIVADO! "
                f"Drawdown total: {total_dd_pct*100:.2f}% "
                f"(limite: {RiskRules.MAX_TOTAL_DRAWDOWN_PCT*100}%)"
            )

        logger.info(
            f"[{self.investor_id}] Trade registrado | "
            f"P&L: ${pnl:+,.2f} | "
            f"Capital: ${self.current_capital:,.2f} | "
            f"P&L diário: ${self._daily_pnl:+,.2f} | "
            f"Trades hoje: {self._daily_trades_count}/{RiskRules.MAX_DAILY_TRADES} | "
            f"DD total: {total_dd_pct*100:.2f}%"
        )

    def update_capital(self, new_capital: float):
        """Atualiza o capital atual (sincronização com a exchange)."""
        self.current_capital = new_capital
        if new_capital > self.high_water_mark:
            self.high_water_mark = new_capital

    # ================================================================
    # MÉTODOS INTERNOS
    # ================================================================

    def _check_new_day(self):
        """Reseta contadores diários se o dia mudou."""
        today = date.today()
        if today != self._current_date:
            logger.info(
                f"[{self.investor_id}] Novo dia detectado. "
                f"Resetando contadores diários. "
                f"P&L dia anterior: ${self._daily_pnl:+,.2f}"
            )
            self._current_date = today
            self._daily_start_capital = self.current_capital
            self._daily_trades_count = 0
            self._daily_pnl = 0.0
            self._daily_breaker_active = False
            # Nota: circuit breaker total NÃO reseta com novo dia

    def _get_total_drawdown_pct(self) -> float:
        """Calcula o drawdown total em relação ao high water mark."""
        if self.high_water_mark <= 0:
            return 0.0
        return max(0, (self.high_water_mark - self.current_capital) / self.high_water_mark)

    # ================================================================
    # RELATÓRIO DE STATUS
    # ================================================================

    def get_status(self) -> dict:
        """Retorna o status completo do gerenciador de risco."""
        self._check_new_day()
        
        # Calcular drawdown diário
        daily_drawdown_pct = 0.0
        if self._daily_pnl < 0 and self._daily_start_capital > 0:
            daily_drawdown_pct = (abs(self._daily_pnl) / self._daily_start_capital) * 100
        
        return {
            'investor_id': self.investor_id,
            'initial_capital': self.initial_capital,
            'current_capital': self.current_capital,
            'high_water_mark': self.high_water_mark,
            'total_return_pct': ((self.current_capital - self.initial_capital) / self.initial_capital) * 100,
            'total_drawdown_pct': self._get_total_drawdown_pct() * 100,
            'daily_drawdown_pct': daily_drawdown_pct,  # ← NOVO CAMPO
            'daily_pnl': self._daily_pnl,
            'daily_start_capital': self._daily_start_capital,  # ← NOVO CAMPO (ajuda debug)
            'daily_trades': self._daily_trades_count,
            'daily_breaker_active': self._daily_breaker_active,
            'total_breaker_active': self._total_breaker_active,
        }
