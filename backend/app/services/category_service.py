"""
Service: Category (R15, RDB11)

Camada de lógica de negócio

Referências RAG:
- R15: Categorias globais definidas por idade
- R16: Atleta pode atuar na sua categoria ou acima
- RDB11: min_age <= max_age (validação no DB)
"""
from sqlalchemy.orm import Session
from sqlalchemy import select, func
from typing import Optional
from datetime import date

from app.models.category import Category
from app.schemas.categories import CategoryCreate, CategoryUpdate
from app.schemas.error import ErrorResponse, ErrorCode, ErrorDetail
from fastapi import HTTPException, status


class CategoryService:
    """Service para operações de Category"""

    @staticmethod
    def get_all(db: Session, skip: int = 0, limit: int = 100) -> list[Category]:
        """
        Lista todas as categorias

        Args:
            db: Sessão do banco
            skip: Offset de paginação
            limit: Limite de resultados

        Returns:
            Lista de Category ordenada por min_age

        Referências RAG:
            - R15: Categorias globais
        """
        stmt = select(Category).order_by(Category.min_age.asc()).offset(skip).limit(limit)
        return list(db.execute(stmt).scalars().all())

    @staticmethod
    def count_all(db: Session) -> int:
        """Conta todas as categorias"""
        stmt = select(func.count()).select_from(Category)
        return db.execute(stmt).scalar() or 0

    @staticmethod
    def get_by_id(db: Session, category_id: int) -> Category:
        """
        Busca categoria por ID

        Args:
            db: Sessão do banco
            category_id: ID da categoria (int)

        Returns:
            Category

        Raises:
            HTTPException 404: Se categoria não encontrada
        """
        category = db.query(Category).filter(Category.id == category_id).first()

        if not category:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=ErrorResponse(
                    error_code=ErrorCode.RESOURCE_NOT_FOUND,
                    message=f"Categoria {category_id} não encontrada",
                    request_id="",
                    details=ErrorDetail(field="category_id")
                ).model_dump()
            )

        return category

    @staticmethod
    def get_by_code(db: Session, code: str) -> Optional[Category]:
        """Busca categoria por código"""
        return db.query(Category).filter(Category.code == code).first()

    @staticmethod
    def create(db: Session, category_data: CategoryCreate) -> Category:
        """
        Cria nova categoria

        Args:
            db: Sessão do banco
            category_data: Dados da categoria

        Returns:
            Category criada

        Raises:
            HTTPException 409: Se código já existe

        Referências RAG:
            - R15: Categorias globais
            - RDB11: Validação min_age <= max_age
        """
        # Verificar se código já existe
        existing = CategoryService.get_by_code(db, category_data.code)
        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=ErrorResponse(
                    error_code=ErrorCode.VALIDATION_ERROR,
                    message=f"Categoria com código '{category_data.code}' já existe",
                    request_id="",
                    details=ErrorDetail(field="code", existing_id=str(existing.id))
                ).model_dump()
            )

        category = Category(**category_data.model_dump())
        db.add(category)
        db.flush()

        return category

    @staticmethod
    def update(db: Session, category_id: int, category_data: CategoryUpdate) -> Category:
        """
        Atualiza categoria

        Args:
            db: Sessão do banco
            category_id: ID da categoria
            category_data: Dados para atualizar

        Returns:
            Category atualizada
        """
        category = CategoryService.get_by_id(db, category_id)

        # Verificar código duplicado se está sendo alterado
        if category_data.code and category_data.code != category.code:
            existing = CategoryService.get_by_code(db, category_data.code)
            if existing:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=ErrorResponse(
                        error_code=ErrorCode.VALIDATION_ERROR,
                        message=f"Categoria com código '{category_data.code}' já existe",
                        request_id="",
                        details=ErrorDetail(field="code", existing_id=str(existing.id))
                    ).model_dump()
                )

        # Atualizar apenas campos fornecidos
        update_data = category_data.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(category, field, value)

        db.flush()
        return category

    @staticmethod
    def get_category_for_age(db: Session, birth_date: date, reference_date: date) -> Optional[Category]:
        """
        Retorna a categoria apropriada para uma idade

        Args:
            db: Sessão do banco
            birth_date: Data de nascimento
            reference_date: Data de referência (ex: início da temporada)

        Returns:
            Category apropriada ou None

        Referências RAG:
            - RD1: Idade esportiva determinada no início da temporada
            - RD2: Categoria fixa na temporada
        """
        # Calcular idade na data de referência
        age = reference_date.year - birth_date.year
        if (reference_date.month, reference_date.day) < (birth_date.month, birth_date.day):
            age -= 1

        # Buscar categoria que contenha a idade
        category = db.query(Category).filter(
            Category.min_age <= age,
            Category.max_age >= age
        ).first()

        return category

    @staticmethod
    def validate_athlete_category(
        db: Session, 
        athlete_birth_date: date, 
        category_id: int, 
        season_start: date
    ) -> bool:
        """
        Valida se atleta pode atuar na categoria

        Args:
            db: Sessão do banco
            athlete_birth_date: Data de nascimento do atleta
            category_id: ID da categoria desejada
            season_start: Data de início da temporada

        Returns:
            True se pode atuar, False caso contrário

        Referências RAG:
            - R16: Atleta pode atuar na sua categoria ou acima
            - RD1/RD2: Idade calculada no início da temporada
        """
        # Calcular idade no início da temporada
        age = season_start.year - athlete_birth_date.year
        if (season_start.month, season_start.day) < (athlete_birth_date.month, athlete_birth_date.day):
            age -= 1

        # Buscar categoria desejada
        category = CategoryService.get_by_id(db, category_id)

        # Atleta pode atuar na sua categoria ou acima (R16)
        # Categoria "acima" significa max_age maior ou igual
        if category.min_age is not None and age < category.min_age:
            return False  # Atleta muito novo para categoria

        return True
