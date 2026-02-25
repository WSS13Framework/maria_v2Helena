"""
Módulo de Análise Técnica Avançada - Bot Maria Helena v2
Autor: Marcos - Engenheiro de Software & AI

Indicadores implementados:
- EMA 12/26 (cruzamento)
- RSI 14 (sobrecompra/sobrevenda)
- ATR 14 (volatilidade para stop-loss adaptativo)
- Bollinger Bands (suporte/resistência dinâmicos)
- Volume (confirmação de tendência)
- MACD (momentum)
"""
import logging
import pandas as pd
import numpy as np
from config.settings import TradingConfig

logger = logging.getLogger('MariaHelena.TechnicalAnalysis')


class TechnicalAnalyzer:
    """Analisador técnico com múltiplos indicadores e sistema de pontuação."""

    def __init__(self):
        self.config = TradingConfig()

    def analyze(self, client) -> dict:
        """
        Executa análise técnica completa e retorna um dicionário
        com todos os indicadores e o sinal final ponderado.
        """
        try:
            # Obter dados de candles
            klines = client.get_klines(
                symbol=self.config.SYMBOL,
                interval=self.config.INTERVAL,
                limit=100
            )

            df = self._build_dataframe(klines)
            df = self._calculate_indicators(df)

            last = df.iloc[-1]
            prev = df.iloc[-2]

            # Sistema de pontuação (-100 a +100)
            score, details = self._calculate_score(df, last, prev)

            # Determinar sinal
            if score >= 40:
                signal = "COMPRA"
            elif score <= -40:
                signal = "VENDA"
            else:
                signal = "NEUTRO"

            result = {
                'signal': signal,
                'score': score,
                'price': last['close'],
                'rsi': last['RSI'],
                'atr': last['ATR'],
                'ema_fast': last['EMA_fast'],
                'ema_slow': last['EMA_slow'],
                'macd': last['MACD'],
                'macd_signal': last['MACD_signal'],
                'bb_upper': last['BB_upper'],
                'bb_lower': last['BB_lower'],
                'volume_ratio': last['volume'] / last['Volume_MA'] if last['Volume_MA'] > 0 else 1.0,
                'details': details,
            }

            logger.info(
                f"Análise Técnica: {signal} (score={score}) | "
                f"Preço=${last['close']:,.2f} | RSI={last['RSI']:.1f} | "
                f"ATR=${last['ATR']:,.2f}"
            )
            return result

        except Exception as e:
            logger.error(f"Erro na análise técnica: {e}")
            return {
                'signal': 'ERRO',
                'score': 0,
                'price': 0,
                'rsi': 0,
                'atr': 0,
                'details': f"Erro: {e}",
            }

    def _build_dataframe(self, klines: list) -> pd.DataFrame:
        """Constrói DataFrame a partir dos dados de candles da Binance."""
        columns = [
            'timestamp', 'open', 'high', 'low', 'close', 'volume',
            'close_time', 'quote_asset_volume', 'number_of_trades',
            'taker_buy_base_asset_volume', 'taker_buy_quote_asset_volume', 'ignore'
        ]
        df = pd.DataFrame(klines, columns=columns)
        for col in ['open', 'high', 'low', 'close', 'volume']:
            df[col] = df[col].astype(float)
        return df

    def _calculate_indicators(self, df: pd.DataFrame) -> pd.DataFrame:
        """Calcula todos os indicadores técnicos."""

        # EMA (Exponential Moving Average)
        df['EMA_fast'] = df['close'].ewm(span=self.config.EMA_FAST, adjust=False).mean()
        df['EMA_slow'] = df['close'].ewm(span=self.config.EMA_SLOW, adjust=False).mean()

        # RSI (Relative Strength Index)
        delta = df['close'].diff()
        gain = delta.where(delta > 0, 0).rolling(window=self.config.RSI_PERIOD).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=self.config.RSI_PERIOD).mean()
        rs = gain / loss
        df['RSI'] = 100 - (100 / (1 + rs))

        # ATR (Average True Range) - para stop-loss adaptativo
        high_low = df['high'] - df['low']
        high_close = (df['high'] - df['close'].shift()).abs()
        low_close = (df['low'] - df['close'].shift()).abs()
        true_range = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)
        df['ATR'] = true_range.rolling(window=self.config.ATR_PERIOD).mean()

        # Bollinger Bands
        df['BB_middle'] = df['close'].rolling(window=self.config.BOLLINGER_PERIOD).mean()
        bb_std = df['close'].rolling(window=self.config.BOLLINGER_PERIOD).std()
        df['BB_upper'] = df['BB_middle'] + (self.config.BOLLINGER_STD * bb_std)
        df['BB_lower'] = df['BB_middle'] - (self.config.BOLLINGER_STD * bb_std)

        # MACD
        ema_12 = df['close'].ewm(span=12, adjust=False).mean()
        ema_26 = df['close'].ewm(span=26, adjust=False).mean()
        df['MACD'] = ema_12 - ema_26
        df['MACD_signal'] = df['MACD'].ewm(span=9, adjust=False).mean()
        df['MACD_histogram'] = df['MACD'] - df['MACD_signal']

        # Volume MA
        df['Volume_MA'] = df['volume'].rolling(window=self.config.VOLUME_MA_PERIOD).mean()

        df.dropna(inplace=True)
        df.reset_index(drop=True, inplace=True)
        return df

    def _calculate_score(self, df: pd.DataFrame, last: pd.Series, prev: pd.Series) -> tuple:
        """
        Sistema de pontuação ponderada (-100 a +100).
        Cada indicador contribui com uma pontuação parcial.
        """
        score = 0
        details = []

        # 1. Cruzamento EMA (peso: 25 pontos)
        if prev['EMA_fast'] <= prev['EMA_slow'] and last['EMA_fast'] > last['EMA_slow']:
            score += 25
            details.append("EMA: Cruzamento BULLISH (+25)")
        elif prev['EMA_fast'] >= prev['EMA_slow'] and last['EMA_fast'] < last['EMA_slow']:
            score -= 25
            details.append("EMA: Cruzamento BEARISH (-25)")
        elif last['EMA_fast'] > last['EMA_slow']:
            score += 10
            details.append("EMA: Tendência de alta (+10)")
        else:
            score -= 10
            details.append("EMA: Tendência de baixa (-10)")

        # 2. RSI (peso: 20 pontos)
        rsi = last['RSI']
        if rsi < self.config.RSI_OVERSOLD:
            score += 20
            details.append(f"RSI: Sobrevendido {rsi:.1f} (+20)")
        elif rsi > self.config.RSI_OVERBOUGHT:
            score -= 20
            details.append(f"RSI: Sobrecomprado {rsi:.1f} (-20)")
        elif rsi < 45:
            score += 10
            details.append(f"RSI: Zona baixa {rsi:.1f} (+10)")
        elif rsi > 55:
            score -= 10
            details.append(f"RSI: Zona alta {rsi:.1f} (-10)")
        else:
            details.append(f"RSI: Neutro {rsi:.1f} (0)")

        # 3. MACD (peso: 20 pontos)
        if prev['MACD'] <= prev['MACD_signal'] and last['MACD'] > last['MACD_signal']:
            score += 20
            details.append("MACD: Cruzamento BULLISH (+20)")
        elif prev['MACD'] >= prev['MACD_signal'] and last['MACD'] < last['MACD_signal']:
            score -= 20
            details.append("MACD: Cruzamento BEARISH (-20)")
        elif last['MACD_histogram'] > 0:
            score += 5
            details.append("MACD: Histograma positivo (+5)")
        else:
            score -= 5
            details.append("MACD: Histograma negativo (-5)")

        # 4. Bollinger Bands (peso: 15 pontos)
        price = last['close']
        if price <= last['BB_lower']:
            score += 15
            details.append("BB: Preço na banda inferior (+15)")
        elif price >= last['BB_upper']:
            score -= 15
            details.append("BB: Preço na banda superior (-15)")
        else:
            details.append("BB: Preço dentro das bandas (0)")

        # 5. Volume (peso: 20 pontos)
        vol_ratio = last['volume'] / last['Volume_MA'] if last['Volume_MA'] > 0 else 1.0
        if vol_ratio > 1.5:
            # Volume alto confirma a tendência
            if score > 0:
                score += 20
                details.append(f"Volume: Alto ({vol_ratio:.1f}x) confirma ALTA (+20)")
            elif score < 0:
                score -= 20
                details.append(f"Volume: Alto ({vol_ratio:.1f}x) confirma BAIXA (-20)")
        elif vol_ratio < 0.5:
            # Volume baixo enfraquece o sinal
            score = int(score * 0.7)
            details.append(f"Volume: Baixo ({vol_ratio:.1f}x) - sinal enfraquecido")
        else:
            details.append(f"Volume: Normal ({vol_ratio:.1f}x)")

        # Limitar score entre -100 e +100
        score = max(-100, min(100, score))

        return score, details
