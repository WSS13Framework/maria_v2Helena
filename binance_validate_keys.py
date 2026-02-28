cat > validate_keys.py <<'PY'
import os
import time
import hmac
import hashlib
from urllib.parse import urlencode

import requests
from dotenv import load_dotenv

load_dotenv(override=True)

BASE_URL = os.getenv("BINANCE_BASE_URL", "https://api.binance.com").rstrip("/")
API_KEY = (os.getenv("BINANCE_API_KEY") or "").strip()
API_SECRET = (os.getenv("BINANCE_API_SECRET") or "").strip()
RECV_WINDOW = int(os.getenv("BINANCE_RECV_WINDOW", "5000"))

def redact(s: str, a=6, b=4) -> str:
    if not s:
        return ""
    return f"{s[:a]}...{s[-b:]}" if len(s) > a + b else "[REDACTED]"

def sign(params: dict, secret: str) -> str:
    qs = urlencode(params)
    return hmac.new(secret.encode(), qs.encode(), hashlib.sha256).hexdigest()

def get(path: str, params=None, signed=False):
    if params is None:
        params = {}

    headers = {"X-MBX-APIKEY": API_KEY} if API_KEY else {}

    if signed:
        params["timestamp"] = int(time.time() * 1000)
        params["recvWindow"] = RECV_WINDOW
        params["signature"] = sign(params, API_SECRET)

    url = f"{BASE_URL}{path}"
    r = requests.get(url, params=params, headers=headers, timeout=15)
    return r

def main():
    print("=" * 60)
    print("VALIDAÇÃO BINANCE API KEY (HMAC) - Maria Helena v2")
    print("=" * 60)

    # 1) env
    print("\n[1/5] Variáveis...")
    if not API_KEY or not API_SECRET:
        print("  ERRO: BINANCE_API_KEY/BINANCE_API_SECRET não encontrados no .env/ambiente.")
        return 2
    if any(c.isspace() for c in API_KEY) or any(c.isspace() for c in API_SECRET):
        print("  ERRO: há espaços/quebras de linha na key/secret (copiar/colar costuma causar isso).")
        return 3
    print(f"  BASE_URL: {BASE_URL}")
    print(f"  API Key: {redact(API_KEY)}")
    print(f"  Secret:  {redact(API_SECRET)}")

    # 2) ping público
    print("\n[2/5] Conectividade pública (/api/v3/ping)...")
    r = get("/api/v3/ping")
    if r.status_code != 200:
        print(f"  ERRO HTTP {r.status_code}: {r.text[:200]}")
        return 4
    print("  OK")

    # 3) server time
    print("\n[3/5] Server time (/api/v3/time)...")
    r = get("/api/v3/time")
    if r.status_code != 200:
        print(f"  ERRO HTTP {r.status_code}: {r.text[:200]}")
        return 5
    st = r.json().get("serverTime")
    print(f"  OK - serverTime: {st}")

    # 4) endpoint assinado “leve” (validar assinatura)
 
