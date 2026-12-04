from typing import Annotated
from urllib.parse import quote
from uuid import UUID

from fastapi import APIRouter, File, Form, Request, Response, UploadFile
from fastapi.responses import StreamingResponse
from pydantic import Field
from sqlalchemy import select

from app.agents.integration import AI
from app.classrooms.service import require_class
from app.core.business import Page, PageQuery, Patch, View, page
from app.core.database import DbSession
from app.core.dependencies import CurrentUser
from app.core.errors import APIError
from app.rag.service import PDF_LIMIT
from app.resources.models import CourseResource
from app.resources.service import get_authorized

router = APIRouter(tags=["resources"])


class ResourceRead(View):
    id: UUID
    class_id: UUID
    title: str
    filename: str
    mime_type: str
    size_bytes: int
    status: str
    version: int


class ResourceEdit(Patch):
    title: str | None = Field(default=None, min_length=1, max_length=160)


@router.post("/classes/{id}/resources", status_code=201, response_model=ResourceRead)
def upload_pdf(
    id: UUID,
    request: Request,
    db: DbSession,
    user: CurrentUser,
    file: Annotated[UploadFile, File()],
    title: Annotated[str, Form(min_length=1, max_length=160)],
):
    require_class(db, id, user, teacher=True, active=True, lock=True)
    if not title.strip() or file.content_type != "application/pdf":
        raise APIError(422, "invalid_input", "A title and an application/pdf upload are required.")
    if file.size is not None and file.size > PDF_LIMIT:
        raise APIError(413, "invalid_input", "PDF exceeds the upload size limit.")
    base = (file.filename or "course.pdf").replace("\\", "/").split("/")[-1]
    filename = "".join(char for char in base if char.isprintable()).strip()[:180] or "course.pdf"
    storage = request.app.state.resource_storage
    key, size = storage.write(file.file)
    resource = CourseResource(
        class_id=id,
        title=title.strip(),
        mime_type="application/pdf",
        filename=filename,
        storage_key=key,
        size_bytes=size,
    )
    try:
        db.add(resource)
        db.commit()
    except Exception:
        storage.remove(key)
        raise
    return resource


@router.get("/classes/{id}/resources", response_model=Page[ResourceRead])
def list_resources(id: UUID, db: DbSession, user: CurrentUser, paging: PageQuery):
    require_class(db, id, user)
    query = (
        select(CourseResource)
        .where(CourseResource.class_id == id)
        .order_by(
            CourseResource.created_at,
            CourseResource.id,
        )
    )
    return page(db, query, paging, ResourceRead.model_validate)


@router.get("/resources/{id}", response_model=ResourceRead)
def get_resource(id: UUID, db: DbSession, user: CurrentUser):
    return get_authorized(db, id, user)


@router.patch("/resources/{id}", response_model=ResourceRead)
def edit_resource(id: UUID, body: ResourceEdit, db: DbSession, user: CurrentUser):
    row = get_authorized(db, id, user, teacher=True, lock=True)
    row.title = body.title
    db.commit()
    return row


@router.delete("/resources/{id}", status_code=204)
def delete_resource(id: UUID, request: Request, db: DbSession, user: CurrentUser, ai: AI):
    row = get_authorized(db, id, user, teacher=True, lock=True)
    key = row.storage_key
    ai.retrieval.remove_resource(db, row.id)
    db.delete(row)
    db.commit()
    request.app.state.resource_storage.remove(key)
    return Response(status_code=204)


@router.get(
    "/resources/{id}/download",
    response_class=StreamingResponse,
    responses={
        200: {"content": {"application/pdf": {"schema": {"type": "string", "format": "binary"}}}},
    },
)
def download_resource(id: UUID, request: Request, db: DbSession, user: CurrentUser):
    row = get_authorized(db, id, user)
    file = request.app.state.resource_storage.open(row.storage_key)

    def chunks():
        with file:
            while chunk := file.read(65536):
                yield chunk

    return StreamingResponse(
        chunks(),
        media_type="application/pdf",
        headers={
            "Content-Length": str(row.size_bytes),
            "Content-Disposition": f"attachment; filename*=UTF-8''{quote(row.filename, safe='')}",
            "Cache-Control": "private, no-store",
            "X-Content-Type-Options": "nosniff",
        },
    )
