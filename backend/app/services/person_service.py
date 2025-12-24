"""
Service: Person (R1)

Camada de lógica de negócio

Referências RAG:
- R1: Pessoa é entidade raiz
- RDB4: Soft delete com deleted_reason obrigatório
- R29: Exclusão lógica (nenhuma entidade relevante é apagada fisicamente)
"""
from sqlalchemy.orm import Session
from sqlalchemy import select
from uuid import UUID
from typing import Optional
from datetime import datetime

from app.models.person import Person
from app.schemas.person import PersonCreate, PersonUpdate, PersonSoftDelete
from app.schemas.error import ErrorResponse, ErrorCode, ErrorDetail
from fastapi import HTTPException, status


class PersonService:
    """Service para operações de Person"""

    @staticmethod
    def get_all(db: Session, skip: int = 0, limit: int = 100) -> list[Person]:
        """
        Lista todas as pessoas (exceto deletadas)

        Args:
            db: Sessão do banco
            skip: Offset de paginação
            limit: Limite de resultados

        Returns:
            Lista de Person

        Referências RAG:
            - R29: Exclusão lógica (filtra deleted_at == None)
        """
        stmt = select(Person).where(Person.deleted_at == None).offset(skip).limit(limit)
        return list(db.execute(stmt).scalars().all())

    @staticmethod
    def count_all(db: Session) -> int:
        """
        Conta todas as pessoas não deletadas

        Args:
            db: Sessão do banco

        Returns:
            Total de pessoas ativas
        """
        from sqlalchemy import func
        stmt = select(func.count()).select_from(Person).where(Person.deleted_at == None)
        return db.execute(stmt).scalar() or 0

    @staticmethod
    def get_by_id(db: Session, person_id: str) -> Person:
        """
        Busca pessoa por ID

        Args:
            db: Sessão do banco
            person_id: UUID da pessoa (string)

        Returns:
            Person

        Raises:
            HTTPException 404: Se pessoa não encontrada

        Referências RAG:
            - R29: Só retorna se não deletada
        """
        person = db.query(Person).filter(
            Person.id == person_id,
            Person.deleted_at == None
        ).first()

        if not person:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=ErrorResponse(
                    error_code=ErrorCode.RESOURCE_NOT_FOUND,
                    message=f"Person {person_id} não encontrada",
                    request_id="",
                    details=ErrorDetail(field="person_id")
                ).model_dump()
            )

        return person

    @staticmethod
    def create(db: Session, person_data: PersonCreate) -> Person:
        """
        Cria nova pessoa

        Args:
            db: Sessão do banco
            person_data: Dados da pessoa

        Returns:
            Person criada

        Raises:
            HTTPException 409: Se CPF já existe

        Referências RAG:
            - R1: Pessoa é entidade raiz
        """
        # Validar CPF único
        if person_data.cpf:
            existing = db.query(Person).filter(
                Person.cpf == person_data.cpf,
                Person.deleted_at == None
            ).first()

            if existing:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=ErrorResponse(
                        error_code=ErrorCode.DUPLICATE_PERSON,
                        message=f"CPF {person_data.cpf} já cadastrado",
                        request_id="",
                        details=ErrorDetail(
                            field="cpf",
                            existing_id=str(existing.id)
                        )
                    ).model_dump()
                )

        # Criar person
        person = Person(**person_data.model_dump())
        db.add(person)
        db.flush()  # Gerar ID antes de commit

        return person

    @staticmethod
    def update(db: Session, person_id: str, person_data: PersonUpdate) -> Person:
        """
        Atualiza pessoa

        Args:
            db: Sessão do banco
            person_id: UUID da pessoa (string)
            person_data: Dados para atualizar

        Returns:
            Person atualizada

        Referências RAG:
            - R1: Atualização de dados da pessoa
        """
        person = PersonService.get_by_id(db, person_id)

        # Atualizar apenas campos fornecidos
        update_data = person_data.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(person, field, value)

        db.flush()
        return person

    @staticmethod
    def soft_delete(db: Session, person_id: str, delete_data: PersonSoftDelete) -> Person:
        """
        Soft delete de pessoa

        Args:
            db: Sessão do banco
            person_id: UUID da pessoa (string)
            delete_data: Motivo da exclusão

        Returns:
            Person deletada

        Referências RAG:
            - RDB4: deleted_reason obrigatório
            - R29: Exclusão lógica (nenhuma entidade é apagada fisicamente)
        """
        person = PersonService.get_by_id(db, person_id)

        person.deleted_at = datetime.utcnow()
        person.deleted_reason = delete_data.deleted_reason

        db.flush()
        return person
