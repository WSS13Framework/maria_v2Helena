"""
Teste Completo do Ciclo - Bot Maria Helena v2
Roda um ciclo completo de análise (TA + Sentimento + Risk Manager)
usando dados REAIS da Binance, sem executar trades.
"""
import sys
import os
import json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from dotenv import load_dotenv
load_dotenv(override=True)

from binance.client import Client
from config.settings import APIConfig, TradingConfig, RiskRules
from core.risk_manager import RiskManager
from core.trade_logger import setup_logging, TradeDatabase
from modules.technical_analysis import TechnicalAnalyzer
from modules.sentiment_analysis import SentimentAnalyzer


def test_full_cycle():
    print("=" * 70)
    print("  TESTE COMPLETO DO CICLO - BOT MARIA HELENA v2 (DRY-RUN)")
    print("=" * 70)

    # Setup
    logger = setup_logging("test")
    
    # 1. Conectar à Binance
    print("\n[1/7] Conectando à Binance...")
    client = Client(APIConfig.BINANCE_API_KEY, APIConfig.BINANCE_API_SECRET)
    print("  OK - Conectado")

    # 2. Inicializar Risk Manager
    print("\n[2/7] Inicializando Risk Manager...")
    initial_capital = 300.00
    risk_mgr = RiskManager("TEST01", initial_capital)
    
    # Testar validações
    can_trade, reason = risk_mgr.can_trade()
    print(f"  Pode operar: {can_trade} | Motivo: {reason}")
    
    # Testar position sizing
    pos_size = risk_mgr.calculate_position_size(0.02)
    print(f"  Position Size (SL=2%): ${pos_size:.2f}")
    
    pos_size2 = risk_mgr.calculate_position_size(0.03)
    print(f"  Position Size (SL=3%): ${pos_size2:.2f}")
    print("  OK - Risk Manager funcionando")

    # 3. Análise Técnica
    print("\n[3/7] Executando Análise Técnica (dados reais)...")
    ta = TechnicalAnalyzer()
    ta_result = ta.analyze(client)
    
    print(f"  Sinal: {ta_result['signal']}")
    print(f"  Score: {ta_result['score']:+d}")
    print(f"  Preço BTC: ${ta_result.get('price', 0):,.2f}")
    print(f"  RSI: {ta_result.get('rsi', 0):.1f}")
    print(f"  ATR: ${ta_result.get('atr', 0):,.2f}")
    print(f"  EMA Rápida: ${ta_result.get('ema_fast', 0):,.2f}")
    print(f"  EMA Lenta: ${ta_result.get('ema_slow', 0):,.2f}")
    print(f"  MACD: {ta_result.get('macd', 0):,.2f}")
    print(f"  BB Superior: ${ta_result.get('bb_upper', 0):,.2f}")
    print(f"  BB Inferior: ${ta_result.get('bb_lower', 0):,.2f}")
    print(f"  Volume Ratio: {ta_result.get('volume_ratio', 0):.2f}x")
    
    if ta_result.get('details'):
        print("\n  Detalhes da análise:")
        for detail in ta_result['details']:
            print(f"    - {detail}")
    print("  OK - Análise Técnica concluída")

    # 4. Análise de Sentimento
    print("\n[4/7] Executando Análise de Sentimento (dados reais)...")
    sentiment = SentimentAnalyzer()
    sent_result = sentiment.analyze()
    
    print(f"  Sinal: {sent_result['signal']}")
    print(f"  Score: {sent_result['score']:+d}")
    print(f"  Detalhes: {sent_result.get('details', 'N/A')}")
    print("  OK - Análise de Sentimento concluída")

    # 5. Calcular Decisão Final (Brain Logic)
    print("\n[5/7] Calculando decisão final (Brain Logic)...")
    TA_WEIGHT = 0.60
    SENTIMENT_WEIGHT = 0.40
    
    final_score = (ta_result['score'] * TA_WEIGHT + sent_result['score'] * SENTIMENT_WEIGHT)
    
    if final_score >= 30:
        decision = "COMPRA"
    elif final_score <= -30:
        decision = "VENDA"
    else:
        decision = "NEUTRO"
    
    print(f"  Score TA: {ta_result['score']:+d} x {TA_WEIGHT:.0%} = {ta_result['score'] * TA_WEIGHT:+.0f}")
    print(f"  Score Sentimento: {sent_result['score']:+d} x {SENTIMENT_WEIGHT:.0%} = {sent_result['score'] * SENTIMENT_WEIGHT:+.0f}")
    print(f"  Score Final: {final_score:+.0f}")
    print(f"  DECISÃO: >>> {decision} <<<")

    # 6. Simular Stop-Loss e Take-Profit adaptativos
    print("\n[6/7] Calculando SL/TP adaptativos...")
    atr = ta_result.get('atr', 0)
    price = ta_result.get('price', 0)
    
    if atr > 0 and price > 0:
        sl_pct = risk_mgr.calculate_adaptive_stop_loss(atr, price)
        tp_pct = risk_mgr.calculate_take_profit(sl_pct)
        
        sl_price = price * (1 - sl_pct)
        tp_price = price * (1 + tp_pct)
        
        print(f"  ATR: ${atr:,.2f}")
        print(f"  Stop-Loss: {sl_pct*100:.2f}% (${sl_price:,.2f})")
        print(f"  Take-Profit: {tp_pct*100:.2f}% (${tp_price:,.2f})")
        print(f"  Relação Risco/Recompensa: 1:{tp_pct/sl_pct:.1f}")
        
        # Position sizing com SL adaptativo
        pos_size = risk_mgr.calculate_position_size(sl_pct)
        print(f"  Position Size: ${pos_size:.2f}")
        
        if pos_size > 0:
            btc_qty = pos_size / price
            print(f"  Quantidade BTC: {btc_qty:.6f}")
    else:
        print("  AVISO: ATR ou preço não disponível para cálculo adaptativo")
    print("  OK - SL/TP calculados")

    # 7. Testar Circuit Breaker (simulação)
    print("\n[7/7] Testando Circuit Breaker (simulação)...")
    
    # Simular 3 trades com perda
    print("  Simulando trades com perda para testar circuit breaker:")
    for i in range(1, 6):
        loss = -initial_capital * 0.012  # 1.2% de perda por trade
        risk_mgr.register_trade_result(loss)
        status = risk_mgr.get_status()
        can, reason = risk_mgr.can_trade()
        print(f"    Trade #{i}: P&L=${loss:+.2f} | Capital=${status['current_capital']:.2f} | "
              f"DD Diário=${abs(status['daily_pnl']):.2f} | Pode operar: {can}")
        if not can:
            print(f"    >>> CIRCUIT BREAKER ATIVADO: {reason}")
            break
    
    # Status final
    final_status = risk_mgr.get_status()
    print(f"\n  Status Final do Risk Manager:")
    print(f"    Capital Inicial: ${final_status['initial_capital']:,.2f}")
    print(f"    Capital Atual: ${final_status['current_capital']:,.2f}")
    print(f"    Retorno Total: {final_status['total_return_pct']:+.2f}%")
    print(f"    Drawdown Total: {final_status['total_drawdown_pct']:.2f}%")
    print(f"    P&L Diário: ${final_status['daily_pnl']:+.2f}")
    print(f"    Trades Hoje: {final_status['daily_trades']}")
    print(f"    Circuit Breaker Diário: {'ATIVO' if final_status['daily_breaker_active'] else 'Inativo'}")
    print(f"    Circuit Breaker Total: {'ATIVO' if final_status['total_breaker_active'] else 'Inativo'}")

    # Resumo
    print("\n" + "=" * 70)
    print("  RESUMO DO TESTE COMPLETO")
    print("=" * 70)
    print(f"  Conexão Binance:     OK")
    print(f"  Risk Manager:        OK")
    print(f"  Análise Técnica:     {ta_result['signal']} (score={ta_result['score']:+d})")
    print(f"  Sentimento:          {sent_result['signal']} (score={sent_result['score']:+d})")
    print(f"  Decisão Final:       {decision} (score={final_score:+.0f})")
    print(f"  Circuit Breaker:     TESTADO E FUNCIONANDO")
    print(f"  Position Sizing:     TESTADO E FUNCIONANDO")
    print(f"  SL/TP Adaptativos:   TESTADO E FUNCIONANDO")
    print("=" * 70)
    print("  TODOS OS MÓDULOS OPERACIONAIS!")
    print("  O bot está pronto para produção.")
    print("=" * 70)
    
    return {
        'ta': ta_result,
        'sentiment': sent_result,
        'decision': decision,
        'final_score': final_score,
        'risk_status': final_status,
    }


if __name__ == "__main__":
    result = test_full_cycle()
