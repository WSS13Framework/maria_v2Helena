#!/bin/bash

# Leia as chaves diretamente do arquivo JSON
API_KEY=$(jq -r '.[0].api_key' data/investors.json)
API_SECRET=$(jq -r '.[0].api_secret' data/investors.json)

# Verifique se as chaves foram lidas
if [ -z "$API_KEY" ] || [ -z "$API_SECRET" ]; then
    echo "ERRO: Não foi possível ler as chaves do data/investors.json."
    echo "Verifique se o arquivo existe e se o 'jq' está instalado."
    exit 1
fi

echo "API Key lida: ${API_KEY:0:5}...${API_KEY: -4}"

# Parâmetros da requisição
BASE_URL="https://api.binance.com"
ENDPOINT="/api/v3/account"
TIMESTAMP=$(date +%s000 )
QUERY_STRING="timestamp=$TIMESTAMP"

# Gere a assinatura
SIGNATURE=$(echo -n "$QUERY_STRING" | openssl dgst -sha256 -hmac "$API_SECRET" | sed 's/^.* //')

# Faça a chamada com curl
echo "Fazendo a chamada para a Binance..."
curl -H "X-MBX-APIKEY: $API_KEY" "$BASE_URL$ENDPOINT?$QUERY_STRING&signature=$SIGNATURE"
