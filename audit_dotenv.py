import os
import sys

def audit_and_fix_dotenv_calls(directory=".", fix=False):
    """
    Audita e, opcionalmente, corrige os arquivos .py do projeto para garantir
    que load_dotenv(override=True) seja chamado com override=True.
    """
    print("="*60)
    print("🔎 AUDITORIA DE CHAMADAS `load_dotenv(override=True)`")
    print(f"Buscando em: {os.path.abspath(directory)}")
    if fix:
        print("Modo de Correção Automática: ATIVADO")
    print("="*60)

    files_to_fix = []
    
    # Percorre todos os arquivos e diretórios a partir do diretório fornecido
    for root, dirs, files in os.walk(directory):
        # Remove o diretório 'venv' da busca para evitar modificar bibliotecas
        if 'venv' in dirs:
            dirs.remove('venv')
            print("Ignoring directory: venv/")

        for file in files:
            if file.endswith(".py"):
                file_path = os.path.join(root, file)
                try:
                    with open(file_path, 'r', encoding='utf-8') as f:
                        lines = f.readlines()
                    
                    # Verifica se o arquivo precisa de correção
                    needs_fix = False
                    for line in lines:
                        # Procura por 'load_dotenv(override=True)' exato, com espaços opcionais
                        if "load_dotenv(override=True)" in line and "override" not in line:
                            # Ignora linhas que são comentários
                            if not line.strip().startswith('#'):
                                needs_fix = True
                                break
                    
                    if needs_fix:
                        files_to_fix.append(file_path)

                except Exception as e:
                    print(f"⚠️  Não foi possível ler o arquivo {file_path}: {e}")

    if not files_to_fix:
        print("\n✅ Nenhuma chamada 'load_dotenv(override=True)' incorreta encontrada. Projeto está em conformidade!")
    else:
        print("\n❌ Encontrados os seguintes arquivos com chamadas 'load_dotenv(override=True)' a serem corrigidas:")
        for file_path in files_to_fix:
            print(f"  - {file_path}")
        
        if fix:
            print("\n🔧 Aplicando correções...")
            for file_path in files_to_fix:
                try:
                    with open(file_path, 'r', encoding='utf-8') as f:
                        content = f.read()
                    
                    # Substitui 'load_dotenv(override=True)' por 'load_dotenv(override=True)'
                    new_content = content.replace("load_dotenv(override=True)", "load_dotenv(override=True)")
                    
                    with open(file_path, 'w', encoding='utf-8') as f:
                        f.write(new_content)
                    
                    print(f"  - Corrigido: {file_path}")
                except Exception as e:
                    print(f"  - ❌ Falha ao corrigir {file_path}: {e}")
            print("\nCorreção automática concluída.")

    print("="*60)

if __name__ == "__main__":
    # Verifica se o script foi chamado com o argumento --fix
    fix_mode = "--fix" in sys.argv
    audit_and_fix_dotenv_calls(fix=fix_mode)
