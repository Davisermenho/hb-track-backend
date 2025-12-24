"""
Seed: Categorias globais de handebol (R15, RDB11)
Categorias definidas exclusivamente por idade
"""
import os
from dotenv import load_dotenv
import psycopg2

# Carregar .env da raiz do projeto
load_dotenv()


def seed_categories():
    DATABASE_URL = os.getenv('DATABASE_URL')
    if not DATABASE_URL:
        print("[ERRO] DATABASE_URL nao definido no .env")
        return

    conn = psycopg2.connect(DATABASE_URL)
    cur = conn.cursor()

    try:
        # Verificar se já existem categorias
        cur.execute("SELECT COUNT(*) FROM categories")
        count = cur.fetchone()[0]

        if count > 0:
            print(f"[SKIP] Categorias ja existem ({count} categorias). Pulando seed.")
            return

        # Inserir categorias padrão (handebol feminino brasileiro)
        cur.execute("""
            INSERT INTO categories (code, label, min_age, max_age) VALUES
            ('SUB12', 'Sub-12', 10, 12),
            ('SUB14', 'Sub-14 (Mirim)', 13, 14),
            ('SUB16', 'Sub-16 (Infantil)', 15, 16),
            ('SUB18', 'Sub-18 (Cadete)', 17, 18),
            ('SUB20', 'Sub-20 (Juvenil)', 19, 20),
            ('ADULTO', 'Adulto', 21, NULL)
            ON CONFLICT (code) DO NOTHING;
        """)
        conn.commit()
        print("[OK] Categorias criadas!")

    except Exception as e:
        conn.rollback()
        print(f"[ERRO] {e}")
        raise
    finally:
        cur.close()
        conn.close()


if __name__ == "__main__":
    seed_categories()
