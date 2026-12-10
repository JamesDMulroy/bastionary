"""FastAPI router mounting the Strawberry GraphQL schema at /graphql.

- Bearer-JWT authentication required on every GraphQL request via context_getter.
- Verified token claims {sub, tenant_id, roles} placed in context for resolvers.
- /graphql/health returns a small JSON status payload (no auth).
"""
from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request, status
from strawberry.fastapi import GraphQLRouter

from services.graphql_schema import schema


router = APIRouter()


async def _graphql_context(request: Request) -> dict:
    auth_header = request.headers.get("authorization") or request.headers.get(
        "Authorization"
    )
    if not auth_header or not auth_header.lower().startswith("bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="missing_or_invalid_authorization_header",
        )
    token = auth_header.split(" ", 1)[1].strip()
    try:
        from middleware.auth import verify_bearer_token  # type: ignore
        claims = await verify_bearer_token(token)
    except ImportError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="auth_dep_unavailable",
        )
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="invalid_token"
        )
    if not claims:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="invalid_token"
        )
    return {
        "request": request,
        "claims": claims,
        "sub": claims.get("sub"),
        "tenant_id": claims.get("tenant_id"),
        "roles": claims.get("roles", []),
    }


graphql_app = GraphQLRouter(
    schema,
    graphiql=True,
    context_getter=_graphql_context,
)

router.include_router(graphql_app, prefix="/graphql")


@router.get("/graphql/health")
async def graphql_health() -> dict:
    return {"status": "ok", "schema": "graphql", "version": "1"}
