"""
Anchor — Notes Router
CRUD for notes with auto RAG indexing.
"""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from core.database import get_db
from core.dependencies import get_current_user
from models.user import User
from services.note_service import (
    create_note,
    get_note,
    list_notes,
    update_note,
    delete_note,
)
from services.rag_service import hybrid_search


router = APIRouter(prefix="/notes", tags=["notes"])



class NoteCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=1000)
    content_md: str = ""
    project_id: str | None = None
    tags: list[str] | None = None
    source_task_id: str | None = None


class NoteUpdate(BaseModel):
    title: str | None = None
    content_md: str | None = None
    project_id: str | None = None
    tags: list[str] | None = None


class NoteResponse(BaseModel):
    id: str
    user_id: str
    project_id: str | None = None
    title: str
    content_md: str | None = None
    tags: list[str] | None = None
    source_task_id: str | None = None
    created_at: str
    updated_at: str

    class Config:
        from_attributes = True


class SearchRequest(BaseModel):
    query: str = Field(..., min_length=1)
    top_k: int = 5


class SearchResult(BaseModel):
    id: str
    score: float
    text: str
    metadata: dict


@router.post("", response_model=NoteResponse, status_code=status.HTTP_201_CREATED)
async def create_note_endpoint(
    body: NoteCreate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Create a note. Auto-indexes in Pinecone for RAG."""
    note = await create_note(
        user.id, body.title, body.content_md, db,
        project_id=body.project_id,
        tags=body.tags,
        source_task_id=body.source_task_id,
    )
    return note


@router.get("", response_model=dict)
async def list_notes_endpoint(
    project_id: str | None = None,
    tag: str | None = None,
    limit: int = Query(50, le=200),
    offset: int = Query(0, ge=0),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """List notes with optional filters."""
    notes, total = await list_notes(
        user.id, db, project_id=project_id,
        tag=tag, limit=limit, offset=offset,
    )
    return {
        "items": [NoteResponse.model_validate(n) for n in notes],
        "total": total,
    }


@router.get("/{note_id}", response_model=NoteResponse)
async def get_note_endpoint(
    note_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get a single note."""
    note = await get_note(note_id, user.id, db)
    if note is None:
        raise HTTPException(status_code=404, detail="Note not found")
    return note


@router.put("/{note_id}", response_model=NoteResponse)
async def update_note_endpoint(
    note_id: str,
    body: NoteUpdate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Update a note. Auto re-indexes in Pinecone."""
    note = await update_note(
        note_id, user.id, db,
        **body.model_dump(exclude_none=True),
    )
    if note is None:
        raise HTTPException(status_code=404, detail="Note not found")
    return note


@router.delete("/{note_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_note_endpoint(
    note_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Delete a note. Removes from Pinecone index."""
    success = await delete_note(note_id, user.id, db)
    if not success:
        raise HTTPException(status_code=404, detail="Note not found")


@router.post("/search", response_model=list[SearchResult])
async def search_notes(
    body: SearchRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Search notes using hybrid search (vector + keyword)."""
    try:
        results = await hybrid_search(
            body.query, user.id, db=db, top_k=body.top_k,
        )
        return [SearchResult(**r) for r in results]
    except Exception as e:
        raise HTTPException(
            status_code=503,
            detail=f"Search unavailable: {str(e)}",
        )


class ExpandRequest(BaseModel):
    instructions: str | None = None


@router.post("/{note_id}/expand", response_model=NoteResponse)
async def expand_note_endpoint(
    note_id: str,
    body: ExpandRequest | None = None,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """AI-powered note expansion — adds deeper context and structure."""
    from services.note_expander import expand_note

    try:
        note = await expand_note(
            note_id, user.id, db,
            instructions=body.instructions if body else None,
        )
    except RuntimeError as e:
        raise HTTPException(status_code=503, detail=str(e))

    if note is None:
        raise HTTPException(status_code=404, detail="Note not found")
    return note


@router.get("/{note_id}/backlinks")
async def get_backlinks_endpoint(
    note_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Find notes that reference this note (by title match)."""
    from services.note_expander import extract_backlinks
    links = await extract_backlinks(note_id, user.id, db)
    return {"backlinks": links}


@router.post("/{note_id}/auto-tag", response_model=NoteResponse)
async def auto_tag_endpoint(
    note_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """AI-powered auto-tagging — extracts tags from note content."""
    from services.note_expander import auto_tag_note
    note = await auto_tag_note(note_id, user.id, db)
    if note is None:
        raise HTTPException(status_code=404, detail="Note not found")
    return note

