# 🤖 Maria Helena v2 — Bot de Trading Automatizado com IA

**Autor:** Marcos - Engenheiro de Software & AI

Bot de trading automatizado para o mercado de criptomoedas, com análise técnica, análise de sentimento e gerenciamento de risco integrado. Projetado para operar de forma autônoma na Binance com proteção de capital e integração com dashboard web em tempo real.

---

## 📋 Requisitos

- **Sistema Operacional:** Linux (Ubuntu 20.04+)
- **Python:** 3.9+
- **Conta Binance** com API Key (permissões: leitura + trading)
- **Conexão com internet** estável

---

## 🚀 Instalação Rápida (1 comando)

```bash
git clone https://github.com/hypeconect-creator/ultimate_bot_mariahelena.git
cd ultimate_bot_mariahelena
chmod +x install.sh run.sh stop.sh
./install.sh
```

---

## ⚙️ Configuração

### 1. Credenciais (`.env`)

```bash
nano .env
```

Preencha com suas credenciais:

```env
BINANCE_API_KEY=sua_api_key_binance
BINANCE_API_SECRET=seu_api_secret_binance
NEWS_API_KEY=sua_chave_newsapi
DASHBOARD_API_URL=https://seu-dashboard.manus.space
DASHBOARD_BOT_API_KEY=mh-vip-bot-2026-x9k4m7p2q8w1
```

### 2. Investidores (`data/investors.json`)

```bash
nano data/investors.json
```

Exemplo:

```json
[
    {
        "id": "INV001",
        "name": "Marcos",
        "api_key": "API_KEY_BINANCE_DO_INVESTIDOR",
        "api_secret": "API_SECRET_BINANCE_DO_INVESTIDOR",
        "initial_capital": 300.0,
        "active": true
    }
]
```

Cada investidor VIP tem sua própria API Key da Binance. O bot opera na conta de cada um separadamente.

---

## 🧪 Testes

### Testar conexão com a Binance:
```bash
source venv/bin/activate
python3 test_connection.py
```

### Teste integrado completo (Bot + Binance + Dashboard):
```bash
python3 test_integrated.py
```

---

## ▶️ Execução

### Modo Foreground (ver logs em tempo real):
```bash
./run.sh
```

### Modo Background (rodar em segundo plano):
```bash
./run.sh bg
```

### Parar o bot:
```bash
./stop.sh
```

### Ver logs em tempo real:
```bash
tail -f logs/bot_output.log
```

---

## 🏗️ Arquitetura

```
ultimate_bot_mariahelena/
├── config/
│   └── settings.py          # Regras de risco imutáveis + configurações
├── core/
│   ├── brain.py              # Cérebro: orquestra todos os módulos
│   ├── risk_manager.py       # Gerenciamento de risco (drawdown, position sizing)
│   └── trade_logger.py       # Persistência de trades (SQLite)
├── modules/
│   ├── technical_analysis.py # Análise técnica (EMA, RSI, ATR, Bollinger)
│   ├── sentiment_analysis.py # Análise de sentimento (Fear & Greed, News)
│   ├── trade_executor.py     # Execução de ordens na Binance
│   └── dashboard_client.py   # Integração com o dashboard web
├── data/
│   ├── investors.json        # Dados dos investidores VIP
│   └── trades.db             # Banco de dados de trades (SQLite)
├── logs/                     # Logs de operação
├── main.py                   # Ponto de entrada principal
├── install.sh                # Instalação automática
├── run.sh                    # Iniciar o bot
├── stop.sh                   # Parar o bot
├── .env                      # Credenciais (NÃO commitar!)
└── requirements.txt          # Dependências Python
```

---

## 🛡️ Regras de Risco Imutáveis

| Regra | Valor |
|-------|-------|
| Risco por trade | Máximo 2% do capital |
| Stop-Loss | 1.5% a 3% (adaptativo via ATR) |
| Take-Profit | Mínimo 1:2 (risco/recompensa) |
| Drawdown diário | Máximo 5% |
| Drawdown total | Máximo 15% |
| Trades por dia | Máximo 8 |
| Capital mínimo | $300 (entrada) / $250 (operação) |
| Alavancagem | PROIBIDA |

---

## 📡 Integração com Dashboard

O bot envia dados em tempo real para o dashboard web:

- **Trades executados** → `/api/bot/trade`
- **Atualização de capital** → `/api/bot/capital`
- **Alertas** → `/api/bot/alert`
- **Heartbeat** → `/api/bot/heartbeat`
- **Kill Switch** → `/api/bot/status/:investorCode`

O dashboard permite que o administrador monitore todos os investidores e pause operações via Kill Switch.

---

## ⚠️ Avisos Importantes

1. **NUNCA compartilhe suas API Keys** em texto aberto
2. **Configure restrição de IP** nas API Keys da Binance
3. **NUNCA ative permissão de saque** nas API Keys
4. **Resultados passados não garantem resultados futuros**
5. **Este bot é uma ferramenta de auxílio**, não uma garantia de lucro

---

## 📄 Licença

Propriedade de Marcos - Engenheiro de Software & AI. Uso restrito ao programa VIP.
