"""
HRlens Portal — Offboarding & Exit Lifecycle Workflow (Points 2.1–2.7).
Combines UI verification with Playwright's built-in API request context
for backend contract validation.
"""

import logging
from typing import Any, Dict, List, Optional
from playwright.sync_api import Page
from core.config import settings
from pages.hrlense_portal.resignation.offboarding_enhancements_page import OffboardingEnhancementsPage

logger = logging.getLogger(__name__)


class OffboardingLifecycleWorkflow:
    """Orchestrates Points 2.1–2.7 verification across UI and Playwright API context."""

    def __init__(self, page: Page):
        self.page = page
        self.pom = OffboardingEnhancementsPage(page)

    def get_auth_headers(self) -> Dict[str, str]:
        """Captures Bearer token from authenticated browser session."""
        captured = {"token": ""}

        def _on_req(req):
            auth = req.headers.get("authorization", "")
            if auth.startswith("Bearer ") and not captured["token"]:
                captured["token"] = auth

        self.page.on("request", _on_req)
        self.page.goto(f"{settings.BASE_URL}/resignation-approval", wait_until="domcontentloaded", timeout=30000)
        self.page.locator("table, input[placeholder*='Search' i]").first.wait_for(state="visible", timeout=15000)
        self.page.remove_listener("request", _on_req)
        return {"Authorization": captured["token"], "Content-Type": "application/json"} if captured["token"] else {}

    def fetch_resignations_api(self, headers: Dict[str, str]) -> List[Dict[str, Any]]:
        url = (
            f"{settings.API_BASE_URL}/Resignation?"
            "lazyParams=%7B%22first%22%3A0%2C%22rows%22%3A50%2C%22page%22%3A0%2C%22sortField%22%3A%22%22%2C%22sortOrder%22%3A1%7D"
            "&filter=%7B%7D&search="
        )
        resp = self.page.request.get(url, headers=headers)
        if not resp.ok:
            return []
        data = resp.json()
        return data.get("records", data.get("data", [])) if isinstance(data, dict) else data

    def fetch_active_employees_api(self, headers: Dict[str, str]) -> List[Dict[str, Any]]:
        resp = self.page.request.get(f"{settings.API_BASE_URL}/Hrlense_Employee/EmployeeList", headers=headers)
        return resp.json() if resp.ok else []

    def fetch_profile_card_api(self, headers: Dict[str, str], employee_id: int) -> Dict[str, Any]:
        resp = self.page.request.get(
            f"{settings.API_BASE_URL}/Hrlense_Employee/profileCard?employeeId={employee_id}",
            headers=headers,
        )
        return resp.json() if resp.ok else {}
