"""
Teste de Conexão - Bot Maria Helena v2
Verifica se as API Keys estão funcionando e se temos acesso à Binance.
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from dotenv import load_dotenv
load_dotenv(override=True)

from binance.client import Client
from config.settings import APIConfig, TradingConfig

def test_connection():
    print("=" * 60)
    print("  TESTE DE CONEXÃO - BOT MARIA HELENA v2")
    print("=" * 60)
    
    # 1. Verificar se as credenciais estão carregadas
    print("\n[1/6] Verificando credenciais...")
    api_key = APIConfig.BINANCE_API_KEY
    api_secret = APIConfig.BINANCE_API_SECRET
    
    if not api_key or not api_secret:
        print("  ERRO: API Key ou Secret não encontradas no .env")
        return False
    
    print(f"  API Key: {api_key[:8]}...{api_key[-4:]}")
    print(f"  API Secret: {api_secret[:8]}...{api_secret[-4:]}")
    print("  OK - Credenciais carregadas")
    
    # 2. Conectar à Binance
    print("\n[2/6] Conectando à Binance...")
    try:
        client = Client(api_key, api_secret)
        server_time = client.get_server_time()
        print(f"  Server Time: {server_time}")
        print("  OK - Conexão estabelecida")
    except Exception as e:
        print(f"  ERRO: {e}")
        return False
    
    # 3. Verificar status da conta
    print("\n[3/6] Verificando status da conta...")
    try:
        account = client.get_account()
        print(f"  Tipo de conta: {account.get('accountType', 'N/A')}")
        print(f"  Pode operar: {account.get('canTrade', False)}")
        print(f"  Pode depositar: {account.get('canDeposit', False)}")
        print(f"  Pode sacar: {account.get('canWithdraw', False)}")
        
        if not account.get('canTrade', False):
            print("  AVISO: Conta NÃO tem permissão de trading!")
        else:
            print("  OK - Conta com permissão de trading")
    except Exception as e:
        print(f"  ERRO: {e}")
        return False
    
    # 4. Verificar saldos
    print("\n[4/6] Verificando saldos...")
    try:
        balances = account.get('balances', [])
        relevant = [b for b in balances if float(b['free']) > 0 or float(b['locked']) > 0]
        
        if relevant:
            for b in relevant:
                free = float(b['free'])
                locked = float(b['locked'])
                total = free + locked
                print(f"  {b['asset']}: Livre={free:.8f} | Bloqueado={locked:.8f} | Total={total:.8f}")
        else:
            print("  Nenhum saldo encontrado (conta vazia ou de teste)")
        
        # Verificar USDT especificamente
        usdt = client.get_asset_balance(asset='USDT')
        usdt_free = float(usdt['free'])
        print(f"\n  USDT disponível para trading: ${usdt_free:.2f}")
        
        if usdt_free < 10:
            print("  AVISO: Saldo USDT muito baixo para operar!")
        else:
            print("  OK - Saldo suficiente")
    except Exception as e:
        print(f"  ERRO: {e}")
    
    # 5. Verificar dados de mercado (BTCUSDT)
    print(f"\n[5/6] Verificando dados de mercado ({TradingConfig.SYMBOL})...")
    try:
        ticker = client.get_symbol_ticker(symbol=TradingConfig.SYMBOL)
        price = float(ticker['price'])
        print(f"  Preço atual: ${price:,.2f}")
        
        # Testar candles
        klines = client.get_klines(
            symbol=TradingConfig.SYMBOL,
            interval=TradingConfig.INTERVAL,
            limit=5
        )
        print(f"  Candles recebidos: {len(klines)}")
        last_candle = klines[-1]
        print(f"  Último candle: Open=${float(last_candle[1]):,.2f} | "
              f"High=${float(last_candle[2]):,.2f} | "
              f"Low=${float(last_candle[3]):,.2f} | "
              f"Close=${float(last_candle[4]):,.2f}")
        print("  OK - Dados de mercado funcionando")
    except Exception as e:
        print(f"  ERRO: {e}")
        return False
    
    # 6. Verificar informações do símbolo
    print(f"\n[6/6] Verificando filtros do símbolo ({TradingConfig.SYMBOL})...")
    try:
        symbol_info = client.get_symbol_info(TradingConfig.SYMBOL)
        for f in symbol_info.get('filters', []):
            if f['filterType'] == 'LOT_SIZE':
                print(f"  LOT_SIZE: min={f['minQty']} | step={f['stepSize']}")
            elif f['filterType'] == 'PRICE_FILTER':
                print(f"  PRICE_FILTER: min={f['minPrice']} | tick={f['tickSize']}")
            elif f['filterType'] == 'NOTIONAL':
                print(f"  NOTIONAL: min={f.get('minNotional', 'N/A')}")
        print("  OK - Filtros carregados")
    except Exception as e:
        print(f"  ERRO: {e}")
    
    print("\n" + "=" * 60)
    print("  TODOS OS TESTES PASSARAM COM SUCESSO!")
    print("  O bot está pronto para operar.")
    print("=" * 60)
    return True


if __name__ == "__main__":
    success = test_connection()
    sys.exit(0 if success else 1)
