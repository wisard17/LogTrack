from uuid import UUID
import os

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, EmailStr, Field

from api.db_utils import execute_returning_one, fetch_all, fetch_one
from api.schemas.mahasiswa import MahasiswaCreate, MahasiswaResponse, MahasiswaUpdate

router = APIRouter(prefix="/mahasiswa", tags=["mahasiswa"])


class LoginProfile(BaseModel):
    id: str = Field(min_length=1)
    nama: str = Field(min_length=1, max_length=150)
    email: EmailStr


@router.post("/login", response_model=MahasiswaResponse)
def login_profile(payload: LoginProfile) -> dict:
    email = str(payload.email).lower()
    require_unsrat_email = os.getenv("REQUIRE_UNSRAT_EMAIL", "true").strip().lower() != "false"
    if require_unsrat_email and not (email.endswith("@unsrat.ac.id") or email.endswith(".unsrat.ac.id")):
        raise HTTPException(403, "Gunakan email institusi Unsrat")
    # Preserve managed roles and memberships; retain the configured administrator.
    admin_email = os.getenv("ADMIN_EMAIL", os.getenv("VITE_ADMIN_EMAIL", "")).lower()
    return execute_returning_one(
        """INSERT INTO mahasiswa (id, nama, email, role)
           VALUES (:id, :nama, :email, :role)
           ON CONFLICT (id) DO UPDATE SET nama = EXCLUDED.nama, email = EXCLUDED.email,
             role = CASE WHEN :role = 'admin' THEN 'admin' ELSE mahasiswa.role END
           RETURNING id, nama, email, role, grup_id, created_at""",
        {"id": payload.id, "nama": payload.nama, "email": email,
         "role": "admin" if admin_email and email == admin_email else "student"},
    )


@router.get("", response_model=list[MahasiswaResponse])
def list_mahasiswa(email: str | None = None, id: str | None = None) -> list[dict]:
    if email:
        if email.startswith("eq."):
            email = email[3:]
        return fetch_all(
            "SELECT id, nama, email, role, grup_id, created_at FROM mahasiswa WHERE email = :email",
            {"email": email},
        )
    if id:
        if id.startswith("eq."):
            id = id[3:]
        return fetch_all(
            "SELECT id, nama, email, role, grup_id, created_at FROM mahasiswa WHERE id = :id",
            {"id": id},
        )
    return fetch_all(
        """
        SELECT id, nama, email, role, grup_id, created_at
        FROM mahasiswa
        ORDER BY created_at DESC
        """
    )


@router.get("/{mahasiswa_id}", response_model=MahasiswaResponse)
def get_mahasiswa(mahasiswa_id: str) -> dict:
    mahasiswa = fetch_one(
        """
        SELECT id, nama, email, role, grup_id, created_at
        FROM mahasiswa
        WHERE id = :id
        """,
        {"id": mahasiswa_id},
    )
    if not mahasiswa:
        raise HTTPException(status_code=404, detail="Mahasiswa tidak ditemukan")
    return mahasiswa


@router.post("", response_model=MahasiswaResponse, status_code=201)
def create_mahasiswa(payload: MahasiswaCreate) -> dict:
    # Check if student already exists by email
    existing = fetch_one(
        "SELECT id, nama, email, role, grup_id, created_at FROM mahasiswa WHERE email = :email",
        {"email": payload.email},
    )
    if existing:
        # Update existing student if needed (e.g. name or role)
        # Convert UUID to str if present, otherwise keep None
        update_data = payload.model_dump()
        # Keep existing grup_id if payload doesn't provide one
        if not payload.grup_id:
            update_data["grup_id"] = str(existing.get("grup_id")) if existing.get("grup_id") else None
        else:
            update_data["grup_id"] = str(payload.grup_id)
        
        return execute_returning_one(
            """
            UPDATE mahasiswa
            SET id = :id, nama = :nama, role = :role, grup_id = :grup_id
            WHERE email = :email
            RETURNING id, nama, email, role, grup_id, created_at
            """,
            update_data,
        )

    # For new student
    insert_data = payload.model_dump()
    insert_data["grup_id"] = str(payload.grup_id) if payload.grup_id else None

    return execute_returning_one(
        """
        INSERT INTO mahasiswa (id, nama, email, role, grup_id)
        VALUES (:id, :nama, :email, :role, :grup_id)
        RETURNING id, nama, email, role, grup_id, created_at
        """,
        insert_data,
    )


@router.put("/{mahasiswa_id}", response_model=MahasiswaResponse)
def update_mahasiswa(mahasiswa_id: str, payload: MahasiswaUpdate) -> dict:
    # Get current data
    current = fetch_one(
        "SELECT id, nama, email, role, grup_id FROM mahasiswa WHERE id = :id",
        {"id": mahasiswa_id}
    )
    if not current:
        raise HTTPException(status_code=404, detail="Mahasiswa tidak ditemukan")

    # Update only provided fields
    update_data = payload.model_dump(exclude_unset=True)
    full_data = {
        "id": mahasiswa_id,
        "nama": update_data.get("nama", current["nama"]),
        "email": update_data.get("email", current["email"]),
        "role": update_data.get("role", current["role"]),
    }
    
    # Handle grup_id correctly in full_data
    if "grup_id" in update_data:
        full_data["grup_id"] = str(update_data["grup_id"]) if update_data["grup_id"] else None
    else:
        full_data["grup_id"] = str(current["grup_id"]) if current["grup_id"] else None

    mahasiswa = fetch_one(
        """
        UPDATE mahasiswa
        SET nama = :nama,
            email = :email,
            role = :role,
            grup_id = :grup_id
        WHERE id = :id
        RETURNING id, nama, email, role, grup_id, created_at
        """,
        full_data,
    )
    return mahasiswa


@router.patch("", response_model=MahasiswaResponse)
def patch_mahasiswa_query(payload: MahasiswaUpdate, id: str | None = None) -> dict:
    if not id:
        raise HTTPException(status_code=400, detail="ID is required")
    
    if id.startswith("eq."):
        id = id[3:]
    
    return update_mahasiswa(id, payload)


@router.patch("/{mahasiswa_id}", response_model=MahasiswaResponse)
def patch_mahasiswa(mahasiswa_id: str, payload: MahasiswaUpdate) -> dict:
    return update_mahasiswa(mahasiswa_id, payload)


@router.delete("/{mahasiswa_id}")
def delete_mahasiswa(mahasiswa_id: str) -> dict[str, str]:
    deleted = fetch_one(
        """
        DELETE FROM mahasiswa
        WHERE id = :id
        RETURNING id
        """,
        {"id": mahasiswa_id},
    )
    if not deleted:
        raise HTTPException(status_code=404, detail="Mahasiswa tidak ditemukan")
    return {"message": "Mahasiswa berhasil dihapus"}
