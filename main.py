
# --- DEBUG: VERIFICANDO VARIÁVEIS DE AMBIENTE ---
import os
from dotenv import load_dotenv
load_dotenv(override=True)
api_key = os.getenv('BINANCE_API_KEY')
api_secret = os.getenv('BINANCE_API_SECRET')
print('--- DEBUG INFO ---')
print(f"API Key Carregada: {api_key[:5]}...{api_key[-4:] if api_key else 'VAZIA'}")
print(f"API Secret Carregada: {'SIM' if api_secret else 'NÃO'}")
print('------------------\n')
# --- FIM DO DEBUG ---
"""
Bot Maria Helena v2 - Ponto de Entrada Principal
Autor: Marcos - Engenheiro de Software & AI

Este é o ponto de entrada do bot que:
1. Carrega a configuração de todos os investidores VIP
2. Inicializa o Risk Manager para cada investidor
3. Executa ciclos de análise e trading para cada um
4. Gera relatórios de performance

Uso:
    python main.py                  # Modo normal (todos os investidores)
    python main.py --investor INV01 # Modo individual
    python main.py --dry-run        # Modo simulação (sem executar trades)
"""
import sys
import os
import time
import json
import argparse
import logging

# Adicionar diretório raiz ao path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from binance.client import Client
from config.settings import APIConfig, TradingConfig, SystemConfig, RiskRules
from core.risk_manager import RiskManager
from core.brain import TradingBrain
from core.trade_logger import setup_logging, TradeDatabase


def load_investors() -> list[dict]:
    """
    Carrega a lista de investidores VIP do arquivo JSON.
    Cada investidor tem: id, name, api_key, api_secret, initial_capital.
    """
    investors_file = SystemConfig.INVESTORS_FILE
    if not os.path.exists(investors_file):
        # Criar arquivo de exemplo
        os.makedirs(os.path.dirname(investors_file), exist_ok=True)
        example = [
            {
                "id": "INV01",
                "name": "Investidor Demo",
                "api_key": "SUA_API_KEY_AQUI",
                "api_secret": "SUA_API_SECRET_AQUI",
                "initial_capital": 300.00,
                "status": "ACTIVE"
            }
        ]
        with open(investors_file, 'w') as f:
            json.dump(example, f, indent=2, ensure_ascii=False)
        print(f"\nArquivo de investidores criado: {investors_file}")
        print("Configure as credenciais de cada investidor antes de iniciar.\n")
        return []

    with open(investors_file, 'r') as f:
        investors = json.load(f)

    # Filtrar apenas investidores ativos
    active = [inv for inv in investors if inv.get('status', 'ACTIVE') == 'ACTIVE']

    if len(active) > SystemConfig.MAX_VIP_INVESTORS:
        print(f"\nAVISO: Máximo de {SystemConfig.MAX_VIP_INVESTORS} investidores VIP.")
        print(f"Apenas os primeiros {SystemConfig.MAX_VIP_INVESTORS} serão processados.\n")
        active = active[:SystemConfig.MAX_VIP_INVESTORS]

    return active


def validate_investor_capital(investor: dict) -> bool:
    """Valida se o capital do investidor está dentro dos limites VIP."""
    capital = investor.get('initial_capital', 0)
    if capital < RiskRules.MIN_CAPITAL_USD:
        print(
            f"  [REJEITADO] {investor['id']}: Capital ${capital:.2f} "
            f"abaixo do mínimo ${RiskRules.MIN_CAPITAL_USD:.2f}"
        )
        return False
    if capital > RiskRules.MAX_CAPITAL_USD:
        print(
            f"  [REJEITADO] {investor['id']}: Capital ${capital:.2f} "
            f"acima do máximo ${RiskRules.MAX_CAPITAL_USD:.2f}"
        )
        return False
    return True


def print_banner():
    """Exibe o banner do bot."""
    banner = """
╔══════════════════════════════════════════════════════════════╗
║                                                              ║
║           🤖 BOT MARIA HELENA v2.0 - MVP VIP                ║
║           Engenheiro: Marcos (Software & AI)                 ║
║                                                              ║
║  Regras Imutáveis:                                           ║
║  • Risco por trade: máx 2%    • Drawdown diário: máx 5%     ║
║  • Drawdown total: máx 15%    • Trades/dia: máx 8            ║
║  • Capital: $300-$5,000       • Alavancagem: PROIBIDA        ║
║                                                              ║
╚══════════════════════════════════════════════════════════════╝
    """
    print(banner)


def run(args):
    """Função principal de execução do bot."""
    print_banner()

    # Setup logging
    main_logger = setup_logging("main")
    main_logger.info("Bot Maria Helena v2 iniciando...")

    # Carregar investidores
    investors = load_investors()
    if not investors:
        main_logger.error("Nenhum investidor configurado. Encerrando.")
        return

    # Filtrar por investidor específico (se solicitado)
    if args.investor:
        investors = [inv for inv in investors if inv['id'] == args.investor]
        if not investors:
            main_logger.error(f"Investidor '{args.investor}' não encontrado.")
            return

    # Validar capital de cada investidor
    valid_investors = [inv for inv in investors if validate_investor_capital(inv)]
    if not valid_investors:
        main_logger.error("Nenhum investidor com capital válido. Encerrando.")
        return

    main_logger.info(f"Investidores válidos: {len(valid_investors)}")

    # Inicializar banco de dados
    trade_db = TradeDatabase()

    # Inicializar instâncias para cada investidor
    bots = []
    for inv in valid_investors:
        try:
            # Criar cliente Binance para este investidor
            client = Client(inv['api_key'], inv['api_secret'])

            # Sincronizar capital real da exchange
            usdt_balance = float(client.get_asset_balance(asset='USDT')['free'])
            capital = min(usdt_balance, inv['initial_capital'])

            # Criar Risk Manager
            risk_mgr = RiskManager(inv['id'], capital)

            # Criar Brain
            brain = TradingBrain(client, risk_mgr, trade_db)

            # Registrar investidor no banco
            trade_db.register_investor(inv['id'], inv['name'], capital)

            bots.append({
                'investor': inv,
                'brain': brain,
                'risk_manager': risk_mgr,
            })

            main_logger.info(
                f"  [{inv['id']}] {inv['name']} inicializado | "
                f"Capital: ${capital:,.2f}"
            )

        except Exception as e:
            main_logger.error(f"  [{inv['id']}] Erro ao inicializar: {e}")

    if not bots:
        main_logger.error("Nenhum bot inicializado com sucesso. Encerrando.")
        return

    # Loop principal
    main_logger.info(
        f"Iniciando loop principal | "
        f"Intervalo: {TradingConfig.LOOP_INTERVAL_SECONDS}s | "
        f"Modo: {'DRY-RUN' if args.dry_run else 'LIVE'}"
    )

    cycle_count = 0
    while True:
        try:
            cycle_count += 1
            main_logger.info(f"\n{'='*60}")
            main_logger.info(f"CICLO #{cycle_count} | {time.ctime()}")
            main_logger.info(f"{'='*60}")

            for bot in bots:
                inv_id = bot['investor']['id']
                try:
                    main_logger.info(f"\n--- Processando [{inv_id}] ---")

                    if args.dry_run:
                        # Modo simulação: apenas análise, sem execução
                        ta_result = bot['brain'].ta.analyze(bot['brain'].client)
                        sent_result = bot['brain'].sentiment.analyze()
                        final_score = (
                            ta_result['score'] * 0.60 +
                            sent_result['score'] * 0.40
                        )
                        main_logger.info(
                            f"  [DRY-RUN] [{inv_id}] "
                            f"TA={ta_result['score']:+d} | "
                            f"Sent={sent_result['score']:+d} | "
                            f"Final={final_score:+.0f} | "
                            f"Sinal={'COMPRA' if final_score >= 30 else 'VENDA' if final_score <= -30 else 'NEUTRO'}"
                        )
                    else:
                        # Modo live: ciclo completo
                        result = bot['brain'].run_cycle()

                except Exception as e:
                    main_logger.error(f"  [{inv_id}] Erro no ciclo: {e}")

            # Aguardar próximo ciclo
            main_logger.info(
                f"\nAguardando {TradingConfig.LOOP_INTERVAL_SECONDS}s "
                f"para o próximo ciclo... (Ctrl+C para parar)"
            )
            time.sleep(TradingConfig.LOOP_INTERVAL_SECONDS)

        except KeyboardInterrupt:
            main_logger.info("\nBot encerrado pelo usuário.")
            # Salvar resumo final
            for bot in bots:
                status = bot['risk_manager'].get_status()
                main_logger.info(
                    f"  [{status['investor_id']}] Capital final: "
                    f"${status['current_capital']:,.2f} | "
                    f"Retorno: {status['total_return_pct']:+.2f}%"
                )
            break

        except Exception as e:
            main_logger.critical(f"Erro crítico no loop principal: {e}")
            time.sleep(30)  # Esperar antes de tentar novamente


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description='Bot Maria Helena v2 - MVP VIP')
    parser.add_argument(
        '--investor', type=str, default=None,
        help='ID do investidor específico para processar'
    )
    parser.add_argument(
        '--dry-run', action='store_true',
        help='Modo simulação (apenas análise, sem executar trades)'
    )
    args = parser.parse_args()
    run(args)
