import os
import time
import pandas as pd
from binance.client import Client
from dotenv import load_dotenv

load_dotenv(override=True)
API_KEY = os.getenv('BINANCE_API_KEY')
API_SECRET = os.getenv('BINANCE_API_SECRET')

SYMBOL = 'BTCUSDT'
TIMEFRAME = Client.KLINE_INTERVAL_15MINUTE
RSI_PERIOD = 14
BB_PERIOD = 20
RSI_OVERSOLD = 30
RSI_OVERBOUGHT = 70

def calculate_indicators(candles: list) -> dict:
    df = pd.DataFrame(candles, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume', 'close_time', 'quote_asset_volume', 'number_of_trades', 'taker_buy_base_asset_volume', 'taker_buy_quote_asset_volume', 'ignore'])
    df['close'] = pd.to_numeric(df['close'])

    delta = df['close'].diff()
    gain = (delta.where(delta > 0, 0)).rolling(window=RSI_PERIOD).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=RSI_PERIOD).mean()
    if loss.iloc[-1] == 0:
        current_rsi = 100.0
    else:
        rs = gain / loss
        rsi = 100 - (100 / (1 + rs))
        current_rsi = rsi.iloc[-1]

    middle_band = df['close'].rolling(window=BB_PERIOD).mean()
    std = df['close'].rolling(window=BB_PERIOD).std()
    upper_band = middle_band + (std * 2)
    lower_band = middle_band - (std * 2)
    
    return {
        "rsi": current_rsi,
        "upper_band": upper_band.iloc[-1],
        "lower_band": lower_band.iloc[-1]
    }

def run_prototype_cycle(client: Client):
    try:
        candles = client.get_klines(symbol=SYMBOL, interval=TIMEFRAME, limit=500)
        current_price = float(candles[-1][4])
        indicators = calculate_indicators(candles)
        
        # LINHA CORRIGIDA:
        print(f"Preço: ${current_price:,.2f} | RSI: {indicators['rsi']:.2f} | Bandas: (${indicators['lower_band']:,.2f} - ${indicators['upper_band']:,.2f})")

        decision = "MANTER"
        if current_price <= indicators['lower_band'] and indicators['rsi'] <= RSI_OVERSOLD:
            decision = "COMPRAR"
        elif current_price >= indicators['upper_band'] and indicators['rsi'] >= RSI_OVERBOUGHT:
            decision = "VENDER"
        
        print(f"DECISÃO: {decision}")

    except Exception as e:
        print(f"ERRO: {e}")

if __name__ == "__main__":
    if not API_KEY or not API_SECRET:
        print("ERRO: Credenciais não encontradas no .env.")
    else:
        client = Client(API_KEY, API_SECRET)
        while True:
            run_prototype_cycle(client)
            time.sleep(60)
