"""
Aplicação principal FastAPI - HB Tracking

FASE 7 - Preparação para Produção

Referências RAG:
- R31: Ações críticas auditáveis
- R32: Log obrigatório (quem, quando, o quê)
- R34: Clube único na V1
- R42: Modo somente leitura sem vínculo ativo
"""
from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from sqlalchemy.exc import IntegrityError
from app.core.config import settings
from app.core.logging import setup_logging
from app.core.middleware import RequestIDMiddleware, SecurityHeadersMiddleware
from app.api.v1 import api_router
from app.schemas.error import ErrorCode
import logging
import traceback

# Configurar logging estruturado (FASE 7)
setup_logging(settings.ENV, settings.LOG_LEVEL)
logger = logging.getLogger(__name__)

# Criar app FastAPI
app = FastAPI(
    title=settings.API_TITLE,
    description=settings.API_DESCRIPTION,
    version=settings.API_VERSION_NUMBER,
    docs_url=f"/api/{settings.API_VERSION}/docs",
    redoc_url=f"/api/{settings.API_VERSION}/redoc",
    openapi_url=f"/api/{settings.API_VERSION}/openapi.json"
)

# CORS (restritivo em produção - FASE 7)
if settings.is_production:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "DELETE", "PATCH"],
        allow_headers=["Authorization", "Content-Type", "X-Request-ID"],
        max_age=600
    )
else:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

# Middlewares customizados (FASE 7)
app.add_middleware(RequestIDMiddleware)
app.add_middleware(SecurityHeadersMiddleware, is_production=settings.is_production)


# ============================================================================
# Exception Handlers Globais (FASE 6)
# ============================================================================

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """
    Handler para erros de validação Pydantic
    
    Retorna erro 422 com detalhes dos campos inválidos.
    """
    logger.warning(f"Validation error: {exc.errors()}")
    
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "error_code": ErrorCode.VALIDATION_ERROR.value,
            "message": "Erro de validação",
            "details": {"errors": exc.errors()},
            "request_id": request.headers.get("X-Request-ID", "unknown")
        }
    )


@app.exception_handler(IntegrityError)
async def integrity_error_handler(request: Request, exc: IntegrityError):
    """
    Handler para erros de integridade do banco
    
    Mapeia constraints do PostgreSQL para error codes específicos.
    """
    logger.error(f"IntegrityError: {exc}")
    
    # Detectar constraint específica
    error_msg = str(exc.orig) if exc.orig else str(exc)
    error_code = "DATABASE_CONSTRAINT_VIOLATION"
    message = "Violação de constraint do banco de dados"
    
    # RDB10: Team registration overlap
    if "uq_team_reg_active_athlete_team_season" in error_msg:
        error_code = ErrorCode.TEAM_REG_OVERLAP.value
        message = "Atleta já possui inscrição ativa nesta equipe/temporada (RDB10)"
    
    # RDB9: Membership overlap
    elif "membership" in error_msg.lower() and "overlap" in error_msg.lower():
        error_code = ErrorCode.MEMBERSHIP_OVERLAP.value
        message = "Vínculo sobrepõe período existente (RDB9)"
    
    # RDB8: Season overlap
    elif "season" in error_msg.lower() and "overlap" in error_msg.lower():
        error_code = ErrorCode.SEASON_OVERLAP.value
        message = "Temporada sobrepõe período existente (RDB8)"
    
    # Unique constraint (email, cpf, etc)
    elif "unique" in error_msg.lower() or "duplicate" in error_msg.lower():
        if "email" in error_msg.lower():
            error_code = ErrorCode.DUPLICATE_USER.value
            message = "Email já cadastrado"
        elif "cpf" in error_msg.lower():
            error_code = ErrorCode.DUPLICATE_PERSON.value
            message = "CPF já cadastrado"
        else:
            message = "Registro duplicado"
    
    # Foreign key constraint
    elif "foreign key" in error_msg.lower() or "violates foreign key" in error_msg.lower():
        message = "Referência inválida: registro referenciado não existe"
    
    return JSONResponse(
        status_code=status.HTTP_409_CONFLICT,
        content={
            "error_code": error_code,
            "message": message,
            "request_id": request.headers.get("X-Request-ID", "unknown")
        }
    )


@app.exception_handler(Exception)
async def generic_exception_handler(request: Request, exc: Exception):
    """
    Handler genérico para erros não tratados
    
    Retorna erro 500 e registra stack trace no log.
    """
    logger.error(f"Unhandled exception: {exc}")
    logger.error(traceback.format_exc())
    
    # Em produção, não expor detalhes do erro
    if settings.is_production:
        message = "Erro interno do servidor"
    else:
        message = f"Erro interno: {str(exc)}"
    
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "error_code": ErrorCode.INTERNAL_SERVER_ERROR.value,
            "message": message,
            "request_id": request.headers.get("X-Request-ID", "unknown")
        }
    )


# ============================================================================
# Routers
# ============================================================================

# Incluir routers
app.include_router(api_router, prefix=f"/api/{settings.API_VERSION}")


# ============================================================================
# Root Endpoint
# ============================================================================

@app.get("/")
async def root():
    """Root endpoint - redirect para docs"""
    return JSONResponse(
        content={
            "message": "HB Tracking API",
            "version": settings.API_VERSION_NUMBER,
            "docs": f"/api/{settings.API_VERSION}/docs"
        }
    )


# ============================================================================
# Startup/Shutdown Events
# ============================================================================

@app.on_event("startup")
async def startup_event():
    logger.info(
        f"🚀 HB Tracking API {settings.API_VERSION_NUMBER} iniciada",
        extra={
            "environment": settings.ENV,
            "log_level": settings.LOG_LEVEL
        }
    )
    logger.info(f"📊 Ambiente: {settings.ENV}")


@app.on_event("shutdown")
async def shutdown_event():
    logger.info("🛑 HB Tracking API encerrada")
