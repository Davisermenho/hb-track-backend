"""
Seed: Organização inicial (R34)
Cria o clube único da V1 vinculado ao superadmin
"""
import os
import uuid
from dotenv import load_dotenv
import psycopg2

# Carregar .env da raiz do projeto
load_dotenv()


def seed_organization():
    DATABASE_URL = os.getenv('DATABASE_URL')
    if not DATABASE_URL:
        print("[ERRO] DATABASE_URL nao definido no .env")
        return

    conn = psycopg2.connect(DATABASE_URL)
    cur = conn.cursor()

    try:
        # Verificar se já existe organização
        cur.execute("SELECT COUNT(*) FROM organizations")
        count = cur.fetchone()[0]

        if count > 0:
            print(f"[SKIP] Organizacao ja existe ({count} organizacao(es)). Pulando seed.")
            return

        # Verificar se existe superadmin
        cur.execute("SELECT id FROM users WHERE is_superadmin = true LIMIT 1")
        superadmin = cur.fetchone()

        if not superadmin:
            print("[ERRO] Superadmin nao encontrado. Execute 002_seed_superadmin.py primeiro.")
            return

        # Criar organização (R34 - clube único na V1)
        org_id = str(uuid.uuid4())
        cur.execute("""
            INSERT INTO organizations (id, name, owner_user_id, status)
            VALUES (%s, 'Clube HB Tracking', %s, 'ativo')
        """, (org_id, str(superadmin[0])))

        conn.commit()
        print("[OK] Organizacao criada!")
        print(f"   Nome: Clube HB Tracking")
        print(f"   ID: {org_id}")
        print(f"   Owner: {superadmin[0]}")

    except Exception as e:
        conn.rollback()
        print(f"[ERRO] {e}")
        raise
    finally:
        cur.close()
        conn.close()


if __name__ == "__main__":
    seed_organization()
