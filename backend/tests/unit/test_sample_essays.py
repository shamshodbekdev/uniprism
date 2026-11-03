"""Tests for sample essays endpoints."""

import pytest
from httpx import AsyncClient
from sqlalchemy import delete

from app.models.sample_essay import SampleEssay


@pytest.fixture
async def clean_essays(db_session):
    """Remove any pre-existing essays so tests are isolated."""
    await db_session.execute(delete(SampleEssay))
    await db_session.flush()
    yield
    await db_session.execute(delete(SampleEssay))
    await db_session.flush()


@pytest.fixture
async def seeded_essays(db_session, clean_essays):
    essays = [
        SampleEssay(
            title="Test Essay One",
            author_name="Author A",
            university="Stanford University",
            category="Academic Passion",
            content="Content A",
            analysis="Analysis A",
            tags=["tag1"],
            ai_strengths=["strength1"],
            word_count=100,
            is_published=True,
        ),
        SampleEssay(
            title="Test Essay Two",
            author_name="Author B",
            university="MIT",
            category="Career",
            content="Content B",
            analysis="Analysis B",
            tags=["tag2"],
            ai_strengths=["strength2"],
            word_count=200,
            is_published=True,
        ),
        SampleEssay(
            title="Unpublished Essay",
            author_name="Author C",
            university="Harvard University",
            category="Career",
            content="Hidden",
            analysis="Hidden",
            tags=[],
            ai_strengths=[],
            word_count=50,
            is_published=False,
        ),
    ]
    db_session.add_all(essays)
    await db_session.flush()
    return essays


@pytest.mark.asyncio
async def test_list_sample_essays_returns_published_only(client: AsyncClient, seeded_essays):
    response = await client.get("/api/v1/sample-essays")
    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 2
    assert len(data["items"]) == 2
    titles = {item["title"] for item in data["items"]}
    assert "Unpublished Essay" not in titles


@pytest.mark.asyncio
async def test_list_sample_essays_filter_by_category(client: AsyncClient, seeded_essays):
    response = await client.get("/api/v1/sample-essays?category=Career")
    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 1
    assert data["items"][0]["title"] == "Test Essay Two"


@pytest.mark.asyncio
async def test_list_sample_essays_filter_by_university(client: AsyncClient, seeded_essays):
    response = await client.get("/api/v1/sample-essays?university=MIT")
    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 1
    assert data["items"][0]["university"] == "MIT"


@pytest.mark.asyncio
async def test_list_sample_essays_search(client: AsyncClient, seeded_essays):
    response = await client.get("/api/v1/sample-essays?search=Essay One")
    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 1


@pytest.mark.asyncio
async def test_list_sample_essays_pagination(client: AsyncClient, seeded_essays):
    response = await client.get("/api/v1/sample-essays?limit=1&offset=0")
    assert response.status_code == 200
    data = response.json()
    assert len(data["items"]) == 1
    assert data["total"] == 2


@pytest.mark.asyncio
async def test_list_categories(client: AsyncClient, seeded_essays):
    response = await client.get("/api/v1/sample-essays/categories")
    assert response.status_code == 200
    categories = response.json()
    assert set(categories) == {"Academic Passion", "Career"}


@pytest.mark.asyncio
async def test_list_universities(client: AsyncClient, seeded_essays):
    response = await client.get("/api/v1/sample-essays/universities")
    assert response.status_code == 200
    universities = response.json()
    assert set(universities) == {"MIT", "Stanford University"}


@pytest.mark.asyncio
async def test_get_sample_essay_by_id(client: AsyncClient, seeded_essays):
    essay = seeded_essays[0]
    response = await client.get(f"/api/v1/sample-essays/{essay.id}")
    assert response.status_code == 200
    data = response.json()
    assert data["title"] == "Test Essay One"
    assert data["content"] == "Content A"
    assert data["ai_strengths"] == ["strength1"]


@pytest.mark.asyncio
async def test_get_sample_essay_increments_view(client: AsyncClient, seeded_essays):
    essay = seeded_essays[0]
    initial = essay.view_count

    response = await client.get(f"/api/v1/sample-essays/{essay.id}")
    assert response.status_code == 200
    assert response.json()["view_count"] == initial + 1


@pytest.mark.asyncio
async def test_get_sample_essay_not_found(client: AsyncClient, clean_essays):
    response = await client.get("/api/v1/sample-essays/999999")
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_get_unpublished_essay_returns_404(client: AsyncClient, seeded_essays):
    unpublished = seeded_essays[2]
    response = await client.get(f"/api/v1/sample-essays/{unpublished.id}")
    assert response.status_code == 404
