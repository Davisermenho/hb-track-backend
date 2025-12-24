"""
Master script para executar todos os seeds em ordem

Ordem de execução:
1. roles (já aplicado pela migração inicial)
2. superadmin (já aplicado pela migração inicial)
3. organization
4. categories (já aplicado pela migração inicial)

Este script pode ser executado de forma idempotente - cada seed verifica
se os dados já existem antes de inserir.
"""
import os
import sys
import importlib.util
from pathlib import Path

def load_seed_function(filepath, function_name):
    """Carrega função de seed de um arquivo"""
    spec = importlib.util.spec_from_file_location("seed_module", filepath)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return getattr(module, function_name)

# Carregar funções de seed
seed_dir = Path(__file__).parent
seed_roles = load_seed_function(seed_dir / "001_seed_roles.py", "seed_roles")
seed_superadmin = load_seed_function(seed_dir / "002_seed_superadmin.py", "seed_superadmin")
seed_organization = load_seed_function(seed_dir / "004_seed_organization.py", "seed_organization")
seed_categories = load_seed_function(seed_dir / "003_seed_categories.py", "seed_categories")


def main():
    print("=" * 70)
    print("EXECUTANDO TODOS OS SEEDS")
    print("=" * 70)

    print("\n[1/4] Roles (R4)...")
    try:
        seed_roles()
    except Exception as e:
        print(f"[ERRO] Falha ao executar seed de roles: {e}")
        return 1

    print("\n[2/4] Super Admin (R3, RDB6)...")
    try:
        seed_superadmin()
    except Exception as e:
        print(f"[ERRO] Falha ao executar seed de superadmin: {e}")
        return 1

    print("\n[3/4] Organization (R34)...")
    try:
        seed_organization()
    except Exception as e:
        print(f"[ERRO] Falha ao executar seed de organization: {e}")
        return 1

    print("\n[4/4] Categories (R15, RDB11)...")
    try:
        seed_categories()
    except Exception as e:
        print(f"[ERRO] Falha ao executar seed de categories: {e}")
        return 1

    print("\n" + "=" * 70)
    print("[OK] TODOS OS SEEDS EXECUTADOS COM SUCESSO!")
    print("=" * 70)
    return 0


if __name__ == "__main__":
    sys.exit(main())
