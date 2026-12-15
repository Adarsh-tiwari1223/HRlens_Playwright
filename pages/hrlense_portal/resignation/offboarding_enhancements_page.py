"""
HRlens Portal — Offboarding & Exit Lifecycle Enhancements Page Object (Points 2.1–2.7).
Covers:
- Employee Profile Status / Deactivation & Notice Period Card (Points 2.1, 2.3)
- Resignation Approval Enhancements: Modify Notice Period, Waive Buyout,
  Exit Interview (Actual Reason), Sync Clearance Tasks, Reassign Task,
  Manual Release Gate, and Mark as Absconded (Points 2.2, 2.4, 2.5, 2.6, 2.7)
- Employee Exit Responsibility Mapping (/employee-exit-responsibility)
"""

import logging
from typing import Any, Dict, List
from playwright.sync_api import Page
from core.config import settings
from pages.base_page import BasePage

logger = logging.getLogger(__name__)


class OffboardingEnhancementsPage(BasePage):
    """Page Object for Offboarding & Exit Lifecycle Enhancements (Points 2.1–2.7)."""

    def __init__(self, page: Page):
        super().__init__(page)

    # ── EMPLOYEE PROFILE: STATUS / DEACTIVATION & NOTICE PERIOD (Points 2.1, 2.3) ──

    def navigate_to_employees(self) -> None:
        self.page.goto(f"{settings.BASE_URL}/employees", wait_until="domcontentloaded", timeout=30000)
        self.page.locator("button:has-text('Add New Employee'), input[placeholder*='Search' i]").first.wait_for(
            state="visible", timeout=15000
        )

    def open_employee_profile_by_name(self, employee_name: str) -> bool:
        """Searches for employee on /employees and opens their profile."""
        self.navigate_to_employees()
        search = self.page.locator("input[placeholder*='Search' i]").first
        if search.is_visible(timeout=3000):
            search.fill(employee_name)
            search.press("Enter")

        target = self.page.locator(f"text={employee_name}").first
        if not target.is_visible(timeout=5000):
            target = self.page.locator("div:has(> p:has-text('Branch'))").first
            if not target.is_visible(timeout=3000):
                return False
        target.click()
        self.page.locator("text=Personal Details").first.wait_for(state="visible", timeout=10000)
        return True

    def get_employee_status_dropdown_options(self) -> List[str]:
        """Opens the Employee Profile Status / Action menu and returns all visible options."""
        status_btn = self.page.locator(
            "button:has-text('Active'), button:has-text('Status'), select:has(option:has-text('Terminated'))"
        ).first
        status_btn.wait_for(state="visible", timeout=5000)
        tag = status_btn.evaluate("el => el.tagName.toLowerCase()")
        if tag == "select":
            return [o.strip() for o in status_btn.locator("option").all_inner_texts() if o.strip()]

        status_btn.click()
        menu = self.page.locator("[role='menu']:visible, .chakra-menu__menu-list:visible, section[role='dialog']:visible").first
        if menu.is_visible(timeout=3000):
            items = [i.strip() for i in menu.locator("[role='menuitem'], option, button").all_inner_texts() if i.strip()]
            self.page.keyboard.press("Escape")
            return items
        return []

    def verify_deactivation_modal_requires_fields(self, status_option: str = "Abscond") -> Dict[str, Any]:
        """Selects Abscond/Terminated, verifies required fields in modal, tests empty Confirm, then Cancels."""
        status_btn = self.page.locator(
            "button:has-text('Active'), button:has-text('Status'), select:has(option:has-text('Terminated'))"
        ).first
        status_btn.wait_for(state="visible", timeout=5000)
        tag = status_btn.evaluate("el => el.tagName.toLowerCase()")
        if tag == "select":
            status_btn.select_option(label=status_option)
        else:
            status_btn.click()
            self.page.locator(f"[role='menuitem']:has-text('{status_option}')").first.click()

        modal = self.page.locator("section[role='dialog']:has-text('Employee Deactivation')").first
        modal.wait_for(state="visible", timeout=5000)

        has_exit_reason = modal.locator("select.chakra-select").is_visible()
        has_lwd = modal.locator("input[type='date']").is_visible()
        has_remarks = modal.locator("textarea[placeholder*='remark' i]").is_visible()

        confirm_btn = modal.locator("button:has-text('Confirm')").first
        confirm_btn.click()
        modal_stayed_open = modal.is_visible(timeout=2000)

        cancel_btn = modal.locator("button:has-text('Cancel')").first
        if cancel_btn.is_visible(timeout=2000):
            cancel_btn.click()

        return {
            "has_exit_reason": has_exit_reason,
            "has_lwd": has_lwd,
            "has_remarks": has_remarks,
            "modal_stayed_open_on_empty_confirm": modal_stayed_open,
        }

    def is_notice_period_card_visible(self) -> bool:
        """Checks if Personal Details -> Notice Period card is visible on Employee Profile."""
        personal_tab = self.page.locator("button:has-text('Personal Details'), p:has-text('Personal Details')").first
        if personal_tab.is_visible(timeout=3000):
            personal_tab.click()
        card = self.page.locator("text=Notice Period").first
        return card.is_visible(timeout=4000)

    # ── RESIGNATION APPROVAL ACTIONS (Points 2.2, 2.4, 2.6, 2.7) ──

    def navigate_to_resignation_approval(self) -> None:
        self.page.goto(f"{settings.BASE_URL}/resignation-approval", wait_until="domcontentloaded", timeout=30000)
        self.page.locator("table, input[placeholder*='Search' i]").first.wait_for(state="visible", timeout=15000)

    def get_resignation_row_actions(self, employee_name: str) -> List[str]:
        """Searches employee on /resignation-approval and returns all action menu items."""
        self.navigate_to_resignation_approval()
        search = self.page.locator("input[placeholder*='Search employee' i], input[placeholder*='Search' i]").first
        if search.is_visible(timeout=3000):
            search.fill(employee_name)
            search.press("Enter")
            self.page.locator(f"tr:has-text('{employee_name}')").first.wait_for(state="visible", timeout=8000)

        row = self.page.locator(f"tr:has-text('{employee_name}')").first
        if not row.is_visible(timeout=3000):
            return []

        actions_btn = row.locator("td:last-child button, button[aria-label='Actions']").first
        actions_btn.click()
        menu = self.page.locator("div.chakra-menu__menu-list[role='menu']:visible, [role='menu']:visible").first
        menu.wait_for(state="visible", timeout=5000)
        items = [i.strip() for i in menu.locator("button[role='menuitem'], [role='menuitem']").all_inner_texts() if i.strip()]
        self.page.keyboard.press("Escape")
        return items or []

    # ── EMPLOYEE EXIT RESPONSIBILITY (/employee-exit-responsibility) ──

    def navigate_to_exit_responsibility(self) -> None:
        self.page.goto(f"{settings.BASE_URL}/employee-exit-responsibility", wait_until="domcontentloaded", timeout=30000)
        self.page.locator("text=Employee Exit Responsibility").first.wait_for(state="visible", timeout=10000)
