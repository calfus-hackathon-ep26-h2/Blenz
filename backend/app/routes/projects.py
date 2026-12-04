"""Projects: a named group of connectors that compliance scans and evidence are collected for."""
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import Response
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.auth import Principal
from app.models.connector import Connector
from app.models.project import Project
from app.routes.deps import get_session, require_manager
from app.schemas.connectors import MODULE_ID
from app.schemas.projects import ConnectorRef, ProjectCreate, ProjectOut

router = APIRouter(prefix="/projects", tags=["projects"])

LOAD = (selectinload(Project.connectors), selectinload(Project.owner))


def to_out(project: Project) -> ProjectOut:
    return ProjectOut(
        id=project.id,
        module_id=project.module_id,
        name=project.name,
        description=project.description,
        status=project.status,
        owner_name=project.owner.name if project.owner else None,
        created_at=project.created_at,
        connectors=[ConnectorRef(id=c.id, name=c.name, integration=c.integration) for c in project.connectors],
    )


async def load_project(session: AsyncSession, project_id: uuid.UUID) -> Project | None:
    return await session.scalar(
        select(Project).where(Project.id == project_id).options(*LOAD).execution_options(populate_existing=True)
    )


@router.get("", response_model=list[ProjectOut], summary="List the projects of one module")
async def list_projects(
    module_id: str = Query(..., min_length=1, max_length=32, pattern=MODULE_ID),
    session: AsyncSession = Depends(get_session),
) -> list[ProjectOut]:
    rows = await session.scalars(
        select(Project).where(Project.module_id == module_id).options(*LOAD).order_by(Project.created_at.desc())
    )
    return [to_out(p) for p in rows]


@router.post("", response_model=ProjectOut, status_code=201, summary="Create a project")
async def create_project(
    body: ProjectCreate,
    principal: Principal = Depends(require_manager),
    session: AsyncSession = Depends(get_session),
) -> ProjectOut:
    connectors: list[Connector] = []
    if body.connector_ids:
        connectors = list(await session.scalars(
            select(Connector).where(Connector.id.in_(body.connector_ids), Connector.module_id == body.module_id)
        ))
        if len(connectors) != len(set(body.connector_ids)):
            raise HTTPException(status_code=422, detail="One or more connectors do not exist in this module")
    project = Project(
        module_id=body.module_id,
        name=body.name.strip(),
        description=(body.description or "").strip() or None,
        owner_user_id=principal.user_id,
        connectors=connectors,
    )
    session.add(project)
    await session.commit()
    return to_out(await load_project(session, project.id))


@router.get("/{project_id}", response_model=ProjectOut, summary="Get one project")
async def get_project(project_id: uuid.UUID, session: AsyncSession = Depends(get_session)) -> ProjectOut:
    project = await load_project(session, project_id)
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")
    return to_out(project)


@router.delete("/{project_id}", status_code=204, summary="Delete a project")
async def delete_project(
    project_id: uuid.UUID,
    _: Principal = Depends(require_manager),
    session: AsyncSession = Depends(get_session),
) -> Response:
    project = await session.get(Project, project_id)
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")
    await session.delete(project)
    try:
        await session.commit()
    except IntegrityError:
        await session.rollback()
        raise HTTPException(status_code=409, detail="This project has evidence and cannot be deleted")
    return Response(status_code=204)
