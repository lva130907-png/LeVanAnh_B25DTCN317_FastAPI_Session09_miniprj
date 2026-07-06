from fastapi import FastAPI, HTTPException, Request, Query, status
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from pydantic import BaseModel, Field, field_validator
from typing import Any, Optional, Literal
from datetime import datetime

app = FastAPI()

tasks_db = [
    {
        "id": 1,
        "title": "Thiet ke database Shop AI",
        "description": "Xay dung bang va toi uu index",
        "assignee": "QuyDev",
        "priority": 1,
        "status": "todo",
        "created_at": "2026-07-01T09:00:00Z"
    },
    {
        "id": 2,
        "title": "Code bo API Authen",
        "description": "Trien khai filter verify JWT token",
        "assignee": "FixerQ",
        "priority": 2,
        "status": "done",
        "created_at": "2026-07-01T10:00:00Z"
    }
]

class ResponseSchema(BaseModel):
    statusCode: int
    message: str
    data: Optional[Any] = None
    error: Optional[str] = None
    timestamp: str
    path: str


class TaskCreateSchema(BaseModel):
    title: str = Field(..., min_length=3, max_length=100)
    description: str = Field(..., min_length=1)
    assignee: str = Field(..., min_length=1)
    priority: int = Field(..., ge=1, le=5)

    @field_validator("assignee")
    @classmethod
    def validate_assignee(cls, value):
        value = value.strip()

        if value == "":
            raise ValueError("Assignee không được để trống")

        return value


class TaskStatusUpdateSchema(BaseModel):
    status: Literal["todo", "in_progress", "done"]


def response(status_code, message, data, error, path):
    return {
        "statusCode": status_code,
        "message": message,
        "data": data,
        "error": error,
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "path": path
    }


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    return JSONResponse(
        status_code=422,
        content=response(
            422,
            "Lỗi: Dữ liệu đầu vào không hợp lệ hoặc sai định dạng quy định!",
            None,
            "ERR-VAL-422: Validation error at Request Body fields constraint layout.",
            request.url.path
        )
    )



@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    return JSONResponse(
        status_code=exc.status_code,
        content=response(
            exc.status_code,
            exc.detail["message"],
            None,
            exc.detail["error"],
            request.url.path
        )
    )

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    return JSONResponse(
        status_code=500,
        content=response(
            500,
            "Lỗi hệ thống!",
            None,
            "ERR-500: Internal Server Error",
            request.url.path
        )
    )


@app.get("/tasks", response_model=ResponseSchema)
def get_all_tasks(request: Request, status: Optional[str] = Query(None)):

    data = tasks_db

    if status is not None:
        data = []

        for task in tasks_db:
            if task["status"] == status:
                data.append(task)

    return response(
        200,
        "Lấy danh sách công việc thành công!",
        data,
        None,
        request.url.path
    )


@app.post(
    "/tasks",
    status_code=status.HTTP_201_CREATED,
    response_model=ResponseSchema
)
def create_task(request: Request, task_in: TaskCreateSchema):

    for task in tasks_db:
        if task["title"].lower() == task_in.title.lower():
            raise HTTPException(
                status_code=400,
                detail={
                    "message": "Lỗi: Tiêu đề công việc này đã tồn tại trong nhóm!",
                    "error": "ERR-TASK-01: Task conflict: Title field duplicates an existing record."
                }
            )

    if len(tasks_db) == 0:
        new_id = 1
    else:
        new_id = max(task["id"] for task in tasks_db) + 1

    new_task = {
        "id": new_id,
        "title": task_in.title,
        "description": task_in.description,
        "assignee": task_in.assignee,
        "priority": task_in.priority,
        "status": "todo",
        "created_at": datetime.utcnow().isoformat() + "Z"
    }

    tasks_db.append(new_task)

    return response(
        201,
        "Khởi tạo công việc mới thành công!",
        new_task,
        None,
        request.url.path
    )


@app.put("/tasks/{task_id}", response_model=ResponseSchema)
def update_task_status(
    request: Request,
    task_id: int,
    status_in: TaskStatusUpdateSchema
):

    for task in tasks_db:

        if task["id"] == task_id:

            if task["status"] == "done":
                raise HTTPException(
                    status_code=400,
                    detail={
                        "message": "Lỗi: Công việc đã hoàn thành, không thể cập nhật lại!",
                        "error": "ERR-TASK-04: Task already completed."
                    }
                )

            task["status"] = status_in.status

            return response(
                200,
                "Cập nhật tiến độ công việc thành công!",
                task,
                None,
                request.url.path
            )

    raise HTTPException(
        status_code=404,
        detail={
            "message": "Lỗi: Không tìm thấy công việc!",
            "error": "ERR-TASK-03: Task not found."
        }
    )


def calculate_team_metrics():

    total_tasks = len(tasks_db)

    completed_tasks = 0

    for task in tasks_db:
        if task["status"] == "done":
            completed_tasks += 1

    if total_tasks == 0:
        completion_rate = 0
    else:
        completion_rate = round(
            completed_tasks / total_tasks * 100,
            2
        )

    return (
        total_tasks,
        completed_tasks,
        completion_rate
    )

@app.get(
    "/tasks/analytics/dashboard",
    response_model=ResponseSchema
)
def get_dashboard_analytics(request: Request):

    total_tasks, completed_tasks, completion_rate = calculate_team_metrics()

    data = {
        "total_tasks": total_tasks,
        "completed_tasks": completed_tasks,
        "completion_rate_percentage": completion_rate
    }

    return response(
        200,
        "Lấy số liệu thống kê hiệu suất nhóm thành công!",
        data,
        None,
        request.url.path
    )