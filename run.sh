#!/bin/bash
# ============================================================
# Maria Helena v2 — Script de Execução
# Autor: Marcos - Engenheiro de Software & AI
# ============================================================

echo ""
echo "🤖 MARIA HELENA v2 — Iniciando Bot..."
echo ""

# Ativar ambiente virtual
if [ -d "venv" ]; then
    source venv/bin/activate
    echo "✅ Ambiente virtual ativado"
else
    echo "❌ Ambiente virtual não encontrado. Execute ./install.sh primeiro"
    exit 1
fi

# Verificar .env
if [ ! -f .env ]; then
    echo "❌ Arquivo .env não encontrado. Execute ./install.sh primeiro"
    exit 1
fi

# Verificar se já está rodando
if [ -f "bot.pid" ]; then
    OLD_PID=$(cat bot.pid)
    if kill -0 $OLD_PID 2>/dev/null; then
        echo "⚠️  Bot já está rodando (PID: $OLD_PID)"
        echo "   Para parar: ./stop.sh"
        exit 1
    else
        rm -f bot.pid
    fi
fi

# Modo de execução
MODE=${1:-foreground}

if [ "$MODE" == "background" ] || [ "$MODE" == "bg" ]; then
    echo "🚀 Iniciando em modo BACKGROUND..."
    nohup python3 main.py > logs/bot_output.log 2>&1 &
    echo $! > bot.pid
    echo "✅ Bot iniciado em background (PID: $!)"
    echo "   Logs: tail -f logs/bot_output.log"
    echo "   Parar: ./stop.sh"
else
    echo "🚀 Iniciando em modo FOREGROUND (Ctrl+C para parar)..."
    echo ""
    python3 main.py
fi
