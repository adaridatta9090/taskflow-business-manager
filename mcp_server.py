
import os
from contextlib import asynccontextmanager

from flask import jsonify
from mcp.server.fastmcp import FastMCP
from mcp.server.transport_security import TransportSecuritySettings
from starlette.applications import Starlette
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.routing import Mount
from starlette.middleware.wsgi import WSGIMiddleware
from starlette.responses import JSONResponse

import app as taskflow

taskflow.initialize_database()

mcp = FastMCP("TaskFlow", streamable_http_path="/")


@mcp.tool()
def create_task(
    title: str,
    description: str = "",
    assignee: str = ""
) -> dict:
    """Create a task in TaskFlow."""
    with taskflow.app.test_client() as client:
        response = client.post(
            "/api/tasks",
            json={
                "title": title,
                "description": description,
                "assignee": assignee
            }
        )
        return response.get_json()


@mcp.tool()
def list_tasks() -> dict:
    """List all tasks in TaskFlow."""
    with taskflow.app.test_client() as client:
        response = client.get("/api/tasks")
        return response.get_json()


@mcp.tool()
def update_task(task_id: int, status: str) -> dict:
    """Update a task's status."""
    with taskflow.app.test_client() as client:
        response = client.put(
            f"/api/tasks/{task_id}",
            json={"status": status}
        )
        return response.get_json()


class MCPAuthMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request, call_next):
        token = os.environ.get("TASKFLOW_MCP_TOKEN")

        if not token or request.headers.get("authorization") != f"Bearer {token}":
            return JSONResponse(
                {"error": "Unauthorized"},
                status_code=401
            )

        return await call_next(request)


security = TransportSecuritySettings(
    allowed_hosts=[
        "taskflow-business-manager.onrender.com",
        "taskflow-business-manager.onrender.com:*"
    ]
)

mcp_http_app = mcp.streamable_http_app(
    transport_security=security
)

mcp_http_app.add_middleware(MCPAuthMiddleware)


@asynccontextmanager
async def lifespan(app):
    async with mcp.session_manager.run():
        yield


app = Starlette(
    routes=[
        Mount("/mcp", app=mcp_http_app),
        Mount("/", app=WSGIMiddleware(taskflow.app))
    ],
    lifespan=lifespan
)
