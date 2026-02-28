import os
import time
import hmac
import hashlib
import requests
from urllib.parse import urlencode
from dotenv import load_dotenv

# --- Configuração ---
# Carrega variáveis do arquivo .env
load_dotenv(override=True)

# Pega as credenciais e configurações do ambiente
BASE_URL = os.getenv("BINANCE_BASE_URL", "https://api.binance.com" ).rstrip("/")
API_KEY = (os.getenv("BINANCE_API_KEY") or "").strip()
API_SECRET = (os.getenv("BINANCE_API_SECRET") or "").strip()
RECV_WINDOW = int(os.getenv("BINANCE_RECV_WINDOW", "5000"))

# --- Funções Auxiliares ---
def print_status(step, message, is_ok=True):
    """Imprime uma linha de status formatada."""
    status = "✅ OK" if is_ok else "❌ ERRO"
    print(f"[{step}] {status}: {message}")

def print_info(message):
    """Imprime uma linha de informação."""
    print(f"   ➡️  {message}")

def print_warning(message):
    """Imprime um aviso."""
    print(f"   ⚠️  AVISO: {message}")

def sign(params: dict) -> str:
    """Gera a assinatura HMAC-SHA256 para a query string."""
    query_string = urlencode(params)
    return hmac.new(API_SECRET.encode("utf-8"), query_string.encode("utf-8"), hashlib.sha256).hexdigest()

def make_signed_request(endpoint: str, params: dict = None):
    """Faz uma requisição para um endpoint assinado da Binance."""
    if params is None:
        params = {}
    
    # Adiciona timestamp e recvWindow
    timestamp = int(time.time() * 1000)
    params['timestamp'] = timestamp
    params['recvWindow'] = RECV_WINDOW
    
    # Gera assinatura
    params['signature'] = sign(params)
    
    # Monta a URL e os headers
    url = f"{BASE_URL}{endpoint}"
    headers = {'X-MBX-APIKEY': API_KEY}
    
    try:
        response = requests.get(url, headers=headers, params=params, timeout=10)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        if e.response is not None:
            print_info(f"Status da Resposta: {e.response.status_code}")
            print_info(f"Corpo da Resposta: {e.response.text}")
        return None

# --- Script Principal de Validação ---
if __name__ == "__main__":
    print("="*50)
    print("   SCRIPT DE VALIDAÇÃO DE CHAVES API BINANCE")
    print("="*50)

    # 1. Validação das credenciais no .env
    print_info("Passo 1: Verificando credenciais no arquivo .env")
    key_ok = bool(API_KEY)
    secret_ok = bool(API_SECRET)
    print_status("1.1", "API_KEY carregada.", key_ok)
    print_status("1.2", "API_SECRET carregada.", secret_ok)
    if not (key_ok and secret_ok):
        print_warning("As chaves não foram encontradas no .env. Verifique o arquivo.")
        exit()
    print_info(f"API Key encontrada: {API_KEY[:5]}...{API_KEY[-4:]}")
    print("-" * 50)

    # 2. Teste de conectividade pública
    print_info("Passo 2: Testando conectividade com endpoint público (/api/v3/ping)")
    try:
        ping_response = requests.get(f"{BASE_URL}/api/v3/ping", timeout=5)
        if ping_response.status_code == 200:
            print_status("2.1", "Conexão com a Binance bem-sucedida.", True)
        else:
            print_status("2.1", f"Falha na conexão. Status: {ping_response.status_code}", False)
            exit()
    except requests.exceptions.RequestException as e:
        print_status("2.1", f"Não foi possível conectar à Binance. Erro: {e}", False)
        exit()
    print("-" * 50)

    # 3. Teste de endpoint assinado (permissões)
    print_info("Passo 3: Testando endpoint assinado (/sapi/v1/account/apiRestrictions)")
    print_info("Isso valida a chave, assinatura, restrição de IP e permissões de leitura.")
    
    restrictions = make_signed_request("/sapi/v1/account/apiRestrictions")
    
    if restrictions:
        print_status("3.1", "Chave de API e assinatura são VÁLIDAS.", True)
        print_info("Detalhes das permissões da chave:")
        print_info(f"  - Restrição de IP habilitada: {restrictions.get('ipRestrict', 'N/A')}")
        print_info(f"  - Permite Leitura: {restrictions.get('enableReading', 'N/A')}")
        print_info(f"  - Permite Trading Spot/Margin: {restrictions.get('enableSpotAndMarginTrading', 'N/A')}")
        print_info(f"  - Permite Saques: {restrictions.get('enableWithdrawals', 'N/A')}")
        
        if not restrictions.get('enableReading'):
            print_warning("A permissão de 'Leitura' (Enable Reading) está desativada. Isso pode causar falhas.")
        if restrictions.get('ipRestrict'):
             print_warning("Sua chave tem RESTRIÇÃO DE IP. Verifique se o IP do seu servidor está na lista de permissões na Binance.")
    else:
        print_status("3.1", "Falha ao acessar endpoint assinado.", False)
        print_warning("Causas comuns: API Key/Secret inválida, restrição de IP não configurada, ou relógio do servidor dessincronizado.")

    print("="*50)
    print("Validação concluída.")
    print("="*50)
