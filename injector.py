import os
import sys
import shutil

# O nome do arquivo que vamos modificar
TARGET_FILE = "main.py"
BACKUP_FILE = "main.py.bak"

# O bloco de código que queremos inserir
DEBUG_CODE = """
# --- DEBUG: VERIFICANDO VARIÁVEIS DE AMBIENTE ---
import os
from dotenv import load_dotenv
load_dotenv(override=True)
api_key = os.getenv('BINANCE_API_KEY')
api_secret = os.getenv('BINANCE_API_SECRET')
print('--- DEBUG INFO ---')
print(f"API Key Carregada: {api_key[:5]}...{api_key[-4:] if api_key else 'VAZIA'}")
print(f"API Secret Carregada: {'SIM' if api_secret else 'NÃO'}")
print('------------------\\n')
# --- FIM DO DEBUG ---
"""

def inject():
    """Cria um backup e injeta o código de debug no arquivo principal."""
    print(f"🔧 Injetando código de debug em '{TARGET_FILE}'...")
    
    if not os.path.exists(TARGET_FILE):
        print(f"❌ ERRO: Arquivo '{TARGET_FILE}' não encontrado.")
        return

    # 1. Criar backup, se ainda não existir
    if not os.path.exists(BACKUP_FILE):
        shutil.copyfile(TARGET_FILE, BACKUP_FILE)
        print(f"✅ Backup criado com sucesso: '{BACKUP_FILE}'")
    else:
        print(f"ℹ️  Backup '{BACKUP_FILE}' já existe. Pulando criação.")

    # 2. Ler o conteúdo original (do backup, para garantir)
    with open(BACKUP_FILE, 'r', encoding='utf-8') as f:
        original_content = f.read()

    # 3. Escrever o novo conteúdo (debug + original)
    with open(TARGET_FILE, 'w', encoding='utf-8') as f:
        f.write(DEBUG_CODE)
        f.write(original_content)
        
    print(f"✅ Código de debug injetado em '{TARGET_FILE}'.")

def revert():
    """Restaura o arquivo original a partir do backup."""
    print(f"⏪ Revertendo '{TARGET_FILE}' a partir do backup...")

    if not os.path.exists(BACKUP_FILE):
        print(f"❌ ERRO: Arquivo de backup '{BACKUP_FILE}' não encontrado. Não é possível reverter.")
        return

    # Restaura o backup
    shutil.move(BACKUP_FILE, TARGET_FILE)
    print(f"✅ '{TARGET_FILE}' foi restaurado com sucesso.")
    print(f"ℹ️  O arquivo de backup foi removido após a restauração.")

if __name__ == "__main__":
    if "--inject" in sys.argv:
        inject()
    elif "--revert" in sys.argv:
        revert()
    else:
        print("Uso:")
        print("  python injector.py --inject   (Para adicionar o código de debug)")
        print("  python injector.py --revert   (Para remover o código e restaurar o original)")
