from fastapi import APIRouter, Request, Response
from pydantic import Field
from sqlalchemy import select

from app.classrooms.models import Classroom
from app.core.business import Patch, invalid_state
from app.core.database import DbSession
from app.core.dependencies import CurrentUser
from app.core.schemas import ErrorResponse
from app.qa.models import Question
from app.users.models import User
from app.users.schemas import UserRead

router = APIRouter(prefix="/users", tags=["users"])


class ProfileEdit(Patch):
    display_name: str | None = Field(default=None, min_length=1, max_length=120)


@router.get("/me", response_model=UserRead, responses={401: {"model": ErrorResponse}})
def current_user(user: CurrentUser, response: Response) -> UserRead:
    response.headers["Cache-Control"] = "no-store"
    return UserRead.model_validate(user)


@router.patch("/me", response_model=UserRead)
def edit_user(body: ProfileEdit, user: CurrentUser, db: DbSession):
    user.display_name = body.display_name
    db.commit()
    return user


@router.delete("/me", status_code=204)
def delete_user(request: Request, user: CurrentUser, db: DbSession):
    row = db.get(User, user.id, with_for_update=True)
    if db.scalar(select(Classroom.id).where(Classroom.teacher_id == row.id).limit(1)) is not None:
        raise invalid_state(
            "Account owns retained classrooms. Contact an administrator for deletion."
        )
    questions = db.scalars(
        select(Question).where(Question.student_id == user.id).order_by(Question.id)
    ).all()
    for question in questions:
        request.app.state.ai.business.remove_question(db, question.id, user.id)
        db.delete(question)
    db.flush()
    db.delete(row)
    db.commit()
    return Response(status_code=204)
