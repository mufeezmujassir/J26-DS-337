"""Read-only extraction from the existing tourism schema."""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.graph_recommendation.graph import GraphSnapshot, build_graph
from app.models.activities import Activity
from app.models.attraction import Attraction
from app.models.attraction_activities import AttractionActivity
from app.models.attraction_categories import AttractionCategory
from app.models.categories import Category
from app.models.district import District


async def build_from_database(db: AsyncSession) -> GraphSnapshot:
    """Use a consistent read transaction supplied by the caller."""
    async def rows(model):
        return (await db.execute(select(model).order_by(model.id))).scalars().all()

    return build_graph(
        attractions=await rows(Attraction), categories=await rows(Category),
        activities=await rows(Activity), districts=await rows(District),
        category_links=await rows(AttractionCategory),
        activity_links=await rows(AttractionActivity),
    )
