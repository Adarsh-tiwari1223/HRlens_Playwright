"""
HRlens Portal — HR Resignation Workflow (Workflow Tier).
Handles business workflow orchestration for HR-side resignation actions.
"""

from typing import Dict, Union
from playwright.sync_api import Page
from pages.hrlense_portal.resignation.resignation_page import ResignationPage
import logging
logger = logging.getLogger(__name__)



class HrResignationWorkflow:
    def __init__(self, page: Page):
        self.page = page
        self.res_page = ResignationPage(page)

    def execute_hr_revoke_request_workflow(self, employee_name: str) -> bool:
        """
        Executes HR Revoke Request Flow:
        1. Navigates Offboarding -> • Resignation Request (p:has-text('Resignation Requests'))
        2. Types dynamic employee_name in input[placeholder="Search employee by name..."]
        3. Inspects status badge (.chakra-badge) in tr:has-text(employee_name)
        4. If status is 'Resignation Requested' (or 'Applied'), clicks employee name to open modal (header:has-text('Resignation Details'))
        5. Verifies button:has-text('Revoke') is visible -> clicks Revoke -> clicks Confirm / Yes
        """
        logger.info("=" * 60)
        logger.info(f"STARTING HR REVOKE REQUEST WORKFLOW FOR EMPLOYEE: '{employee_name}'")
        logger.info("=" * 60)

        is_success = self.res_page.hr_revoke_request_flow(employee_name=employee_name)
        logger.info(f"HR Revoke Request Workflow Result for '{employee_name}': {is_success}")
        return is_success

    def verify_hr_table_status_workflow(self, employee_name: str) -> str:
        """
        Searches employee in HR Resignation table and reads status badge.
        """
        logger.info("=" * 60)
        logger.info(f"STARTING HR TABLE STATUS VERIFICATION FOR EMPLOYEE: '{employee_name}'")
        logger.info("=" * 60)

        self.res_page.navigate_to_hr_resignation_approval()
        self.res_page.search_employee_in_hr_table(employee_name)
        status = self.res_page.get_hr_table_employee_status(employee_name)
        logger.info(f"HR Table Status for '{employee_name}': '{status}'")
        return status

    def validate_buyout_prevents_hr_revoke_workflow(self, employee_name: str) -> bool:
        """
        Verifies that when an Employee has applied for Buyout Request, HR's Revoke option is BLOCKED.
        """
        logger.info("=" * 60)
        logger.info(f"STARTING HR BUYOUT REVOKE RESTRICTION WORKFLOW FOR: '{employee_name}'")
        logger.info("=" * 60)

        self.res_page.navigate_to_hr_resignation_approval()
        self.res_page.search_employee_in_hr_table(employee_name)
        status = self.res_page.get_hr_table_employee_status(employee_name)

        if "buyout" in status.lower():
            logger.info(f"Status is '{status}': Revoke option is BLOCKED as expected!")
            return False

        modal_opened = self.res_page.open_hr_resignation_details_modal(employee_name)
        if modal_opened:
            is_revoke_visible = self.res_page.is_modal_revoke_button_visible()
            return is_revoke_visible
        return False

    def process_buyout_request_workflow(self, employee_name: str, process: bool = True) -> str:
        """
        Executes HR Process Buyout Request Workflow:
        1. Navigates to Offboarding -> Resignation Approval
        2. Searches employee_name in table
        3. Clicks Actions hamburger button -> selects 'Buyout Request' menu item to open drawer
        4. Clicks 'Process Buyout' (or 'Reject Buyout') button and returns toast message!
        """
        action_str = "PROCESS" if process else "REJECT"
        logger.info("=" * 60)
        logger.info(f"STARTING HR {action_str} BUYOUT REQUEST WORKFLOW FOR: '{employee_name}'")
        logger.info("=" * 60)

        drawer_opened = self.res_page.open_hr_buyout_request_drawer(employee_name)
        if not drawer_opened:
            logger.error(f"Failed to open 'Buyout Request' drawer for '{employee_name}'")
            return ""

        toast = self.res_page.process_or_reject_hr_buyout(process=process)
        logger.info(f"HR {action_str} Buyout Toast Captured: '{toast}'")
        return toast

    def execute_hr_exit_clearance_workflow(
        self,
        employee_name: str,
        remarks: str = "HR Exit formalities and document checklist completed"
    ) -> Dict[str, Union[bool, str]]:
        """
        Executes HR Exit Clearance workflow on /exit-clearance:
        Completes HR-side offboarding checklist task to achieve full 2/2 clearance.
        """
        logger.info("=" * 60)
        logger.info(f"STARTING HR EXIT CLEARANCE WORKFLOW FOR: '{employee_name}'")
        logger.info("=" * 60)

        return self.res_page.process_hr_exit_clearance(
            employee_name=employee_name,
            remarks=remarks
        )

    def execute_start_fnf_workflow(self, employee_name: str) -> str:
        """
        Executes HR Start FnF Process workflow on /resignation-approval:
        Opens Actions menu (=) and triggers Start FnF Process to send case to Accounts.
        """
        logger.info("=" * 60)
        logger.info(f"STARTING HR INITIATE FnF PROCESS WORKFLOW FOR: '{employee_name}'")
        logger.info("=" * 60)

        return self.res_page.trigger_start_fnf_process(employee_name=employee_name)

    def execute_send_released_employee_letters_workflow(
        self,
        employee_name: str,
        letters: list = None,
        custom_content_map: Dict[str, str] = None,
        verify_sync: bool = True,
        signatory_index: int = 1
    ) -> Dict[str, Union[bool, Dict[str, Union[str, bool]]]]:
        """
        Executes dispatch of release letters on /released-employee by HR:
        Letters supported:
        - 'Relieving Letter'
        - 'Full & Final Settlement'
        - 'Experience Letter'
        
        Features:
        1. Opens preview via row actions menu
        2. If custom_content_map provided, edits left-side SunEditor
        3. If verify_sync=True, verifies that the left-side edit dynamically updates right-side Live Preview
        4. Selects signatory (e.g. Vivekanand Singh)
        5. Clicks 'Send to Employee' and captures toast
        6. Clicks Back button to return to table for next document
        """
        if letters is None:
            letters = ["Relieving Letter", "Full & Final Settlement", "Experience Letter"]

        logger.info("=" * 60)
        logger.info(f"STARTING HR DISPATCH OF RELEASED LETTERS FOR: '{employee_name}' | Letters: {letters}")
        logger.info("=" * 60)

        dispatches = {}
        sync_verifications = {}
        all_success = True

        for letter in letters:
            logger.info(f"[HR DISPATCH LETTER] Opening '{letter}' for '{employee_name}'...")
            opened = self.res_page.open_released_employee_letter(employee_name, letter_type=letter)
            if not opened:
                logger.error(f"Failed to open '{letter}' preview for '{employee_name}'")
                dispatches[letter] = "Failed to open preview"
                all_success = False
                continue

            # Check if custom content should be edited for this letter
            custom_text = None
            if custom_content_map and letter in custom_content_map:
                custom_text = custom_content_map[letter]
            elif verify_sync and letter in ["Relieving Letter", "Experience Letter"]:
                # Default validation phrase for Relieving / Experience letters
                custom_text = f"[Verified Live Preview Note for {employee_name}]"

            if custom_text:
                logger.info(f"[HR LETTER SYNC] Editing left-side editor for '{letter}' with: '{custom_text}'")
                self.res_page.edit_letter_content(custom_text, append=True)

                if verify_sync:
                    is_synced = self.res_page.verify_letter_content_sync(custom_text)
                    sync_verifications[letter] = is_synced
                    if not is_synced:
                        logger.warning(f"[HR LETTER SYNC] Live preview did NOT sync text for '{letter}'")
                        all_success = False
                    else:
                        logger.info(f"[HR LETTER SYNC] Live preview successfully synchronized for '{letter}'!")

            toast = self.res_page.send_letter_to_employee(signatory_index=signatory_index)
            dispatches[letter] = toast or "Sent"
            logger.info(f"[HR DISPATCH LETTER] '{letter}' dispatched. Toast: '{toast}'")

            # Return to /released-employee table for next letter
            self.res_page.click_letter_back_button()

        return {
            "success": all_success,
            "dispatches": dispatches,
            "sync_verifications": sync_verifications
        }

    def process_withdrawal_workflow(self, employee_name: str, approve: bool = True) -> Dict[str, Union[bool, str]]:
        """
        Executes HR Process Withdrawal Workflow:
        1. Navigates to Offboarding -> Resignation Approval
        2. Searches employee_name in table
        3. Identifies and executes Withdrawal action (Approve/Reject) via Actions menu or Details modal
        4. Verifies confirmation dialog and returns result dict with toast and final status
        """
        action_str = "APPROVE" if approve else "REJECT"
        logger.info("=" * 60)
        logger.info(f"STARTING HR {action_str} WITHDRAWAL WORKFLOW FOR: '{employee_name}'")
        logger.info("=" * 60)

        result = self.res_page.process_hr_withdrawal_request(employee_name=employee_name, approve=approve)
        logger.info(f"HR {action_str} Withdrawal Result for '{employee_name}': {result}")
        return result

    # ══════════════════════════════════════════════════════════════════════════
    # OFFBOARDING EXIT LIFECYCLE WORKFLOWS (Points 2.1 – 2.7)
    # ══════════════════════════════════════════════════════════════════════════

    def verify_direct_release_removed_workflow(self, employee_name: str) -> Dict[str, Union[bool, list]]:
        """
        Point 2.1 – TC 1.1: Verifies that the direct 'Release' action is NOT present
        in the Employee Profile action menu; only Inactive/Terminated/Abscond are available.
        """
        logger.info(f"STARTING DIRECT RELEASE REMOVED VERIFICATION FOR: '{employee_name}'")
        from core.config import settings
        self.page.goto(f"{settings.BASE_URL}/employee", wait_until="domcontentloaded")
        self.page.wait_for_timeout(1500)

        search = self.page.locator("input[placeholder*='Search' i]").first
        if search.is_visible(timeout=3000):
            search.fill(employee_name)
            search.press("Enter")
            self.page.wait_for_timeout(1000)

        row = self.page.locator(f"tr:has-text('{employee_name}')").first
        row.wait_for(state="visible", timeout=8000)

        action_btn = row.locator("td:last-child button, button[aria-label*='action' i], button[aria-label*='menu' i]").first
        if not action_btn.is_visible(timeout=3000):
            action_btn = row.locator("button").last
        action_btn.click()
        self.page.wait_for_timeout(600)

        menu_items = [m.strip() for m in self.page.locator("[role='menuitem'], .chakra-menu__menuitem").all_inner_texts() if m.strip()]
        logger.info(f"Employee Profile action menu items for '{employee_name}': {menu_items}")

        has_direct_release = any("release" in m.lower() and "fnf" not in m.lower() for m in menu_items)
        try:
            self.page.keyboard.press("Escape")
        except Exception:
            pass

        return {"has_direct_release": has_direct_release, "menu_items": menu_items}

    def verify_active_resignation_redirect_workflow(self, employee_name: str) -> Dict[str, Union[bool, str]]:
        """
        Point 2.1 – TC 1.2: Attempts to deactivate an employee who already has an active
        resignation. Expects a warning/redirect to the Resignation module.
        """
        logger.info(f"STARTING ACTIVE RESIGNATION REDIRECT VERIFICATION FOR: '{employee_name}'")
        from core.config import settings
        self.page.goto(f"{settings.BASE_URL}/employee", wait_until="domcontentloaded")
        self.page.wait_for_timeout(1500)

        search = self.page.locator("input[placeholder*='Search' i]").first
        if search.is_visible(timeout=3000):
            search.fill(employee_name)
            search.press("Enter")
            self.page.wait_for_timeout(1000)

        row = self.page.locator(f"tr:has-text('{employee_name}')").first
        row.wait_for(state="visible", timeout=8000)

        action_btn = row.locator("td:last-child button").first
        action_btn.click()
        self.page.wait_for_timeout(600)

        deactivate_item = self.page.locator(
            "[role='menuitem']:has-text('Deactivate'), [role='menuitem']:has-text('Inactive'), "
            "[role='menuitem']:has-text('Terminate'), button:has-text('Deactivate')"
        ).first
        warning_shown = False
        redirect_url = ""

        if deactivate_item.is_visible(timeout=2000):
            deactivate_item.click()
            self.page.wait_for_timeout(1500)
            warning_loc = self.page.locator(
                ":has-text('active resignation'), :has-text('resignation exists'), "
                ":has-text('resignation in progress'), [role='alertdialog'], [role='dialog']"
            ).first
            warning_shown = warning_loc.is_visible(timeout=4000)
            redirect_url = self.page.url
        else:
            try:
                self.page.keyboard.press("Escape")
            except Exception:
                pass

        logger.info(f"Active resignation redirect check -> Warning shown: {warning_shown} | URL: {redirect_url}")
        return {"warning_shown": warning_shown, "redirect_url": redirect_url}

    def execute_non_resignation_deactivation_workflow(
        self,
        employee_name: str,
        deactivation_type: str = "Terminated",
        lwd: str = None,
        exit_reason: str = "Policy Violation",
        remarks: str = "Non-resignation exit processed by HR"
    ) -> Dict[str, Union[bool, str]]:
        """
        Point 2.1 – TC 1.3: Deactivates an employee (no active resignation) via
        Terminated or Abscond. Verifies LWD, Exit Reason, and Remarks are required.
        Uses POST Resignation/MarkAbsconded or employee deactivation endpoint.
        """
        from datetime import datetime
        from core.config import settings
        logger.info(f"STARTING NON-RESIGNATION DEACTIVATION ({deactivation_type}) FOR: '{employee_name}'")

        if not lwd:
            lwd = datetime.now().strftime("%Y-%m-%d")

        self.page.goto(f"{settings.BASE_URL}/employee", wait_until="domcontentloaded")
        self.page.wait_for_timeout(1500)

        search = self.page.locator("input[placeholder*='Search' i]").first
        if search.is_visible(timeout=3000):
            search.fill(employee_name)
            search.press("Enter")
            self.page.wait_for_timeout(1000)

        row = self.page.locator(f"tr:has-text('{employee_name}')").first
        row.wait_for(state="visible", timeout=8000)

        action_btn = row.locator("td:last-child button").first
        action_btn.click()
        self.page.wait_for_timeout(600)

        target_item = self.page.locator(
            f"[role='menuitem']:has-text('{deactivation_type}'), button:has-text('{deactivation_type}')"
        ).first
        if not target_item.is_visible(timeout=2000):
            target_item = self.page.locator(
                "[role='menuitem']:has-text('Inactive'), [role='menuitem']:has-text('Terminate'), "
                "[role='menuitem']:has-text('Abscond')"
            ).first

        if not target_item.is_visible(timeout=2000):
            try:
                self.page.keyboard.press("Escape")
            except Exception:
                pass
            return {"success": False, "toast": "", "form_opened": False}

        target_item.click()
        self.page.wait_for_timeout(1000)

        modal = self.page.locator("[role='dialog'], section.chakra-modal__content").first
        form_opened = modal.is_visible(timeout=5000)

        # Try submitting blank to verify required field validation
        submit_btn = modal.locator("button:has-text('Save'), button:has-text('Submit'), button:has-text('Confirm')").first
        if submit_btn.is_visible(timeout=2000):
            submit_btn.click()
            self.page.wait_for_timeout(800)

        validation_errors = self.res_page.get_form_validation_errors()
        logger.info(f"Blank form validation errors: {validation_errors}")

        # Now fill required fields
        lwd_input = modal.locator("input[type='date'], input[placeholder*='Last Working' i]").first
        if lwd_input.is_visible(timeout=2000):
            lwd_input.fill(lwd)

        reason_select = modal.locator("select, [role='combobox']").first
        if reason_select.is_visible(timeout=2000):
            try:
                reason_select.select_option(label=exit_reason)
            except Exception:
                reason_select.select_option(index=1)

        remarks_area = modal.locator("textarea").first
        if remarks_area.is_visible(timeout=2000):
            remarks_area.fill(remarks)

        if submit_btn.is_visible(timeout=2000):
            submit_btn.click()

        toast = self.res_page.wait_for_toast(timeout=8000)
        logger.info(f"Non-resignation deactivation toast: '{toast}'")
        return {
            "success": bool(toast and "error" not in toast.lower()),
            "toast": toast,
            "form_opened": form_opened,
            "validation_errors": validation_errors
        }

    def execute_exit_interview_workflow(
        self,
        employee_name: str,
        actual_reason_category: str = "Low salary or compensation",
        remarks: str = "Actual exit reason captured by HR during exit interview"
    ) -> Dict[str, Union[bool, str]]:
        """
        Point 2.2 – TC 4.1: HR records the actual exit reason via PUT Resignation/ExitInterview.
        Navigates to Resignation Approval -> opens Exit Interview for employee.
        """
        logger.info(f"STARTING EXIT INTERVIEW WORKFLOW FOR: '{employee_name}'")
        self.res_page.navigate_to_hr_resignation_approval()
        self.res_page.search_employee_in_hr_table(employee_name)

        row = self.page.locator(f"tr:has-text('{employee_name}')").first
        if not row.is_visible(timeout=5000):
            return {"success": False, "toast": "", "modal_opened": False}

        # Guard: Exit Interview only available on Approved resignations
        status = self.res_page.get_hr_table_employee_status(employee_name)
        if not status or status.lower() in ("released", "absconded", ""):
            logger.warning(f"Exit Interview skipped — status '{status}' not eligible for '{employee_name}'")
            return {"success": False, "toast": "", "modal_opened": False}

        actions_btn = row.locator("td:last-child button").first
        actions_btn.click()
        self.page.wait_for_timeout(500)

        exit_item = self.page.locator(
            "[role='menuitem']:has-text('Exit Interview'), button:has-text('Exit Interview')"
        ).first
        if not exit_item.is_visible(timeout=2000):
            try:
                self.page.keyboard.press("Escape")
            except Exception:
                pass
            return {"success": False, "toast": "", "modal_opened": False}

        exit_item.click()
        self.page.wait_for_timeout(800)

        modal = self.page.locator("[role='dialog'], section.chakra-modal__content").first
        modal_opened = modal.is_visible(timeout=5000)
        if not modal_opened:
            return {"success": False, "toast": "", "modal_opened": False}

        reason_select = modal.locator("select, [role='combobox']").first
        if reason_select.is_visible(timeout=2000):
            try:
                reason_select.select_option(label=actual_reason_category)
            except Exception:
                reason_select.select_option(index=1)

        remarks_area = modal.locator("textarea").first
        if remarks_area.is_visible(timeout=2000):
            remarks_area.fill(remarks)

        submit_btn = modal.locator("button:has-text('Save'), button:has-text('Submit')").first
        if not submit_btn.is_visible(timeout=2000):
            return {"success": False, "toast": "", "modal_opened": modal_opened}
        submit_btn.click()

        toast = self.res_page.wait_for_toast(timeout=5000)
        logger.info(f"Exit Interview submission toast: '{toast}'")
        return {"success": bool(toast and "error" not in toast.lower()), "toast": toast, "modal_opened": modal_opened}

    def execute_modify_notice_period_workflow(
        self,
        employee_name: str,
        revised_notice_days: int = 3,
        remarks: str = "Early release approved by management"
    ) -> Dict[str, Union[bool, str]]:
        """
        Point 2.4 – TC 3.1: HR modifies notice period (e.g. 15 → 3 days) on an approved
        resignation via Resignation Approval -> Modify Notice Period action.
        """
        logger.info(f"STARTING MODIFY NOTICE PERIOD WORKFLOW FOR: '{employee_name}' -> {revised_notice_days} days")
        self.res_page.navigate_to_hr_resignation_approval()
        self.res_page.search_employee_in_hr_table(employee_name)

        row = self.page.locator(f"tr:has-text('{employee_name}')").first
        if not row.is_visible(timeout=5000):
            return {"success": False, "toast": "", "modal_opened": False}

        actions_btn = row.locator("td:last-child button").first
        actions_btn.click()
        self.page.wait_for_timeout(500)

        modify_item = self.page.locator(
            "[role='menuitem']:has-text('Modify Notice Period'), [role='menuitem']:has-text('Modify Notice'), "
            "button:has-text('Modify Notice Period')"
        ).first
        if not modify_item.is_visible(timeout=2000):
            try:
                self.page.keyboard.press("Escape")
            except Exception:
                pass
            return {"success": False, "toast": "", "modal_opened": False}

        modify_item.click()
        self.page.wait_for_timeout(800)

        modal = self.page.locator("[role='dialog'], section.chakra-modal__content").first
        modal_opened = modal.is_visible(timeout=5000)
        if not modal_opened:
            return {"success": False, "toast": "", "modal_opened": False}

        notice_input = modal.locator("input[type='number'], input[placeholder*='notice' i], input[placeholder*='days' i]").first
        if notice_input.is_visible(timeout=2000):
            notice_input.triple_click()
            notice_input.fill(str(revised_notice_days))

        remarks_area = modal.locator("textarea").first
        if remarks_area.is_visible(timeout=2000):
            remarks_area.fill(remarks)

        save_btn = modal.locator("button:has-text('Save'), button:has-text('Update'), button:has-text('Submit')").first
        if not save_btn.is_visible(timeout=2000):
            return {"success": False, "toast": "", "modal_opened": modal_opened}
        save_btn.click()

        toast = self.res_page.wait_for_toast(timeout=5000)
        logger.info(f"Modify Notice Period toast: '{toast}'")
        return {"success": bool(toast and "error" not in toast.lower()), "toast": toast, "modal_opened": modal_opened}

    def execute_sync_clearance_tasks_workflow(self, employee_name: str) -> Dict[str, Union[bool, str]]:
        """
        Point 2.6 – TC 5.2: Clicks 'Sync Clearance Tasks' for an employee showing 0/0 tasks
        on /resignation-approval. Verifies tasks generate from department mapping.
        """
        logger.info(f"STARTING SYNC CLEARANCE TASKS WORKFLOW FOR: '{employee_name}'")
        self.res_page.navigate_to_hr_resignation_approval()
        self.res_page.search_employee_in_hr_table(employee_name)

        row = self.page.locator(f"tr:has-text('{employee_name}')").first
        if not row.is_visible(timeout=5000):
            return {"success": False, "toast": "", "sync_available": False}

        actions_btn = row.locator("td:last-child button").first
        actions_btn.click()
        self.page.wait_for_timeout(500)

        sync_item = self.page.locator(
            "[role='menuitem']:has-text('Sync Clearance Tasks'), [role='menuitem']:has-text('Sync Tasks'), "
            "button:has-text('Sync Clearance')"
        ).first
        if not sync_item.is_visible(timeout=2000):
            try:
                self.page.keyboard.press("Escape")
            except Exception:
                pass
            return {"success": False, "toast": "", "sync_available": False}

        sync_item.click()
        self.page.wait_for_timeout(500)

        confirm_btn = self.page.locator(
            "[role='alertdialog'] button:has-text('Confirm'), [role='alertdialog'] button:has-text('Yes'), "
            "button:has-text('Sync')"
        ).first
        if confirm_btn.is_visible(timeout=2000):
            confirm_btn.click()

        toast = self.res_page.wait_for_toast(timeout=5000)
        logger.info(f"Sync Clearance Tasks toast: '{toast}'")
        return {"success": bool(toast and "error" not in toast.lower()), "toast": toast, "sync_available": True}

    def verify_manual_release_blocked_with_pending_tasks_workflow(self, employee_name: str) -> Dict[str, Union[bool, str]]:
        """
        Point 2.6 – TC 5.5 / Point 2.5 – TC 6.1: Attempts Manual Release while clearance
        tasks are still pending. Expects the system to block the release.
        """
        logger.info(f"STARTING MANUAL RELEASE BLOCKED VERIFICATION FOR: '{employee_name}'")
        self.res_page.navigate_to_hr_resignation_approval()
        self.res_page.search_employee_in_hr_table(employee_name)

        row = self.page.locator(f"tr:has-text('{employee_name}')").first
        if not row.is_visible(timeout=5000):
            return {"release_available": False, "blocked": False, "toast": ""}

        actions_btn = row.locator("td:last-child button").first
        actions_btn.click()
        self.page.wait_for_timeout(500)

        release_item = self.page.locator(
            "[role='menuitem']:has-text('Manual Release'), [role='menuitem']:has-text('Release Employee'), "
            "button:has-text('Manual Release')"
        ).first

        release_available = release_item.is_visible(timeout=2000)
        blocked_toast = ""
        block_modal_shown = False

        if release_available:
            release_item.click()
            self.page.wait_for_timeout(800)
            block_modal = self.page.locator(
                ":has-text('pending tasks'), :has-text('clearance pending'), "
                ":has-text('tasks not completed'), [role='alertdialog']"
            ).first
            block_modal_shown = block_modal.is_visible(timeout=3000)
            blocked_toast = self.res_page.wait_for_toast(timeout=3000)
            try:
                self.page.keyboard.press("Escape")
            except Exception:
                pass
        else:
            try:
                self.page.keyboard.press("Escape")
            except Exception:
                pass

        logger.info(f"Manual release blocked check -> Available: {release_available} | Blocked: {block_modal_shown} | Toast: '{blocked_toast}'")
        return {
            "release_available": release_available,
            "blocked": block_modal_shown or ("pending" in blocked_toast.lower() if blocked_toast else False),
            "toast": blocked_toast
        }

    def execute_mark_absconded_workflow(
        self,
        employee_name: str,
        lwd: str = None,
        remarks: str = "Employee absconded during notice period"
    ) -> Dict[str, Union[bool, str]]:
        """
        Point 2.7 – TC 7.1: Marks an active resignation as Absconded via
        POST Resignation/MarkAbsconded from Resignation Approval actions menu.
        """
        from datetime import datetime
        if not lwd:
            lwd = datetime.now().strftime("%Y-%m-%d")

        logger.info(f"STARTING MARK ABSCONDED WORKFLOW FOR: '{employee_name}' | LWD: {lwd}")
        self.res_page.navigate_to_hr_resignation_approval()
        self.res_page.search_employee_in_hr_table(employee_name)

        row = self.page.locator(f"tr:has-text('{employee_name}')").first
        row.wait_for(state="visible", timeout=8000)

        actions_btn = row.locator("td:last-child button").first
        actions_btn.click()
        self.page.wait_for_timeout(500)

        abscond_item = self.page.locator(
            "[role='menuitem']:has-text('Mark Absconded'), [role='menuitem']:has-text('Abscond'), "
            "button:has-text('Mark Absconded')"
        ).first
        if not abscond_item.is_visible(timeout=3000):
            try:
                self.page.keyboard.press("Escape")
            except Exception:
                pass
            return {"success": False, "toast": "", "modal_opened": False}

        abscond_item.click()
        self.page.wait_for_timeout(800)

        modal = self.page.locator("[role='dialog'], section.chakra-modal__content").first
        modal_opened = modal.is_visible(timeout=5000)
        if not modal_opened:
            return {"success": False, "toast": "", "modal_opened": False}

        lwd_input = modal.locator("input[type='date']").first
        if lwd_input.is_visible(timeout=2000):
            lwd_input.fill(lwd)

        remarks_area = modal.locator("textarea").first
        if remarks_area.is_visible(timeout=2000):
            remarks_area.fill(remarks)

        submit_btn = modal.locator("button:has-text('Submit'), button:has-text('Confirm'), button:has-text('Mark')").first
        if not submit_btn.is_visible(timeout=2000):
            return {"success": False, "toast": "", "modal_opened": modal_opened}
        submit_btn.click()

        toast = self.res_page.wait_for_toast(timeout=5000)
        logger.info(f"Mark Absconded toast: '{toast}'")
        return {"success": bool(toast and "error" not in toast.lower()), "toast": toast, "modal_opened": modal_opened}

    def open_review_withdrawal_modal_workflow(self, employee_name: str) -> bool:
        """
        Navigates to /resignation-approval and opens the 'Review Withdrawal Request' modal for employee.
        """
        logger.info(f"HR Workflow: Opening 'Review Withdrawal Request' modal for '{employee_name}'")
        return self.res_page.open_hr_review_withdrawal_modal(employee_name)

    def get_hr_available_actions_workflow(self, employee_name: str) -> list:
        """
        Reads all available action options in the HR Resignation table row menu for an employee.
        """
        logger.info(f"HR Workflow: Reading available action menu items for '{employee_name}'")
        return self.res_page.get_hr_table_row_actions(employee_name)

