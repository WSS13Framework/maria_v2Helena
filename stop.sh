#!/bin/bash
# ============================================================
# Maria Helena v2 — Parar Bot
# ============================================================

echo "🛑 Parando Maria Helena v2..."

if [ -f "bot.pid" ]; then
    PID=$(cat bot.pid)
    if kill -0 $PID 2>/dev/null; then
        kill $PID
        rm -f bot.pid
        echo "✅ Bot parado (PID: $PID)"
    else
        rm -f bot.pid
        echo "⚠️  Bot não estava rodando"
    fi
else
    echo "⚠️  Arquivo bot.pid não encontrado"
    # Tentar encontrar o processo
    PIDS=$(pgrep -f "python3 main.py" 2>/dev/null)
    if [ ! -z "$PIDS" ]; then
        echo "   Encontrado processo(s): $PIDS"
        kill $PIDS
        echo "✅ Processo(s) encerrado(s)"
    else
        echo "   Nenhum processo do bot encontrado"
    fi
fi
