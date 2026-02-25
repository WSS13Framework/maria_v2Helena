"""
Teste de Estrutura e Importações - Bot Maria Helena v2
Valida que todos os módulos podem ser importados e que as regras estão corretas.
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def test_imports():
    """Testa se todos os módulos podem ser importados."""
    print("=" * 60)
    print("TESTE DE IMPORTAÇÕES")
    print("=" * 60)

    modules = [
        ("config.settings", ["RiskRules", "TradingConfig", "APIConfig", "SystemConfig"]),
        ("core.risk_manager", ["RiskManager"]),
        ("core.trade_logger", ["setup_logging", "TradeDatabase"]),
        ("core.brain", ["TradingBrain"]),
        ("modules.technical_analysis", ["TechnicalAnalyzer"]),
        ("modules.sentiment_analysis", ["SentimentAnalyzer"]),
        ("modules.trade_executor", ["TradeExecutor"]),
    ]

    all_ok = True
    for module_name, classes in modules:
        try:
            mod = __import__(module_name, fromlist=classes)
            for cls in classes:
                assert hasattr(mod, cls), f"{cls} não encontrado em {module_name}"
            print(f"  [OK] {module_name}: {', '.join(classes)}")
        except Exception as e:
            print(f"  [ERRO] {module_name}: {e}")
            all_ok = False

    return all_ok


def test_risk_rules():
    """Testa se as regras de risco estão configuradas corretamente."""
    print("\n" + "=" * 60)
    print("TESTE DE REGRAS DE RISCO IMUTÁVEIS")
    print("=" * 60)

    from config.settings import RiskRules

    rules = {
        "Risco por trade": (RiskRules.MAX_RISK_PER_TRADE_PCT, 0.02, "2%"),
        "Drawdown diário": (RiskRules.MAX_DAILY_DRAWDOWN_PCT, 0.05, "5%"),
        "Drawdown total": (RiskRules.MAX_TOTAL_DRAWDOWN_PCT, 0.15, "15%"),
        "Trades diários": (RiskRules.MAX_DAILY_TRADES, 8, "8"),
        "Capital mínimo": (RiskRules.MIN_CAPITAL_USD, 300.0, "$300"),
        "Capital máximo": (RiskRules.MAX_CAPITAL_USD, 5000.0, "$5,000"),
        "Alavancagem": (RiskRules.LEVERAGE_ALLOWED, False, "Proibida"),
        "Risco/Recompensa": (RiskRules.MIN_RISK_REWARD_RATIO, 2.0, "1:2"),
    }

    all_ok = True
    for name, (actual, expected, label) in rules.items():
        ok = actual == expected
        status = "OK" if ok else "ERRO"
        print(f"  [{status}] {name}: {actual} (esperado: {expected} = {label})")
        if not ok:
            all_ok = False

    return all_ok


def test_risk_manager():
    """Testa o funcionamento do Risk Manager."""
    print("\n" + "=" * 60)
    print("TESTE DO RISK MANAGER")
    print("=" * 60)

    from core.risk_manager import RiskManager

    rm = RiskManager("TEST01", 300.0)
    all_ok = True

    # Teste 1: Pode operar inicialmente
    can, msg = rm.can_trade()
    ok = can is True
    print(f"  [{'OK' if ok else 'ERRO'}] Pode operar inicialmente: {can} ({msg})")
    all_ok = all_ok and ok

    # Teste 2: Position sizing com SL de 2%
    pos = rm.calculate_position_size(0.02)
    expected = 300.0 * 0.02 / 0.02  # = $300
    ok = abs(pos - min(expected, 300 * 0.95)) < 1
    print(f"  [{'OK' if ok else 'ERRO'}] Position size (SL 2%): ${pos:.2f} (esperado: ~${min(expected, 300*0.95):.2f})")
    all_ok = all_ok and ok

    # Teste 3: Position sizing com SL de 3%
    pos = rm.calculate_position_size(0.03)
    expected = 300.0 * 0.02 / 0.03  # = $200
    ok = abs(pos - expected) < 1
    print(f"  [{'OK' if ok else 'ERRO'}] Position size (SL 3%): ${pos:.2f} (esperado: ~${expected:.2f})")
    all_ok = all_ok and ok

    # Teste 4: Registrar perda e verificar drawdown
    rm.register_trade_result(-10.0)  # Perda de $10
    status = rm.get_status()
    ok = status['current_capital'] == 290.0
    print(f"  [{'OK' if ok else 'ERRO'}] Capital após perda $10: ${status['current_capital']:.2f}")
    all_ok = all_ok and ok

    # Teste 5: Circuit breaker diário (perda de 5% = $15 de $300)
    rm2 = RiskManager("TEST02", 300.0)
    rm2.register_trade_result(-16.0)  # Perda > 5%
    can, msg = rm2.can_trade()
    ok = can is False
    print(f"  [{'OK' if ok else 'ERRO'}] Circuit breaker diário ativado: {not can} ({msg[:50]}...)")
    all_ok = all_ok and ok

    # Teste 6: Circuit breaker total (perda de 15% = $45 de $300)
    rm3 = RiskManager("TEST03", 300.0)
    rm3.register_trade_result(-46.0)  # Perda > 15%
    can, msg = rm3.can_trade()
    ok = can is False
    print(f"  [{'OK' if ok else 'ERRO'}] Circuit breaker total ativado: {not can} ({msg[:50]}...)")
    all_ok = all_ok and ok

    # Teste 7: Limite de trades diários
    rm4 = RiskManager("TEST04", 300.0)
    for i in range(8):
        rm4.register_trade_result(1.0)  # 8 trades lucrativos
    can, msg = rm4.can_trade()
    ok = can is False
    print(f"  [{'OK' if ok else 'ERRO'}] Limite diário de trades: {not can} ({msg[:50]}...)")
    all_ok = all_ok and ok

    # Teste 8: SL adaptativo via ATR
    sl = rm.calculate_adaptive_stop_loss(500.0, 50000.0)
    ok = 0.015 <= sl <= 0.03
    print(f"  [{'OK' if ok else 'ERRO'}] SL adaptativo (ATR=$500, Price=$50k): {sl*100:.2f}% (limites: 1.5%-3%)")
    all_ok = all_ok and ok

    return all_ok


def test_database():
    """Testa o banco de dados de trades."""
    print("\n" + "=" * 60)
    print("TESTE DO BANCO DE DADOS")
    print("=" * 60)

    from core.trade_logger import TradeDatabase

    db = TradeDatabase()
    all_ok = True

    # Teste 1: Registrar investidor
    try:
        db.register_investor("TEST_DB", "Investidor Teste", 300.0)
        print("  [OK] Investidor registrado")
    except Exception as e:
        print(f"  [ERRO] Registrar investidor: {e}")
        all_ok = False

    # Teste 2: Registrar trade
    try:
        db.log_trade(
            investor_id="TEST_DB",
            action="BUY",
            symbol="BTCUSDT",
            quantity=0.001,
            price=50000.0,
            total_usd=50.0,
            ta_score=45,
            sentiment_score=30,
            details="Teste de compra"
        )
        print("  [OK] Trade registrado")
    except Exception as e:
        print(f"  [ERRO] Registrar trade: {e}")
        all_ok = False

    # Teste 3: Consultar performance
    try:
        perf = db.get_investor_performance("TEST_DB")
        ok = perf['total_trades'] >= 1
        print(f"  [{'OK' if ok else 'ERRO'}] Performance consultada: {perf}")
        all_ok = all_ok and ok
    except Exception as e:
        print(f"  [ERRO] Consultar performance: {e}")
        all_ok = False

    return all_ok


def test_file_structure():
    """Verifica se todos os arquivos existem."""
    print("\n" + "=" * 60)
    print("TESTE DE ESTRUTURA DE ARQUIVOS")
    print("=" * 60)

    base = os.path.dirname(os.path.abspath(__file__))
    expected_files = [
        "main.py",
        "requirements.txt",
        ".env.example",
        "config/__init__.py",
        "config/settings.py",
        "core/__init__.py",
        "core/risk_manager.py",
        "core/brain.py",
        "core/trade_logger.py",
        "modules/__init__.py",
        "modules/technical_analysis.py",
        "modules/sentiment_analysis.py",
        "modules/trade_executor.py",
    ]

    all_ok = True
    for f in expected_files:
        path = os.path.join(base, f)
        exists = os.path.exists(path)
        print(f"  [{'OK' if exists else 'FALTA'}] {f}")
        all_ok = all_ok and exists

    return all_ok


if __name__ == "__main__":
    results = []
    results.append(("Estrutura de Arquivos", test_file_structure()))
    results.append(("Importações", test_imports()))
    results.append(("Regras de Risco", test_risk_rules()))
    results.append(("Risk Manager", test_risk_manager()))
    results.append(("Banco de Dados", test_database()))

    print("\n" + "=" * 60)
    print("RESUMO DOS TESTES")
    print("=" * 60)
    all_passed = True
    for name, passed in results:
        status = "PASSOU" if passed else "FALHOU"
        print(f"  [{status}] {name}")
        all_passed = all_passed and passed

    print(f"\nResultado: {'TODOS OS TESTES PASSARAM' if all_passed else 'ALGUNS TESTES FALHARAM'}")
