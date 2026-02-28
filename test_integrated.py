"""
Teste Integrado: Bot Maria Helena v2 + Binance + Dashboard
Autor: Marcos - Engenheiro de Software & AI

Este script testa o fluxo completo:
1. Conecta à Binance (API real)
2. Executa análise técnica e sentimento
3. Envia dados para o dashboard web
4. Verifica Kill Switch
"""
import os
import sys
import json
import logging
from datetime import datetime
from dotenv import load_dotenv

load_dotenv(override=True)

# Configurar logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s | %(name)-20s | %(levelname)-7s | %(message)s',
    datefmt='%H:%M:%S'
)
logger = logging.getLogger('MH.IntegrationTest')

def test_step(name, func):
    """Executa um passo de teste com tratamento de erro."""
    print(f"\n{'='*60}")
    print(f"  🧪 TESTE: {name}")
    print(f"{'='*60}")
    try:
        result = func()
        print(f"  ✅ SUCESSO: {name}")
        return result
    except Exception as e:
        print(f"  ❌ FALHA: {name}")
        print(f"     Erro: {e}")
        import traceback
        traceback.print_exc()
        return None


def main():
    print("\n" + "🤖" * 30)
    print("  MARIA HELENA v2 — TESTE INTEGRADO")
    print("  Bot + Binance + Dashboard")
    print("🤖" * 30)

    results = {}

    # ============================================================
    # TESTE 1: Conexão com a Binance
    # ============================================================
    def test_binance():
        from binance.client import Client
        from config.settings import APIConfig

        api_key = APIConfig.BINANCE_API_KEY
        api_secret = APIConfig.BINANCE_API_SECRET

        if not api_key or not api_secret:
            raise ValueError("API Keys da Binance não configuradas no .env")

        client = Client(api_key, api_secret)

        # Testar conexão
        status = client.get_system_status()
        print(f"     Status Binance: {status}")

        # Obter info da conta
        account = client.get_account()
        print(f"     Tipo de conta: {account.get('accountType', 'N/A')}")
        print(f"     Pode operar: {account.get('canTrade', False)}")

        # Listar saldos > 0
        balances = [b for b in account.get('balances', [])
                    if float(b['free']) > 0 or float(b['locked']) > 0]
        print(f"     Ativos com saldo:")
        for b in balances:
            print(f"       {b['asset']}: {b['free']} (livre) | {b['locked']} (bloqueado)")

        # Preço atual do BTC
        ticker = client.get_symbol_ticker(symbol='BTCUSDT')
        btc_price = float(ticker['price'])
        print(f"     BTC/USDT: ${btc_price:,.2f}")

        return {
            'client': client,
            'can_trade': account.get('canTrade', False),
            'btc_price': btc_price,
            'balances': balances
        }

    results['binance'] = test_step("Conexão com a Binance", test_binance)

    if not results['binance']:
        print("\n❌ Falha na conexão com a Binance. Abortando testes.")
        sys.exit(1)

    client = results['binance']['client']

    # ============================================================
    # TESTE 2: Dashboard Client
    # ============================================================
    def test_dashboard():
        from modules.dashboard_client import dashboard

        print(f"     Dashboard URL: {dashboard.api_url}")
        print(f"     Dashboard ativo: {dashboard.enabled}")

        # Testar heartbeat
        hb = dashboard.heartbeat("INV001", "testing")
        print(f"     Heartbeat: {hb}")

        # Testar envio de alerta
        alert = dashboard.send_alert(
            "INV001",
            "system_test",
            "Teste de integração executado com sucesso",
            "info"
        )
        print(f"     Alerta: {alert}")

        # Testar Kill Switch
        is_paused = dashboard.check_kill_switch("INV001")
        print(f"     Kill Switch INV001: {'ATIVO (pausado)' if is_paused else 'INATIVO (operando)'}")

        # Testar atualização de capital
        capital = dashboard.update_capital("INV001", 300.00, 0.00)
        print(f"     Capital update: {capital}")

        return {
            'enabled': dashboard.enabled,
            'heartbeat': hb,
            'kill_switch': is_paused
        }

    results['dashboard'] = test_step("Dashboard Client", test_dashboard)

    # ============================================================
    # TESTE 3: Análise Técnica (dados reais da Binance)
    # ============================================================
    def test_technical():
        from modules.technical_analysis import TechnicalAnalyzer

        ta = TechnicalAnalyzer()
        result = ta.analyze(client)

        print(f"     Preço BTC: ${result.get('price', 0):,.2f}")
        print(f"     RSI: {result.get('rsi', 0):.1f}")
        print(f"     EMA Fast: ${result.get('ema_fast', 0):,.2f}")
        print(f"     EMA Slow: ${result.get('ema_slow', 0):,.2f}")
        print(f"     ATR: ${result.get('atr', 0):,.2f}")
        print(f"     Volume Ratio: {result.get('volume_ratio', 0):.2f}x")
        print(f"     Score TA: {result.get('score', 0):+d}")
        print(f"     Sinal: {result.get('signal', 'N/A')}")

        return result

    results['ta'] = test_step("Análise Técnica (Binance Real)", test_technical)

    # ============================================================
    # TESTE 4: Análise de Sentimento
    # ============================================================
    def test_sentiment():
        from modules.sentiment_analysis import SentimentAnalyzer

        sa = SentimentAnalyzer()
        result = sa.analyze()

        print(f"     Fear & Greed: {result.get('fear_greed_value', 'N/A')}")
        print(f"     Fear & Greed Label: {result.get('fear_greed_label', 'N/A')}")
        print(f"     Score Sentimento: {result.get('score', 0):+d}")

        return result

    results['sentiment'] = test_step("Análise de Sentimento", test_sentiment)

    # ============================================================
    # TESTE 5: Risk Manager
    # ============================================================
    def test_risk():
        from core.risk_manager import RiskManager

        rm = RiskManager("INV001", initial_capital=300.0)

        can_trade, reason = rm.can_trade()
        print(f"     Pode operar: {can_trade} ({reason})")

        status = rm.get_status()
        print(f"     Capital: ${status['current_capital']:,.2f}")
        print(f"     DD Diário: {status['daily_drawdown_pct']:.2f}%")
        print(f"     DD Total: {status['total_drawdown_pct']:.2f}%")
        print(f"     Trades hoje: {status['daily_trades']}")

        # Calcular position sizing
        if results.get('ta') and results['ta'].get('price'):
            price = results['ta']['price']
            atr = results['ta'].get('atr', 0)
            sl_pct = rm.calculate_adaptive_stop_loss(atr, price)
            tp_pct = rm.calculate_take_profit(sl_pct)
            qty = rm.calculate_position_size(price, sl_pct)

            print(f"     Stop-Loss: {sl_pct*100:.2f}%")
            print(f"     Take-Profit: {tp_pct*100:.2f}%")
            print(f"     Position Size: {qty:.6f} BTC (${qty * price:.2f})")

        return status

    results['risk'] = test_step("Risk Manager", test_risk)

    # ============================================================
    # TESTE 6: Ciclo Completo do Brain (DRY-RUN)
    # ============================================================
    def test_brain():
        from core.brain import TradingBrain
        from core.risk_manager import RiskManager
        from core.trade_logger import TradeDatabase

        rm = RiskManager("INV001", initial_capital=300.0)
        db = TradeDatabase()
        brain = TradingBrain(client, rm, db)

        print("     Executando ciclo completo (DRY-RUN)...")
        result = brain.run_cycle()

        print(f"\n     📊 RESULTADO DO CICLO:")
        print(f"     Decisão: {result['decision']}")
        print(f"     Score Final: {result['final_score']:+d}")

        if result.get('ta'):
            print(f"     TA Score: {result['ta'].get('score', 0):+d}")
        if result.get('sentiment'):
            print(f"     Sentimento Score: {result['sentiment'].get('score', 0):+d}")
        if result.get('execution'):
            print(f"     Execução: {result['execution'].get('action', 'N/A')}")
            print(f"     Sucesso: {result['execution'].get('success', False)}")

        return result

    results['brain'] = test_step("Ciclo Completo do Brain (DRY-RUN)", test_brain)

    # ============================================================
    # RESUMO FINAL
    # ============================================================
    print("\n" + "=" * 60)
    print("  📋 RESUMO FINAL DO TESTE INTEGRADO")
    print("=" * 60)

    tests = [
        ("Binance", results.get('binance') is not None),
        ("Dashboard", results.get('dashboard') is not None),
        ("Análise Técnica", results.get('ta') is not None and results['ta'].get('signal') != 'ERRO'),
        ("Sentimento", results.get('sentiment') is not None),
        ("Risk Manager", results.get('risk') is not None),
        ("Brain (Ciclo)", results.get('brain') is not None),
    ]

    passed = sum(1 for _, ok in tests if ok)
    total = len(tests)

    for name, ok in tests:
        icon = "✅" if ok else "❌"
        print(f"  {icon} {name}")

    print(f"\n  Resultado: {passed}/{total} testes passaram")

    if results.get('brain'):
        brain_result = results['brain']
        print(f"\n  🤖 DECISÃO DO BOT: {brain_result['decision']}")
        print(f"  📊 Score Final: {brain_result['final_score']:+d}")

        if brain_result.get('ta'):
            print(f"  📈 BTC/USDT: ${brain_result['ta'].get('price', 0):,.2f}")

    print(f"\n  ⏰ Teste concluído: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}")
    print("=" * 60)


if __name__ == "__main__":
    main()
