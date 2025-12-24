"""
Router: Persons (R1)

Referências RAG:
- R1: Pessoa é entidade raiz
- R26: Permissões por papel (coordenador, dirigente)
- RDB4: Soft delete com deleted_reason obrigatório
"""
from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session
from uuid import UUID

from app.core.db import get_db
from app.core.context import ExecutionContext
from app.api.v1.deps.auth import get_current_context, require_role
from app.services.person_service import PersonService
from app.schemas.person import (
    PersonCreate,
    PersonUpdate,
    PersonResponse,
    PersonSoftDelete
)
from app.schemas.base import PaginatedResponse
from app.models.person import Person

router = APIRouter(tags=["Persons"])


@router.get("", response_model=PaginatedResponse[PersonResponse])
async def list_persons(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    ctx: ExecutionContext = Depends(require_role(["coordenador", "dirigente"]))
):
    """
    Lista todas as pessoas

    Permissões: coordenador, dirigente (R26)

    Referências RAG:
    - R26: Coordenador e Dirigente têm acesso a dados operacionais
    - R29: Apenas pessoas não deletadas são listadas
    """
    persons = PersonService.get_all(db, skip, limit)
    total = PersonService.count_all(db)

    return PaginatedResponse(
        items=[PersonResponse.model_validate(p) for p in persons],
        total=total,
        skip=skip,
        limit=limit
    )


@router.get("/{person_id}", response_model=PersonResponse)
async def get_person(
    person_id: str,
    db: Session = Depends(get_db),
    ctx: ExecutionContext = Depends(require_role(["coordenador", "dirigente"]))
):
    """
    Busca pessoa por ID

    Permissões: coordenador, dirigente (R26)

    Referências RAG:
    - R26: Acesso a dados de pessoas
    """
    person = PersonService.get_by_id(db, person_id)
    return PersonResponse.model_validate(person)


@router.post("", response_model=PersonResponse, status_code=status.HTTP_201_CREATED)
async def create_person(
    person_data: PersonCreate,
    db: Session = Depends(get_db),
    ctx: ExecutionContext = Depends(require_role(["coordenador", "dirigente"]))
):
    """
    Cria nova pessoa

    Permissões: coordenador, dirigente (R26)

    Referências RAG:
    - R1: Pessoa é entidade raiz (pode ser atleta ou não)
    - R26: Coordenador e Dirigente podem criar pessoas
    """
    person = PersonService.create(db, person_data)
    db.commit()
    db.refresh(person)
    return PersonResponse.model_validate(person)


@router.put("/{person_id}", response_model=PersonResponse)
async def update_person(
    person_id: str,
    person_data: PersonUpdate,
    db: Session = Depends(get_db),
    ctx: ExecutionContext = Depends(require_role(["coordenador", "dirigente"]))
):
    """
    Atualiza pessoa

    Permissões: coordenador, dirigente (R26)

    Referências RAG:
    - R26: Coordenador e Dirigente podem editar dados
    """
    person = PersonService.update(db, person_id, person_data)
    db.commit()
    db.refresh(person)
    return PersonResponse.model_validate(person)


@router.delete("/{person_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_person(
    person_id: str,
    delete_data: PersonSoftDelete,
    db: Session = Depends(get_db),
    ctx: ExecutionContext = Depends(require_role(["coordenador", "dirigente"]))
):
    """
    Soft delete de pessoa

    Permissões: coordenador, dirigente (R26)

    Referências RAG:
    - RDB4: deleted_reason obrigatório
    - R29: Exclusão lógica (nenhuma entidade é apagada fisicamente)
    """
    PersonService.soft_delete(db, person_id, delete_data)
    db.commit()
    return None  # 204 No Content
