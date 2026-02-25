#!/bin/bash
# ============================================================
# Maria Helena v2 — Script de Instalação Automática (Linux)
# Autor: Marcos - Engenheiro de Software & AI
# ============================================================

set -e

echo ""
echo "🤖🤖🤖🤖🤖🤖🤖🤖🤖🤖🤖🤖🤖🤖🤖🤖🤖🤖🤖🤖"
echo "  MARIA HELENA v2 — INSTALAÇÃO AUTOMÁTICA"
echo "🤖🤖🤖🤖🤖🤖🤖🤖🤖🤖🤖🤖🤖🤖🤖🤖🤖🤖🤖🤖"
echo ""

# Verificar Python
echo "📋 Verificando Python..."
if command -v python3 &> /dev/null; then
    PYTHON_VERSION=$(python3 --version 2>&1)
    echo "   ✅ $PYTHON_VERSION encontrado"
else
    echo "   ❌ Python3 não encontrado. Instale com: sudo apt install python3 python3-pip"
    exit 1
fi

# Verificar pip
echo "📋 Verificando pip..."
if command -v pip3 &> /dev/null; then
    echo "   ✅ pip3 encontrado"
else
    echo "   ⚠️ pip3 não encontrado. Instalando..."
    sudo apt update && sudo apt install -y python3-pip
fi

# Criar ambiente virtual
echo ""
echo "📦 Criando ambiente virtual..."
python3 -m venv venv
source venv/bin/activate
echo "   ✅ Ambiente virtual criado e ativado"

# Instalar dependências
echo ""
echo "📦 Instalando dependências..."
pip install --upgrade pip
pip install -r requirements.txt
echo "   ✅ Dependências instaladas"

# Criar diretórios necessários
echo ""
echo "📁 Criando diretórios..."
mkdir -p logs data
echo "   ✅ Diretórios criados"

# Verificar .env
echo ""
if [ ! -f .env ]; then
    echo "⚠️  Arquivo .env não encontrado!"
    echo "   Criando a partir do .env.example..."
    cp .env.example .env
    echo ""
    echo "   🔑 AÇÃO NECESSÁRIA:"
    echo "   Edite o arquivo .env com suas credenciais:"
    echo "   $ nano .env"
    echo ""
    echo "   Preencha:"
    echo "   - BINANCE_API_KEY=sua_chave_aqui"
    echo "   - BINANCE_API_SECRET=seu_secret_aqui"
    echo "   - NEWS_API_KEY=sua_chave_newsapi"
    echo "   - DASHBOARD_API_URL=url_do_dashboard"
    echo "   - DASHBOARD_BOT_API_KEY=chave_do_bot"
else
    echo "   ✅ Arquivo .env encontrado"
fi

# Verificar investors.json
echo ""
if [ ! -f data/investors.json ]; then
    echo "📋 Criando investors.json de exemplo..."
    cat > data/investors.json << 'INVESTORS'
[
    {
        "id": "INV001",
        "name": "Investidor Teste",
        "api_key": "SUA_API_KEY_BINANCE",
        "api_secret": "SEU_API_SECRET_BINANCE",
        "initial_capital": 300.0,
        "active": true
    }
]
INVESTORS
    echo "   ✅ investors.json criado"
    echo "   ⚠️  Edite data/investors.json com os dados reais dos investidores"
else
    echo "   ✅ investors.json encontrado"
fi

echo ""
echo "============================================================"
echo "  ✅ INSTALAÇÃO CONCLUÍDA COM SUCESSO!"
echo "============================================================"
echo ""
echo "  Próximos passos:"
echo ""
echo "  1. Configure suas credenciais:"
echo "     $ nano .env"
echo ""
echo "  2. Configure os investidores:"
echo "     $ nano data/investors.json"
echo ""
echo "  3. Teste a conexão com a Binance:"
echo "     $ source venv/bin/activate"
echo "     $ python3 test_connection.py"
echo ""
echo "  4. Rode o teste integrado:"
echo "     $ python3 test_integrated.py"
echo ""
echo "  5. Inicie o bot em produção:"
echo "     $ python3 main.py"
echo ""
echo "  Ou use o script de execução rápida:"
echo "     $ ./run.sh"
echo ""
echo "============================================================"
