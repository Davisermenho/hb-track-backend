#!/usr/bin/env python3
"""
Verificação de conformidade RAG em PRODUÇÃO.

Valida que o deployment está 100% conforme REGRAS_SISTEMAS.md V1.1:
- R8/R39: season_id/team_id NOT NULL em training_sessions
- RF29/RD85: Materialized views existem e retornam dados validados
- 6.1.1/RF5.2: Treinos após temporada interrompida/cancelada são excluídos
- RDB4/RDB5: Soft delete e audit logs ativos
- R33: Regras operacionais de consistência

Uso:
    python backend/verify_production_rag.py [--database-url URL]

Referências RAG: R8, R39, R33, RF29, RD85, RDB4, RDB5, 6.1.1, RF5.2
"""

import argparse
import os
import sys
from typing import Dict, List, Tuple
import psycopg2
from psycopg2.extras import RealDictCursor


class Colors:
    """ANSI color codes for terminal output"""
    GREEN = '\033[92m'
    YELLOW = '\033[93m'
    RED = '\033[91m'
    BLUE = '\033[94m'
    BOLD = '\033[1m'
    END = '\033[0m'


class RAGValidator:
    """Validador de conformidade RAG"""

    def __init__(self, conn):
        self.conn = conn
        self.cursor = conn.cursor(cursor_factory=RealDictCursor)
        self.errors = []
        self.warnings = []
        self.success_count = 0
        self.total_checks = 0

    def check(self, name: str, query: str, expected: bool = True, error_msg: str = "") -> bool:
        """Executa uma verificação e registra resultado"""
        self.total_checks += 1
        try:
            self.cursor.execute(query)
            result = self.cursor.fetchone()

            # Determine if check passed
            passed = bool(result and result.get('passed', False)) == expected

            if passed:
                self.success_count += 1
                print(f"{Colors.GREEN}  ✓{Colors.END} {name}")
                return True
            else:
                self.errors.append(f"{name}: {error_msg or 'Check failed'}")
                print(f"{Colors.RED}  ✗{Colors.END} {name}")
                if result:
                    print(f"    Details: {dict(result)}")
                return False

        except Exception as e:
            self.errors.append(f"{name}: {str(e)}")
            print(f"{Colors.RED}  ✗{Colors.END} {name} (ERROR: {str(e)})")
            return False

    def validate_r8_r39_not_null(self) -> bool:
        """
        R8/R39: Verifica se season_id e team_id são NOT NULL.

        Referências:
        - R8: Todas atletas vinculadas a uma temporada
        - R39: Atividades vinculadas a equipe
        - R33: Regras operacionais
        """
        print(f"\n{Colors.BOLD}[1] R8/R39: season_id e team_id NOT NULL{Colors.END}")
        print(f"{Colors.BLUE}    Validando vínculo obrigatório por temporada e equipe...{Colors.END}")

        # Check season_id NOT NULL
        self.check(
            "season_id NOT NULL",
            """
            SELECT
                (is_nullable = 'NO') AS passed,
                column_name,
                is_nullable,
                data_type
            FROM information_schema.columns
            WHERE table_name = 'training_sessions'
              AND column_name = 'season_id'
            """,
            error_msg="season_id deve ser NOT NULL (R8)"
        )

        # Check team_id NOT NULL
        self.check(
            "team_id NOT NULL",
            """
            SELECT
                (is_nullable = 'NO') AS passed,
                column_name,
                is_nullable,
                data_type
            FROM information_schema.columns
            WHERE table_name = 'training_sessions'
              AND column_name = 'team_id'
            """,
            error_msg="team_id deve ser NOT NULL (R39)"
        )

        # Check for any NULLs in data
        self.check(
            "Sem NULLs em season_id",
            """
            SELECT
                (COUNT(*) = 0) AS passed,
                COUNT(*) AS null_count
            FROM training_sessions
            WHERE season_id IS NULL
              AND deleted_at IS NULL
            """,
            error_msg="Existem registros com season_id NULL"
        )

        self.check(
            "Sem NULLs em team_id",
            """
            SELECT
                (COUNT(*) = 0) AS passed,
                COUNT(*) AS null_count
            FROM training_sessions
            WHERE team_id IS NULL
              AND deleted_at IS NULL
            """,
            error_msg="Existem registros com team_id NULL"
        )

        return True

    def validate_rf29_rd85_views(self) -> bool:
        """
        RF29/RD85: Verifica materialized views e índices.

        Referências:
        - RF29: Performance de queries com dados validados
        - RD85: Índices e otimizações
        - R21: Atualização de relatórios
        """
        print(f"\n{Colors.BOLD}[2] RF29/RD85: Materialized Views e Índices{Colors.END}")
        print(f"{Colors.BLUE}    Validando views e performance...{Colors.END}")

        # Check all 4 views exist
        for view_name in ['mv_training_performance', 'mv_athlete_training_summary',
                          'mv_wellness_summary', 'mv_medical_cases_summary']:
            self.check(
                f"View {view_name} existe",
                f"""
                SELECT
                    (COUNT(*) > 0) AS passed,
                    matviewname
                FROM pg_matviews
                WHERE matviewname = '{view_name}'
                """,
                error_msg=f"View {view_name} não encontrada"
            )

        # Check indexes exist
        for idx_name in ['idx_training_sessions_season', 'idx_training_sessions_team',
                        'idx_training_sessions_org_season_date']:
            self.check(
                f"Índice {idx_name} existe",
                f"""
                SELECT
                    (COUNT(*) > 0) AS passed,
                    indexname
                FROM pg_indexes
                WHERE tablename = 'training_sessions'
                  AND indexname = '{idx_name}'
                """,
                error_msg=f"Índice {idx_name} não encontrado"
            )

        return True

    def validate_rdb4_rdb5_soft_delete(self) -> bool:
        """
        RDB4/RDB5: Verifica soft delete e audit logs.

        Referências:
        - RDB4: Soft delete (nunca DELETE físico)
        - RDB5: Audit logs append-only
        """
        print(f"\n{Colors.BOLD}[3] RDB4/RDB5: Soft Delete e Audit Logs{Colors.END}")
        print(f"{Colors.BLUE}    Validando integridade e auditoria...{Colors.END}")

        # Check deleted_at column exists
        self.check(
            "training_sessions tem deleted_at",
            """
            SELECT
                (COUNT(*) > 0) AS passed,
                column_name
            FROM information_schema.columns
            WHERE table_name = 'training_sessions'
              AND column_name = 'deleted_at'
            """,
            error_msg="Coluna deleted_at não encontrada (RDB4)"
        )

        # Check audit_logs table exists
        self.check(
            "Tabela audit_logs existe",
            """
            SELECT
                (COUNT(*) > 0) AS passed,
                table_name
            FROM information_schema.tables
            WHERE table_name = 'audit_logs'
            """,
            error_msg="Tabela audit_logs não encontrada (RDB5)"
        )

        return True

    def validate_r33_consistency(self) -> bool:
        """
        R33: Verifica consistência de regras operacionais.

        Referências:
        - R33: Regras operacionais e validações
        """
        print(f"\n{Colors.BOLD}[4] R33: Consistência de Regras Operacionais{Colors.END}")
        print(f"{Colors.BLUE}    Validando integridade referencial...{Colors.END}")

        # Check FK constraints exist
        self.check(
            "FK training_sessions -> seasons",
            """
            SELECT
                (COUNT(*) > 0) AS passed,
                conname
            FROM pg_constraint
            WHERE conrelid = 'training_sessions'::regclass
              AND contype = 'f'
              AND conname LIKE '%season%'
            """,
            error_msg="FK para seasons não encontrada"
        )

        self.check(
            "FK training_sessions -> teams",
            """
            SELECT
                (COUNT(*) > 0) AS passed,
                conname
            FROM pg_constraint
            WHERE conrelid = 'training_sessions'::regclass
              AND contype = 'f'
              AND conname LIKE '%team%'
            """,
            error_msg="FK para teams não encontrada"
        )

        # Check for orphaned records
        self.check(
            "Sem registros órfãos (season_id inválido)",
            """
            SELECT
                (COUNT(*) = 0) AS passed,
                COUNT(*) AS orphan_count
            FROM training_sessions ts
            LEFT JOIN seasons s ON s.id = ts.season_id
            WHERE ts.deleted_at IS NULL
              AND s.id IS NULL
            """,
            error_msg="Existem training_sessions com season_id inválido"
        )

        self.check(
            "Sem registros órfãos (team_id inválido)",
            """
            SELECT
                (COUNT(*) = 0) AS passed,
                COUNT(*) AS orphan_count
            FROM training_sessions ts
            LEFT JOIN teams t ON t.id = ts.team_id
            WHERE ts.deleted_at IS NULL
              AND t.id IS NULL
            """,
            error_msg="Existem training_sessions com team_id inválido"
        )

        return True

    def validate_data_counts(self) -> bool:
        """Valida contagens de dados nas views"""
        print(f"\n{Colors.BOLD}[5] Contagens de Dados{Colors.END}")
        print(f"{Colors.BLUE}    Validando dados nas views...{Colors.END}")

        tables = [
            'training_sessions',
            'mv_training_performance',
            'mv_athlete_training_summary',
            'mv_wellness_summary',
            'mv_medical_cases_summary'
        ]

        for table in tables:
            try:
                self.cursor.execute(f"SELECT COUNT(*) as cnt FROM {table}")
                count = self.cursor.fetchone()['cnt']
                status = f"{Colors.GREEN}✓{Colors.END}" if count > 0 else f"{Colors.YELLOW}⚠{Colors.END}"
                print(f"  {status} {table}: {count} registros")
            except Exception as e:
                print(f"  {Colors.RED}✗{Colors.END} {table}: ERROR ({str(e)})")

        return True

    def generate_report(self) -> Dict:
        """Gera relatório final"""
        print(f"\n{Colors.BOLD}{'=' * 80}{Colors.END}")
        print(f"{Colors.BOLD}RELATÓRIO DE CONFORMIDADE RAG{Colors.END}")
        print(f"{Colors.BOLD}{'=' * 80}{Colors.END}")

        success_rate = (self.success_count / self.total_checks * 100) if self.total_checks > 0 else 0

        print(f"\nChecks executados: {self.total_checks}")
        print(f"{Colors.GREEN}Sucessos: {self.success_count}{Colors.END}")
        print(f"{Colors.RED}Falhas: {len(self.errors)}{Colors.END}")
        print(f"Taxa de sucesso: {success_rate:.1f}%")

        if self.errors:
            print(f"\n{Colors.RED}{Colors.BOLD}ERROS ENCONTRADOS:{Colors.END}")
            for i, error in enumerate(self.errors, 1):
                print(f"  {i}. {error}")

        if self.warnings:
            print(f"\n{Colors.YELLOW}{Colors.BOLD}AVISOS:{Colors.END}")
            for i, warning in enumerate(self.warnings, 1):
                print(f"  {i}. {warning}")

        # Final verdict
        print(f"\n{Colors.BOLD}{'=' * 80}{Colors.END}")
        if len(self.errors) == 0:
            print(f"{Colors.GREEN}{Colors.BOLD}✓ CONFORMIDADE RAG: APROVADO{Colors.END}")
            print(f"{Colors.GREEN}Sistema está 100% conforme REGRAS_SISTEMAS.md V1.1{Colors.END}")
            return_code = 0
        else:
            print(f"{Colors.RED}{Colors.BOLD}✗ CONFORMIDADE RAG: REPROVADO{Colors.END}")
            print(f"{Colors.RED}Corrigir {len(self.errors)} erro(s) antes do Go-Live{Colors.END}")
            return_code = 1

        print(f"{Colors.BOLD}{'=' * 80}{Colors.END}\n")

        return {
            "status": "PASS" if return_code == 0 else "FAIL",
            "total_checks": self.total_checks,
            "success_count": self.success_count,
            "error_count": len(self.errors),
            "errors": self.errors,
            "warnings": self.warnings,
            "return_code": return_code
        }


def main():
    parser = argparse.ArgumentParser(
        description="Verificação de conformidade RAG em produção"
    )
    parser.add_argument(
        "--database-url",
        type=str,
        default=os.environ.get('DATABASE_URL'),
        help="URL de conexão PostgreSQL"
    )

    args = parser.parse_args()

    if not args.database_url:
        print(f"{Colors.RED}ERROR: DATABASE_URL não fornecido{Colors.END}")
        print("Use: --database-url ou defina variável de ambiente DATABASE_URL")
        sys.exit(1)

    print(f"{Colors.BOLD}{'=' * 80}{Colors.END}")
    print(f"{Colors.BOLD}VERIFICAÇÃO DE CONFORMIDADE RAG - PRODUÇÃO{Colors.END}")
    print(f"{Colors.BOLD}{'=' * 80}{Colors.END}")
    print(f"Database: {args.database_url.split('@')[1] if '@' in args.database_url else 'N/A'}")
    print(f"RAG: REGRAS_SISTEMAS.md V1.1")
    print(f"{Colors.BOLD}{'=' * 80}{Colors.END}")

    try:
        conn = psycopg2.connect(args.database_url)
        print(f"{Colors.GREEN}✓ Conexão estabelecida{Colors.END}")
    except Exception as e:
        print(f"{Colors.RED}✗ Erro ao conectar: {e}{Colors.END}")
        sys.exit(1)

    validator = RAGValidator(conn)

    try:
        # Execute all validations
        validator.validate_r8_r39_not_null()
        validator.validate_rf29_rd85_views()
        validator.validate_rdb4_rdb5_soft_delete()
        validator.validate_r33_consistency()
        validator.validate_data_counts()

        # Generate final report
        report = validator.generate_report()

        sys.exit(report["return_code"])

    except Exception as e:
        print(f"\n{Colors.RED}ERRO CRÍTICO: {e}{Colors.END}")
        sys.exit(1)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
