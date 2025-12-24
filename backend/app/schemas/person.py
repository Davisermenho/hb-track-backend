"""
Schemas: Person (R1)

Referências RAG:
- R1: Pessoa é entidade raiz
- RDB4: Soft delete obrigatório (deleted_reason)
"""
from pydantic import BaseModel, Field, field_validator
from uuid import UUID
from datetime import date, datetime
from typing import Optional
from app.schemas.base import BaseResponseSchema, SoftDeleteMixin


class PersonBase(BaseModel):
    """Campos comuns de Person"""
    full_name: str = Field(..., min_length=3, max_length=200, description="Nome completo")
    birth_date: Optional[date] = Field(None, description="Data de nascimento")
    cpf: Optional[str] = Field(None, pattern=r"^\d{11}$", description="CPF sem pontuação (11 dígitos)")
    phone: Optional[str] = Field(None, max_length=20, description="Telefone")
    email: Optional[str] = Field(None, max_length=100, description="E-mail")

    @field_validator('cpf')
    @classmethod
    def validate_cpf(cls, v: Optional[str]) -> Optional[str]:
        """Valida CPF (R1)"""
        if v is None:
            return v
        # Validação básica de CPF
        if len(v) != 11 or not v.isdigit():
            raise ValueError("CPF deve ter 11 dígitos numéricos")
        return v


class PersonCreate(PersonBase):
    """Schema para criação de Person"""
    # Campos opcionais adicionais na criação
    address_street: Optional[str] = Field(None, max_length=200)
    address_number: Optional[str] = Field(None, max_length=20)
    address_complement: Optional[str] = Field(None, max_length=100)
    address_neighborhood: Optional[str] = Field(None, max_length=100)
    address_city: Optional[str] = Field(None, max_length=100)
    address_state: Optional[str] = Field(None, max_length=2)
    address_zip_code: Optional[str] = Field(None, max_length=8)
    notes: Optional[str] = None


class PersonUpdate(BaseModel):
    """Schema para atualização parcial de Person"""
    full_name: Optional[str] = Field(None, min_length=3, max_length=200)
    birth_date: Optional[date] = None
    phone: Optional[str] = Field(None, max_length=20)
    email: Optional[str] = Field(None, max_length=100)
    address_street: Optional[str] = Field(None, max_length=200)
    address_number: Optional[str] = Field(None, max_length=20)
    address_complement: Optional[str] = Field(None, max_length=100)
    address_neighborhood: Optional[str] = Field(None, max_length=100)
    address_city: Optional[str] = Field(None, max_length=100)
    address_state: Optional[str] = Field(None, max_length=2)
    address_zip_code: Optional[str] = Field(None, max_length=8)
    notes: Optional[str] = None


class PersonResponse(PersonBase, BaseResponseSchema, SoftDeleteMixin):
    """Schema de resposta com todos os campos"""
    address_street: Optional[str] = None
    address_number: Optional[str] = None
    address_complement: Optional[str] = None
    address_neighborhood: Optional[str] = None
    address_city: Optional[str] = None
    address_state: Optional[str] = None
    address_zip_code: Optional[str] = None
    notes: Optional[str] = None


class PersonSoftDelete(BaseModel):
    """
    Schema para soft delete

    Referências RAG:
    - RDB4: deleted_reason obrigatório quando deleted_at não é null
    """
    deleted_reason: str = Field(
        ...,
        min_length=10,
        max_length=500,
        description="Motivo da exclusão (RDB4 - obrigatório)"
    )
