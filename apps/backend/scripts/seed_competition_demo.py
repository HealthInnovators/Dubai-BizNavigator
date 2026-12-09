"""Competition Demo Environment Seeder (clearly labeled synthetic demo & sandbox APIs)."""

from __future__ import annotations

import asyncio
import json
import os
import secrets
import uuid
from typing import Any

import httpx

from app.core.config import Environment, Settings
from app.main import create_app


async def seed_competition_demo() -> dict[str, Any]:
    """Create a realistic clearly-labeled international tech startup Dubai HQ demonstration."""
    settings = Settings(
        ENVIRONMENT=Environment.TESTING,
        DATABASE_URL="postgresql+psycopg://dbn_app:dbn_app_dev_secret@localhost:5432/dubai_biznavigator",
        MIGRATION_DATABASE_URL="postgresql+psycopg://postgres:postgres@localhost:5432/dubai_biznavigator",
        EXPOSE_AUTH_DEBUG_TOKENS=True,
        EMAIL_VERIFICATION_REQUIRED=False,
        LANGFUSE_ENABLED=False,
        BANKING_SANDBOX_MODE=True,
    )
    app = create_app(settings)
    uid = uuid.uuid4().hex[:6]
    email = f"demo.founder.{uid}@nordiccloud-demo.invalid"
    password = os.environ.get("DEMO_FOUNDER_PASSWORD") or f"Demo!{secrets.token_urlsafe(12)}A1"

    async with app.router.lifespan_context(app):
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
            reg = await client.post(
                "/api/v1/auth/register",
                json={
                    "email": email,
                    "password": password,
                    "full_name": "Astrid Lindholm (Sample Founder)",
                    "organization_name": f"NordicCloud MENA Demo {uid}",
                },
            )
            reg.raise_for_status()
            headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

            ws = await client.post(
                "/api/v1/workspaces",
                headers=headers,
                json={"name": "NordicCloud MENA Regional HQ [Sample Demo]"},
            )
            ws.raise_for_status()
            ws_id = ws.json()["id"]

            await client.put(
                f"/api/v1/licensing/intake/{ws_id}",
                headers=headers,
                json={
                    "proposed_company_name": "NordicCloud MENA Technologies [Sample]",
                    "industry_sector": "Enterprise B2B SaaS & Cloud Software",
                    "business_description": "SAMPLE DEMO ONLY: Nordic SaaS expansion regional HQ in Dubai Internet City.",
                    "business_activity": "Computer Systems & Software Designing",
                    "revenue_model": "B2B",
                    "saas_or_marketplace_model": "saas",
                    "target_customers": ["GCC Enterprises", "European Banks"],
                    "uae_local_market_required": False,
                    "international_trading_required": True,
                    "expected_annual_revenue_aed": 1200000,
                    "number_of_founders": 2,
                    "shareholding_structure": [
                        {
                            "holder_name": "Astrid Lindholm",
                            "holder_type": "individual",
                            "ownership_percentage": 60.0,
                            "nationality": "Sweden",
                        },
                        {
                            "holder_name": "Omar Al Suwaidi",
                            "holder_type": "individual",
                            "ownership_percentage": 40.0,
                            "nationality": "UAE",
                        },
                    ],
                    "number_of_employees": 6,
                    "visa_requirements": 4,
                    "office_requirements": "coworking",
                    "available_capital_aed": 250000,
                    "preferred_setup_budget_aed": 45000,
                    "last_saved_step": "review",
                },
            )

            lic = await client.post(
                f"/api/v1/licensing/workspaces/{ws_id}/analyze",
                headers=headers,
                json={},
            )
            lic.raise_for_status()

            return {
                "label": "COMPETITION_SAMPLE_DEMO_DATA — EXTERNAL APIS ARE SANDBOXED/SIMULATED",
                "demo_credentials": {"email": email, "password": password},
                "workspace_id": ws_id,
                "recommended_authority": lic.json()["recommended_authority"],
                "recommended_pathway": lic.json()["pathway"],
                "api_docs_url": "http://localhost:8000/docs",
                "frontend_url": "http://localhost:3000",
            }


def main() -> None:
    if hasattr(asyncio, "WindowsSelectorEventLoopPolicy"):
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    print(json.dumps(asyncio.run(seed_competition_demo()), indent=2))


if __name__ == "__main__":
    main()
