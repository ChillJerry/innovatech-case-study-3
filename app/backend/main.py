
import os
from pathlib import Path
from typing import Literal

import psycopg
from psycopg.rows import dict_row
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, EmailStr

# Load database configuration from the project root
load_dotenv(Path(__file__).resolve().parents[2] / ".env")

DATABASE_URL = os.getenv("DATABASE_URL")

app = FastAPI(
    title="Innovatech HR API",
    version="0.2.0"
)

# Local development only
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5500",
        "http://127.0.0.1:5500"
    ],
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"]
)


# PostgreSQL connection
def get_connection():
    return psycopg.connect(
        DATABASE_URL,
        row_factory=dict_row
    )


# Employee model
class EmployeeCreate(BaseModel):
    name: str
    email: EmailStr
    department: str
    role: Literal["Finance", "IT Support"]


# API information
@app.get("/")
def home():
    return {
        "message": "Innovatech HR API is running",
        "version": "0.2.0"
    }


# Health check
@app.get("/health")
def health():
    with get_connection() as conn:
        conn.execute("SELECT 1")

    return {
        "status": "healthy",
        "database": "connected"
    }


# Get all employees
@app.get("/employees")
def get_employees():
    with get_connection() as conn:
        employees = conn.execute(
            "SELECT * FROM employees ORDER BY id"
        ).fetchall()

    return employees


# Create a new employee
@app.post("/employees", status_code=201)
def create_employee(employee: EmployeeCreate):
    try:
        with get_connection() as conn:
            new_employee = conn.execute(
                """
                INSERT INTO employees
                    (name, email, department, role)
                VALUES (%s, %s, %s, %s)
                RETURNING *
                """,
                (
                    employee.name,
                    str(employee.email),
                    employee.department,
                    employee.role
                )
            ).fetchone()

        return new_employee

    except psycopg.errors.UniqueViolation:
        raise HTTPException(
            status_code=409,
            detail="Employee email already exists"
        )
