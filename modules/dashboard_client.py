"""
Módulo de Integração Bot → Dashboard
Autor: Marcos - Engenheiro de Software & AI

Envia trades, atualizações de capital e alertas para o dashboard web
em tempo real via API REST.
"""
import os
import logging
import requests
from datetime import datetime
from dotenv import load_dotenv

load_dotenv(override=True)

logger = logging.getLogger("MH.DashboardClient")


class DashboardClient:
    """Cliente para comunicação com o Dashboard Maria Helena."""

    def __init__(self):
        self.api_url = os.getenv("DASHBOARD_API_URL", "http://localhost:3000")
        self.api_key = os.getenv("DASHBOARD_BOT_API_KEY", "")
        self.enabled = bool(self.api_url and self.api_key)
        self.timeout = 10  # segundos

        if self.enabled:
            logger.info(f"📡 Dashboard Client ativo → {self.api_url}")
        else:
            logger.warning("⚠️ Dashboard Client DESATIVADO (sem DASHBOARD_API_URL ou DASHBOARD_BOT_API_KEY)")

    def _headers(self):
        """Headers padrão para autenticação."""
        return {
            "Content-Type": "application/json",
            "X-Bot-Api-Key": self.api_key
        }

    def _post(self, endpoint: str, data: dict) -> dict:
        """Envia POST para o dashboard. Retorna resposta ou erro."""
        if not self.enabled:
            return {"ok": False, "error": "Dashboard client desativado"}

        url = f"{self.api_url}/api/bot{endpoint}"
        try:
            resp = requests.post(url, json=data, headers=self._headers(), timeout=self.timeout)
            if resp.status_code == 200:
                result = resp.json()
                logger.info(f"✅ Dashboard {endpoint}: {result.get('message', 'OK')}")
                return result
            else:
                error_msg = resp.text[:200]
                logger.error(f"❌ Dashboard {endpoint} HTTP {resp.status_code}: {error_msg}")
                return {"ok": False, "error": error_msg}
        except requests.exceptions.ConnectionError:
            logger.warning(f"⚠️ Dashboard offline — trade será registrado localmente")
            return {"ok": False, "error": "connection_error"}
        except requests.exceptions.Timeout:
            logger.warning(f"⚠️ Dashboard timeout — trade será registrado localmente")
            return {"ok": False, "error": "timeout"}
        except Exception as e:
            logger.error(f"❌ Dashboard erro inesperado: {e}")
            return {"ok": False, "error": str(e)}

    def send_trade(self, investor_id: str, trade_data: dict) -> dict:
        """
        Envia um trade executado para o dashboard.

        Args:
            investor_id: ID do investidor (ex: "INV001")
            trade_data: {
                "symbol": "BTCUSDT",
                "side": "BUY" ou "SELL",
                "entry_price": 64500.00,
                "quantity": 0.001,
                "stop_loss": 63500.00,
                "take_profit": 66500.00,
                "strategy": "EMA_CROSS + RSI_OVERSOLD",
                "confidence": 75
            }
        """
        payload = {
            "investorCode": investor_id,
            "symbol": trade_data.get("symbol", "BTCUSDT"),
            "side": trade_data.get("side", "BUY"),
            "entryPrice": trade_data.get("entry_price", 0),
            "quantity": trade_data.get("quantity", 0),
            "stopLoss": trade_data.get("stop_loss"),
            "takeProfit": trade_data.get("take_profit"),
            "strategy": trade_data.get("strategy", ""),
            "confidence": trade_data.get("confidence", 50)
        }
        return self._post("/trade", payload)

    def close_trade(self, investor_id: str, trade_id: int, exit_price: float, pnl: float) -> dict:
        """
        Fecha um trade no dashboard.

        Args:
            investor_id: ID do investidor
            trade_id: ID do trade no dashboard
            exit_price: Preço de saída
            pnl: Lucro/Prejuízo em USD
        """
        payload = {
            "investorCode": investor_id,
            "tradeId": trade_id,
            "exitPrice": exit_price,
            "pnl": pnl
        }
        return self._post("/trade/close", payload)

    def update_capital(self, investor_id: str, current_capital: float, daily_pnl: float = 0) -> dict:
        """
        Atualiza o capital de um investidor no dashboard.

        Args:
            investor_id: ID do investidor
            current_capital: Capital atual em USD
            daily_pnl: P&L do dia em USD
        """
        payload = {
            "investorCode": investor_id,
            "currentCapital": current_capital,
            "dailyPnl": daily_pnl
        }
        return self._post("/capital", payload)

    def send_alert(
        self, 
        investor_id: str, 
        alert_type: str, 
        message: str, 
        title: str = None,
        severity: str = "warning"
    ) -> dict:
        """
        Envia um alerta para o dashboard.

        Args:
        investor_id: ID do investidor (ou "SYSTEM" para alertas globais)
            alert_type: Tipo do alerta (circuit_breaker, api_failure, drawdown, etc.)
            message: Mensagem descritiva (obrigatória)
            title: Título do alerta (obrigatório, usa alert_type como fallback)
            severity: "info", "warning", "critical"
        """
        # Gerar título padrão se não fornecido
        if not title:
            title_map = {
                "circuit_breaker": "🛑 Circuit Breaker Ativado",
                "api_failure": "⚠️ Falha na API",
                "drawdown": "📉 Drawdown Crítico",
                "low_capital": "💰 Capital Insuficiente",
                "high_risk": "⚡ Risco Elevado",
                "system_error": "🔴 Erro do Sistema"
            }
            title = title_map.get(alert_type, f"Alerta: {alert_type}")
        
        payload = {
            "investorCode": investor_id,
            "type": alert_type,
            "title": title,  # ← NOVO CAMPO OBRIGATÓRIO
            "message": message,
            "severity": severity
        }
        return self._post("/alert", payload)

    def check_kill_switch(self, investor_id: str) -> bool:
        """
        Verifica se o Kill Switch está ativado para um investidor.
        Retorna True se o bot deve PARAR de operar.

        Args:
            investor_id: ID do investidor
        """
        if not self.enabled:
            return False

        url = f"{self.api_url}/api/bot/status/{investor_id}"
        try:
            resp = requests.get(url, headers=self._headers(), timeout=self.timeout)
            if resp.status_code == 200:
                data = resp.json()
                is_paused = data.get("status") == "paused"
                if is_paused:
                    logger.warning(f"🛑 Kill Switch ATIVO para {investor_id} — bot pausado")
                return is_paused
            return False
        except Exception:
            # Em caso de erro, NÃO parar o bot (fail-open)
            return False

    def heartbeat(self, investor_id: str, status: str = "running") -> dict:
        """
        Envia heartbeat para o dashboard (bot está vivo).

        Args:
            investor_id: ID do investidor
            status: "running", "idle", "analyzing"
        """
        payload = {
            "investorCode": investor_id,
            "status": status,
            "timestamp": datetime.utcnow().isoformat()
        }
        return self._post("/heartbeat", payload)


# Singleton global
dashboard = DashboardClient()
