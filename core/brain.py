"""
Módulo Cérebro - Bot Maria Helena v2
Autor: Marcos - Engenheiro de Software & AI

O cérebro do bot orquestra todos os módulos:
1. Análise Técnica (score -100 a +100)
2. Análise de Sentimento (score -100 a +100)
3. Risk Manager (validação e position sizing)
4. Executor (execução com proteções)
5. Logger (persistência e relatórios)
6. Dashboard Client (envio de dados em tempo real)

A decisão final é baseada em um score ponderado:
- Análise Técnica: 60% do peso
- Sentimento: 40% do peso
- Score final >= 30: COMPRA
- Score final <= -30: VENDA
- Caso contrário: NEUTRO
"""
import logging
from modules.technical_analysis import TechnicalAnalyzer
from modules.sentiment_analysis import SentimentAnalyzer
from modules.trade_executor import TradeExecutor
from modules.dashboard_client import dashboard
from core.risk_manager import RiskManager
from core.trade_logger import TradeDatabase
from config.settings import TradingConfig

logger = logging.getLogger('MariaHelena.Brain')

# Pesos para a decisão final
TA_WEIGHT = 0.60
SENTIMENT_WEIGHT = 0.40
BUY_THRESHOLD = 30
SELL_THRESHOLD = -30


class TradingBrain:
    """
    Cérebro do bot que toma decisões baseadas em múltiplos módulos.
    Cada investidor tem sua própria instância do Brain.
    """

    def __init__(self, client, risk_manager: RiskManager, trade_db: TradeDatabase):
        self.client = client
        self.risk_manager = risk_manager
        self.trade_db = trade_db
        self.config = TradingConfig()

        # Módulos
        self.ta = TechnicalAnalyzer()
        self.sentiment = SentimentAnalyzer()
        self.executor = TradeExecutor(client, risk_manager)

        self.investor_id = risk_manager.investor_id

    def run_cycle(self) -> dict:
        """
        Executa um ciclo completo de análise e decisão.

        Fluxo:
        1. Verificar Kill Switch no dashboard
        2. Verificar se pode operar (Risk Manager)
        3. Análise Técnica
        4. Análise de Sentimento
        5. Calcular score final ponderado
        6. Tomar decisão
        7. Executar (se aplicável)
        8. Registrar no banco de dados
        9. Enviar dados para o dashboard

        Retorna dict com o resultado completo do ciclo.
        """
        cycle_result = {
            'investor_id': self.investor_id,
            'ta': None,
            'sentiment': None,
            'final_score': 0,
            'decision': 'AGUARDAR',
            'execution': None,
            'risk_status': None,
        }

        # 0. Enviar heartbeat para o dashboard
        dashboard.heartbeat(self.investor_id, "analyzing")

        # 1. Verificar Kill Switch no dashboard
        if dashboard.check_kill_switch(self.investor_id):
            logger.warning(f"[{self.investor_id}] 🛑 KILL SWITCH ATIVO — ciclo cancelado")
            cycle_result['decision'] = 'KILL SWITCH ATIVO'
            dashboard.send_alert(
                self.investor_id,
                "kill_switch",
                f"Bot pausado via Kill Switch para {self.investor_id}",
                "warning"
            )
            return cycle_result

        # 2. Verificar permissão do Risk Manager
        can_trade, reason = self.risk_manager.can_trade()
        if not can_trade:
            logger.warning(f"[{self.investor_id}] Operação bloqueada: {reason}")
            cycle_result['decision'] = f'BLOQUEADO: {reason}'
            cycle_result['risk_status'] = self.risk_manager.get_status()

            # Enviar alerta ao dashboard se for circuit breaker
            if "drawdown" in reason.lower() or "circuit" in reason.lower():
                dashboard.send_alert(
                    self.investor_id,
                    "circuit_breaker",
                    f"Circuit Breaker ativado: {reason}",
                    "critical"
                )

            self._log_cycle(cycle_result)
            self._send_capital_update()
            return cycle_result

        # 3. Análise Técnica
        logger.info(f"[{self.investor_id}] [1/4] Executando Análise Técnica...")
        ta_result = self.ta.analyze(self.client)
        cycle_result['ta'] = ta_result

        if ta_result['signal'] == 'ERRO':
            logger.error(f"[{self.investor_id}] Erro na análise técnica")
            cycle_result['decision'] = 'ERRO: Análise técnica falhou'
            dashboard.send_alert(
                self.investor_id,
                "api_failure",
                "Falha na análise técnica — dados de mercado indisponíveis",
                "critical"
            )
            self._log_cycle(cycle_result)
            return cycle_result

        # 4. Análise de Sentimento
        logger.info(f"[{self.investor_id}] [2/4] Executando Análise de Sentimento...")
        sent_result = self.sentiment.analyze()
        cycle_result['sentiment'] = sent_result

        # 5. Calcular score final ponderado
        logger.info(f"[{self.investor_id}] [3/4] Calculando decisão final...")
        final_score = (
            ta_result['score'] * TA_WEIGHT +
            sent_result['score'] * SENTIMENT_WEIGHT
        )
        cycle_result['final_score'] = round(final_score)

        # 6. Tomar decisão
        if final_score >= BUY_THRESHOLD:
            decision = "COMPRA"
        elif final_score <= SELL_THRESHOLD:
            decision = "VENDA"
        else:
            decision = "NEUTRO"

        cycle_result['decision'] = decision

        logger.info(
            f"[{self.investor_id}] Score Final: {final_score:+.0f} "
            f"(TA={ta_result['score']:+d} x {TA_WEIGHT:.0%} + "
            f"Sent={sent_result['score']:+d} x {SENTIMENT_WEIGHT:.0%}) "
            f"-> {decision}"
        )

        # 7. Executar (se aplicável)
        logger.info(f"[{self.investor_id}] [4/4] Executando decisão...")
        if decision in ("COMPRA", "VENDA"):
            # Calcular SL adaptativo via ATR
            atr = ta_result.get('atr', 0)
            price = ta_result.get('price', 0)
            sl_pct = self.risk_manager.calculate_adaptive_stop_loss(atr, price)
            tp_pct = self.risk_manager.calculate_take_profit(sl_pct)

            exec_result = self.executor.execute(decision, price, sl_pct, tp_pct)
            cycle_result['execution'] = exec_result

            # 8. Registrar trade no banco e enviar ao dashboard
            if exec_result['success'] and exec_result['action'] in ('BUY', 'SELL'):
                self.trade_db.log_trade(
                    investor_id=self.investor_id,
                    action=exec_result['action'],
                    symbol=self.config.SYMBOL,
                    price=price,
                    stop_loss=sl_pct,
                    take_profit=tp_pct,
                    ta_score=ta_result['score'],
                    sentiment_score=sent_result['score'],
                    details=exec_result['details'],
                )

                # Enviar trade para o dashboard
                trade_data = {
                    "symbol": self.config.SYMBOL,
                    "side": exec_result['action'],
                    "entry_price": price,
                    "quantity": exec_result.get('quantity', 0),
                    "stop_loss": price * (1 - sl_pct) if exec_result['action'] == 'BUY' else price * (1 + sl_pct),
                    "take_profit": price * (1 + tp_pct) if exec_result['action'] == 'BUY' else price * (1 - tp_pct),
                    "strategy": f"TA({ta_result['score']:+d}) + SENT({sent_result['score']:+d})",
                    "confidence": min(abs(cycle_result['final_score']), 100),
                }
                dashboard.send_trade(self.investor_id, trade_data)

                logger.info(
                    f"[{self.investor_id}] 📡 Trade enviado ao dashboard: "
                    f"{exec_result['action']} {self.config.SYMBOL} @ ${price:,.2f}"
                )
        else:
            cycle_result['execution'] = {
                'action': 'HOLD',
                'success': True,
                'details': 'Score insuficiente para ação',
            }

        # 9. Status do Risk Manager e atualização de capital
        cycle_result['risk_status'] = self.risk_manager.get_status()
        self._send_capital_update()

        # Heartbeat final
        dashboard.heartbeat(self.investor_id, "running")

        self._log_cycle(cycle_result)
        return cycle_result

    def _send_capital_update(self):
        """Envia atualização de capital para o dashboard."""
        try:
            status = self.risk_manager.get_status()
            dashboard.update_capital(
                self.investor_id,
                current_capital=status.get('current_capital', 0),
                daily_pnl=status.get('daily_pnl', 0)
            )
        except Exception as e:
            logger.warning(f"[{self.investor_id}] Falha ao enviar capital ao dashboard: {e}")

    def _log_cycle(self, result: dict):
        """Loga o resumo do ciclo."""
        risk = result.get('risk_status', {})
        logger.info(
            f"[{self.investor_id}] === RESUMO DO CICLO === | "
            f"Decisão: {result['decision']} | "
            f"Score: {result['final_score']:+d} | "
            f"Capital: ${risk.get('current_capital', 0):,.2f} | "
            f"DD Total: {risk.get('total_drawdown_pct', 0):.2f}% | "
            f"Trades Hoje: {risk.get('daily_trades', 0)}"
        )
