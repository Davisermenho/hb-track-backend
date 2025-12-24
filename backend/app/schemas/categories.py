"""
Schemas: Category (R15, RDB11)

Referências RAG:
- R15: Categorias globais definidas por idade
- R16: Atleta pode atuar na sua categoria ou acima
- RDB11: min_age <= max_age (CHECK constraint)
"""
from pydantic import BaseModel, Field, model_validator
from typing import Optional
from datetime import datetime


class CategoryBase(BaseModel):
    """Campos comuns de Category"""
    code: str = Field(..., min_length=2, max_length=10, description="Código único (ex: U14, U16)")
    label: str = Field(..., min_length=3, max_length=50, description="Nome descritivo (ex: Infantil, Cadete)")
    min_age: Optional[int] = Field(None, ge=5, le=100, description="Idade mínima")
    max_age: Optional[int] = Field(None, ge=5, le=100, description="Idade máxima")

    @model_validator(mode='after')
    def validate_age_range(self):
        """Valida que min_age <= max_age (RDB11)"""
        if self.min_age is not None and self.max_age is not None:
            if self.min_age > self.max_age:
                raise ValueError("min_age deve ser menor ou igual a max_age (RDB11)")
        return self


class CategoryCreate(CategoryBase):
    """Schema para criação de Category"""
    pass


class CategoryUpdate(BaseModel):
    """Schema para atualização parcial de Category"""
    code: Optional[str] = Field(None, min_length=2, max_length=10)
    label: Optional[str] = Field(None, min_length=3, max_length=50)
    min_age: Optional[int] = Field(None, ge=5, le=100)
    max_age: Optional[int] = Field(None, ge=5, le=100)

    @model_validator(mode='after')
    def validate_age_range(self):
        """Valida que min_age <= max_age (RDB11)"""
        if self.min_age is not None and self.max_age is not None:
            if self.min_age > self.max_age:
                raise ValueError("min_age deve ser menor ou igual a max_age (RDB11)")
        return self


class CategoryResponse(CategoryBase):
    """Schema de resposta com todos os campos"""
    id: int = Field(..., description="ID da categoria (SERIAL)")
    created_at: datetime = Field(..., description="Data de criação (UTC)")
    updated_at: datetime = Field(..., description="Data da última atualização (UTC)")

    model_config = {"from_attributes": True}


class CategoryList(BaseModel):
    """Lista de categorias"""
    items: list[CategoryResponse]
    total: int
