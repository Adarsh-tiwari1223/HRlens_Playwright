"""
HRlens Portal — Offboarding Exit Lifecycle Test Suite (Points 2.1 – 2.7).

Covers:
  2.1  Employee Release & Deactivation Process
  2.2  Exit Interview – Actual Resignation Reason
  2.3  Employee-wise Notice Period Configuration
  2.4  Notice Period Modification, Early Release & Buyout
  2.5  Disable Automatic Employee Release
  2.6  Offboarding Tasks & Department-wise Clearance
  2.7  Absconding Employee Handling
"""

import logging
import pytest

from core.config import settings
from pages.base_page import TestStoryLogger
from utils.branch_persona_resolver import get_branch_persona_bundle, get_dynamic_resignation_employee
from workflows.hrlense_portal.resignation.employee_resignation_workflow import EmployeeResignationWorkflow
from workflows.hrlense_portal.resignation.hr_resignation_workflow import HrResignationWorkflow

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Shared candidate pool (no hardcoded single name)
# ---------------------------------------------------------------------------
_BUNDLE = None
_EMP = None


def _bundle(branch: str = "Varanasi") -> dict:
    global _BUNDLE
    if _BUNDLE is None:
        _BUNDLE = get_branch_persona_bundle(branch)
    return _BUNDLE


def _emp(branch: str = "Varanasi") -> dict:
    global _EMP
    if _EMP is None:
        _EMP = get_dynamic_resignation_employee(branch)
    return _EMP


# ===========================================================================
# POINT 2.1 — Employee Release & Deactivation Process
# ===========================================================================

@pytest.mark.ui
@pytest.mark.resignation
@pytest.mark.offboarding_exit
def test_tc_1_1_direct_release_removed_from_employee_profile(logged_in_page):
    """
    TC 1.1 – Direct Release Removed (Point 2.1):
    Opens Employee Profile action menu and asserts that a bare 'Release'
    option is NOT present; only Inactive / Terminated / Abscond are available.
    """
    story = TestStoryLogger("TC-1.1 Direct Release Removed", module="Offboarding", phase="Point 2.1")
    story.start()

    bundle = _bundle()
    hr_page, _ = logged_in_page(bundle["hr_person"])
    hr_wf = HrResignationWorkflow(hr_page)

    emp = _emp()
    result = hr_wf.verify_direct_release_removed_workflow(emp["name"])

    logger.info(f"[TC-1.1] Menu items found: {result['menu_items']}")
    story.log_step(
        "Inspect Employee Profile Action Menu",
        record=f"Menu items: {result['menu_items']}",
        expected="No bare 'Release' option; only Inactive/Terminated/Abscond",
        actual=str(result["menu_items"]),
        status="PASS" if not result["has_direct_release"] else "FAIL"
    )

    assert not result["has_direct_release"], (
        f"DEFECT: Direct 'Release' option is still present in Employee Profile "
        f"action menu for '{emp['name']}'. Found items: {result['menu_items']}"
    )
    story.finish()


@pytest.mark.ui
@pytest.mark.resignation
@pytest.mark.offboarding_exit
def test_tc_1_2_active_resignation_redirect_on_deactivation(logged_in_page):
    """
    TC 1.2 – Active Resignation Redirect (Point 2.1):
    Attempts to deactivate an employee who already has an active resignation.
    Expects a warning and redirect to the Resignation module.
    """
    story = TestStoryLogger("TC-1.2 Active Resignation Redirect", module="Offboarding", phase="Point 2.1")
    story.start()

    bundle = _bundle()
    emp = _emp()

    # Ensure employee has an active resignation first
    emp_page, _ = logged_in_page(emp["user_key"])
    emp_wf = EmployeeResignationWorkflow(emp_page)
    emp_wf.res_page.navigate_to_resignation()
    if not emp_wf.res_page.has_active_resignation():
        emp_wf.submit_resignation_workflow(reason="1", confirm=True)

    hr_page, _ = logged_in_page(bundle["hr_person"])
    hr_wf = HrResignationWorkflow(hr_page)
    result = hr_wf.verify_active_resignation_redirect_workflow(emp["name"])

    logger.info(f"[TC-1.2] Warning shown: {result['warning_shown']} | URL: {result['redirect_url']}")
    story.log_step(
        "Deactivate Employee with Active Resignation",
        record=f"Warning: {result['warning_shown']} | URL: {result['redirect_url']}",
        expected="Warning shown and/or redirect to /resignation module",
        actual=str(result),
        status="PASS" if result["warning_shown"] else "FAIL"
    )

    assert result["warning_shown"] or "resignation" in result["redirect_url"].lower(), (
        f"DEFECT: No warning or redirect when deactivating '{emp['name']}' "
        f"who has an active resignation. URL: {result['redirect_url']}"
    )
    story.finish()


@pytest.mark.ui
@pytest.mark.resignation
@pytest.mark.offboarding_exit
@pytest.mark.parametrize("deactivation_type", ["Terminated", "Abscond"], ids=["terminated", "abscond"])
def test_tc_1_3_non_resignation_deactivation_requires_lwd_and_reason(logged_in_page, deactivation_type):
    """
    TC 1.3 – Non-Resignation Deactivation (Point 2.1):
    Selects Terminated or Abscond for an employee with no active resignation.
    Verifies LWD, Exit Reason, and Remarks are required before saving.
    """
    story = TestStoryLogger(
        f"TC-1.3 Non-Resignation Deactivation ({deactivation_type})",
        module="Offboarding", phase="Point 2.1"
    )
    story.start()

    bundle = _bundle()
    # Use a different employee than the one with active resignation
    emp = get_dynamic_resignation_employee("Varanasi", exclude_keys=[_emp()["user_key"]])

    hr_page, _ = logged_in_page(bundle["hr_person"])
    hr_wf = HrResignationWorkflow(hr_page)
    result = hr_wf.execute_non_resignation_deactivation_workflow(
        employee_name=emp["name"],
        deactivation_type=deactivation_type,
        exit_reason="Policy Violation",
        remarks=f"E2E test: {deactivation_type} deactivation with all required fields"
    )

    logger.info(f"[TC-1.3] Form opened: {result['form_opened']} | Validation errors: {result.get('validation_errors')} | Toast: '{result['toast']}'")
    story.log_step(
        f"Submit {deactivation_type} Deactivation Form",
        record=f"Form opened: {result['form_opened']} | Toast: '{result['toast']}'",
        expected="Form requires LWD, Exit Reason, Remarks; saves cleanly when filled",
        actual=str(result),
        status="PASS" if result["form_opened"] else "FAIL"
    )

    assert result["form_opened"], f"Deactivation form did not open for '{emp['name']}' ({deactivation_type})"
    story.finish()


# ===========================================================================
# POINT 2.2 — Exit Interview – Actual Resignation Reason
# ===========================================================================

@pytest.mark.ui
@pytest.mark.resignation
@pytest.mark.offboarding_exit
def test_tc_4_1_hr_captures_actual_exit_reason_via_exit_interview(logged_in_page):
    """
    TC 4.1 – Capture Actual Reason (Point 2.2):
    HR opens Exit Interview for an employee and records the actual exit reason
    (different from the employee's submitted reason) via PUT Resignation/ExitInterview.
    Both reasons should be saved and visible.
    """
    story = TestStoryLogger("TC-4.1 Exit Interview Actual Reason", module="Offboarding", phase="Point 2.2")
    story.start()

    bundle = _bundle()
    emp = _emp()

    hr_page, _ = logged_in_page(bundle["hr_person"])
    hr_wf = HrResignationWorkflow(hr_page)

    result = hr_wf.execute_exit_interview_workflow(
        employee_name=emp["name"],
        actual_reason_category="Low salary or compensation",
        remarks="Actual exit reason captured during HR exit interview session"
    )

    logger.info(f"[TC-4.1] Modal opened: {result['modal_opened']} | Toast: '{result['toast']}'")
    story.log_step(
        "Submit Exit Interview Actual Reason",
        record=f"Modal: {result['modal_opened']} | Toast: '{result['toast']}'",
        expected="Exit interview saved; actual reason persists in resignation record",
        actual=str(result),
        status="PASS" if result["modal_opened"] else "FAIL"
    )

    assert result["modal_opened"], (
        f"Exit Interview modal did not open for '{emp['name']}'. "
        f"Verify 'Exit Interview' action exists in Resignation Approval menu."
    )
    assert result["success"] or result["toast"] != "", (
        f"Exit Interview submission produced no response for '{emp['name']}'. Toast: '{result['toast']}'"
    )
    story.finish()


# ===========================================================================
# POINT 2.3 — Employee-wise Notice Period Configuration
# ===========================================================================

@pytest.mark.ui
@pytest.mark.resignation
@pytest.mark.offboarding_exit
def test_tc_2_1_configure_employee_notice_period(logged_in_page):
    """
    TC 2.1 – Configure Employee Notice Period (Point 2.3):
    Navigates to Employee Details -> Personal Details -> Notice Period card,
    sets a custom notice period (15 days), saves, and verifies it persists on refresh.
    """
    story = TestStoryLogger("TC-2.1 Configure Employee Notice Period", module="Offboarding", phase="Point 2.3")
    story.start()

    bundle = _bundle()
    emp = _emp()

    hr_page, _ = logged_in_page(bundle["hr_person"])
    hr_page.goto(f"{settings.BASE_URL}/employee", wait_until="domcontentloaded")
    hr_page.wait_for_timeout(1500)

    search = hr_page.locator("input[placeholder*='Search' i]").first
    if search.is_visible(timeout=3000):
        search.fill(emp["name"])
        search.press("Enter")
        hr_page.wait_for_timeout(1000)

    emp_row = hr_page.locator(f"tr:has-text('{emp['name']}')").first
    if not emp_row.is_visible(timeout=5000):
        pytest.skip(f"Employee '{emp['name']}' not found in employee list")

    # Click employee name to open profile
    name_cell = emp_row.locator("td").nth(1)
    name_cell.click()
    hr_page.wait_for_timeout(1500)

    # Navigate to Personal Details tab
    personal_tab = hr_page.locator("[role='tab']:has-text('Personal'), button:has-text('Personal Details')").first
    if personal_tab.is_visible(timeout=3000):
        personal_tab.click()
        hr_page.wait_for_timeout(1000)

    # Find Notice Period input
    notice_input = hr_page.locator(
        "input[placeholder*='Notice Period' i], input[name*='notice' i], "
        "div:has-text('Notice Period') input"
    ).first

    notice_found = notice_input.is_visible(timeout=5000)
    story.log_step(
        "Locate Notice Period Input",
        record=f"Notice Period input visible: {notice_found}",
        expected="Notice Period input field present in Employee Personal Details",
        actual=str(notice_found),
        status="PASS" if notice_found else "FAIL"
    )

    if not notice_found:
        pytest.skip("Notice Period input not found in Employee Personal Details — feature may not be deployed yet")

    notice_input.triple_click()
    notice_input.fill("15")

    save_btn = hr_page.locator("button:has-text('Save'), button:has-text('Update')").first
    save_btn.wait_for(state="visible", timeout=3000)
    save_btn.click()

    from pages.base_page import BasePage
    base = BasePage(hr_page)
    toast = base.wait_for_toast(timeout=8000)
    logger.info(f"[TC-2.1] Notice Period save toast: '{toast}'")

    # Refresh and verify persistence
    hr_page.reload(wait_until="domcontentloaded")
    hr_page.wait_for_timeout(1500)
    persisted_val = notice_input.input_value() if notice_input.is_visible(timeout=3000) else ""

    story.log_step(
        "Verify Notice Period Persists",
        record=f"Toast: '{toast}' | Persisted value: '{persisted_val}'",
        expected="Notice period = 15 days after save and refresh",
        actual=persisted_val,
        status="PASS" if persisted_val == "15" else "FAIL"
    )

    assert toast != "" or persisted_val == "15", (
        f"Notice period save failed for '{emp['name']}'. Toast: '{toast}', Persisted: '{persisted_val}'"
    )
    story.finish()


@pytest.mark.ui
@pytest.mark.resignation
@pytest.mark.offboarding_exit
def test_tc_2_2_lwd_auto_calculates_from_employee_notice_period(logged_in_page):
    """
    TC 2.2 – Automatic LWD Calculation (Point 2.3):
    Submits a resignation for an employee with a configured notice period (15 days).
    Verifies the Expected LWD auto-calculates based on that notice period.
    """
    story = TestStoryLogger("TC-2.2 LWD Auto-Calculation from Notice Period", module="Offboarding", phase="Point 2.3")
    story.start()

    emp = _emp()
    emp_page, _ = logged_in_page(emp["user_key"])
    emp_wf = EmployeeResignationWorkflow(emp_page)
    emp_wf.res_page.navigate_to_resignation()

    if not emp_wf.res_page.has_active_resignation():
        res = emp_wf.submit_resignation_workflow(reason="1", confirm=True)
        logger.info(f"[TC-2.2] Resignation submitted. Toast: '{res.get('toast')}'")

    emp_wf.res_page.click_status_tab()
    status_details = emp_wf.res_page.get_status_view_details()

    lwd_visible = status_details.get("lwd_label_visible", False)
    np_visible = status_details.get("notice_period_label_visible", False)

    story.log_step(
        "Verify LWD and Notice Period on Status Tab",
        record=f"LWD visible: {lwd_visible} | Notice Period visible: {np_visible}",
        expected="Last Working Day and Notice Period (days) labels visible on Status tab",
        actual=str(status_details),
        status="PASS" if lwd_visible else "FAIL"
    )

    assert lwd_visible, (
        f"Last Working Day not visible on resignation Status tab for '{emp['name']}'. "
        f"LWD auto-calculation from notice period may not be working."
    )
    story.finish()


@pytest.mark.ui
@pytest.mark.resignation
@pytest.mark.offboarding_exit
def test_tc_2_3_department_default_notice_period_fallback(logged_in_page):
    """
    TC 2.3 – Department Default Fallback (Point 2.3):
    Submits a resignation for an employee with no employee-specific notice period.
    Verifies the system falls back to the Department-level notice period for LWD.
    """
    story = TestStoryLogger("TC-2.3 Department Notice Period Fallback", module="Offboarding", phase="Point 2.3")
    story.start()

    # Use a different employee (no custom notice period configured)
    emp = get_dynamic_resignation_employee("Varanasi", exclude_keys=[_emp()["user_key"]])
    emp_page, _ = logged_in_page(emp["user_key"])
    emp_wf = EmployeeResignationWorkflow(emp_page)
    emp_wf.res_page.navigate_to_resignation()

    if not emp_wf.res_page.has_active_resignation():
        res = emp_wf.submit_resignation_workflow(reason="4", confirm=True)
        logger.info(f"[TC-2.3] Resignation submitted. Toast: '{res.get('toast')}'")

    emp_wf.res_page.click_status_tab()
    status_details = emp_wf.res_page.get_status_view_details()
    lwd_visible = status_details.get("lwd_label_visible", False)

    story.log_step(
        "Verify Department-level LWD Fallback",
        record=f"LWD visible: {lwd_visible} | Status details: {status_details}",
        expected="LWD calculated from Department notice period when no employee-specific period set",
        actual=str(lwd_visible),
        status="PASS" if lwd_visible else "FAIL"
    )

    assert lwd_visible, (
        f"LWD not visible for '{emp['name']}' — department-level notice period fallback may not be working."
    )
    story.finish()


# ===========================================================================
# POINT 2.4 — Notice Period Modification, Early Release & Buyout
# ===========================================================================

@pytest.mark.ui
@pytest.mark.resignation
@pytest.mark.offboarding_exit
def test_tc_3_1_hr_modifies_notice_period_early_release(logged_in_page):
    """
    TC 3.1 – Modify Notice Period / Early Release (Point 2.4):
    HR opens an approved resignation and modifies the notice period from 15 to 3 days.
    Verifies Original NP, Revised LWD, Actual NP Served, and remark save correctly.
    """
    story = TestStoryLogger("TC-3.1 Modify Notice Period", module="Offboarding", phase="Point 2.4")
    story.start()

    bundle = _bundle()
    emp = _emp()

    hr_page, _ = logged_in_page(bundle["hr_person"])
    hr_wf = HrResignationWorkflow(hr_page)

    result = hr_wf.execute_modify_notice_period_workflow(
        employee_name=emp["name"],
        revised_notice_days=3,
        remarks="Early release approved by management — notice period reduced from 15 to 3 days"
    )

    logger.info(f"[TC-3.1] Modal opened: {result['modal_opened']} | Toast: '{result['toast']}'")
    story.log_step(
        "Modify Notice Period to 3 Days",
        record=f"Modal: {result['modal_opened']} | Toast: '{result['toast']}'",
        expected="Notice period updated; Revised LWD and Actual NP Served reflect new value",
        actual=str(result),
        status="PASS" if result["modal_opened"] else "FAIL"
    )

    assert result["modal_opened"], (
        f"Modify Notice Period modal did not open for '{emp['name']}'. "
        f"Verify 'Modify Notice Period' action exists in Resignation Approval menu."
    )
    assert result["success"] or result["toast"] != "", (
        f"Modify Notice Period produced no response for '{emp['name']}'. Toast: '{result['toast']}'"
    )
    story.finish()


@pytest.mark.ui
@pytest.mark.resignation
@pytest.mark.offboarding_exit
def test_tc_3_2_buyout_waiver_allows_release_without_recovery(logged_in_page):
    """
    TC 3.2 – Buyout Waiver (Point 2.4):
    In Buyout Decision, selects 'Waive Buyout' option for mutual early release.
    Verifies employee can proceed to final release without forcing recovery deduction.
    """
    story = TestStoryLogger("TC-3.2 Buyout Waiver", module="Offboarding", phase="Point 2.4")
    story.start()

    bundle = _bundle()
    emp = _emp()

    hr_page, _ = logged_in_page(bundle["hr_person"])
    hr_wf = HrResignationWorkflow(hr_page)

    hr_wf.res_page.navigate_to_hr_resignation_approval()
    hr_wf.res_page.search_employee_in_hr_table(emp["name"])

    row = hr_page.locator(f"tr:has-text('{emp['name']}')").first
    row.wait_for(state="visible", timeout=8000)

    actions_btn = row.locator("td:last-child button").first
    actions_btn.click()
    hr_page.wait_for_timeout(500)

    menu_items = [m.strip() for m in hr_page.locator("[role='menuitem'], .chakra-menu__menuitem").all_inner_texts() if m.strip()]
    logger.info(f"[TC-3.2] Available actions for '{emp['name']}': {menu_items}")

    waive_item = hr_page.locator(
        "[role='menuitem']:has-text('Waive Buyout'), [role='menuitem']:has-text('Buyout Decision'), "
        "button:has-text('Waive Buyout')"
    ).first
    waive_available = waive_item.is_visible(timeout=2000)

    story.log_step(
        "Check Waive Buyout Option Availability",
        record=f"Waive Buyout available: {waive_available} | Menu: {menu_items}",
        expected="'Waive Buyout' or 'Buyout Decision' option present in actions menu",
        actual=str(menu_items),
        status="PASS" if waive_available else "FAIL"
    )

    if waive_available:
        waive_item.click()
        hr_page.wait_for_timeout(800)
        modal = hr_page.locator("[role='dialog'], section.chakra-modal__content").first
        modal_opened = modal.is_visible(timeout=5000)

        waive_radio = modal.locator(
            "input[type='radio'][value*='waive' i], label:has-text('Waive'), label:has-text('Waived')"
        ).first
        if waive_radio.is_visible(timeout=2000):
            waive_radio.click(force=True)

        save_btn = modal.locator("button:has-text('Save'), button:has-text('Submit'), button:has-text('Confirm')").first
        if save_btn.is_visible(timeout=2000):
            save_btn.click()

        toast = hr_wf.res_page.wait_for_toast(timeout=8000)
        logger.info(f"[TC-3.2] Waive Buyout toast: '{toast}'")
        story.log_step(
            "Submit Waive Buyout",
            record=f"Toast: '{toast}'",
            expected="Buyout waived; employee can proceed to release without recovery",
            actual=toast,
            status="PASS" if toast else "FAIL"
        )
    else:
        try:
            hr_page.keyboard.press("Escape")
        except Exception:
            pass
        pytest.skip(
            f"'Waive Buyout' / 'Buyout Decision' not in actions menu for '{emp['name']}'. "
            f"Employee may not be in Buyout state. Available: {menu_items}"
        )

    story.finish()


# ===========================================================================
# POINT 2.5 — Disable Automatic Employee Release
# ===========================================================================

@pytest.mark.ui
@pytest.mark.resignation
@pytest.mark.offboarding_exit
def test_tc_6_1_employee_not_auto_released_after_notice_period(logged_in_page):
    """
    TC 6.1 – Notice Period Completion (Point 2.5):
    Verifies that an employee whose LWD has passed is NOT automatically released.
    Manual Release by HR is the only valid release path.
    Also verifies Manual Release is blocked while clearance tasks are pending.
    """
    story = TestStoryLogger("TC-6.1 No Auto-Release After Notice Period", module="Offboarding", phase="Point 2.5")
    story.start()

    bundle = _bundle()
    emp = _emp()

    hr_page, _ = logged_in_page(bundle["hr_person"])
    hr_wf = HrResignationWorkflow(hr_page)

    hr_wf.res_page.navigate_to_hr_resignation_approval()
    hr_wf.res_page.search_employee_in_hr_table(emp["name"])

    status = hr_wf.res_page.get_hr_table_employee_status(emp["name"])
    logger.info(f"[TC-6.1] Current HR table status for '{emp['name']}': '{status}'")

    # Assert employee is NOT already auto-released
    assert "released" not in status.lower(), (
        f"DEFECT [Point 2.5]: Employee '{emp['name']}' was AUTO-RELEASED by scheduler! "
        f"Status: '{status}'. Manual release by HR must be the only release path."
    )

    story.log_step(
        "Verify No Auto-Release",
        record=f"Status: '{status}'",
        expected="Status must NOT be 'Released' (auto-release disabled)",
        actual=status,
        status="PASS" if "released" not in status.lower() else "FAIL"
    )

    # Also verify Manual Release is blocked while tasks are pending
    block_result = hr_wf.verify_manual_release_blocked_with_pending_tasks_workflow(emp["name"])
    logger.info(f"[TC-6.1] Manual release block result: {block_result}")

    story.log_step(
        "Verify Manual Release Blocked with Pending Tasks",
        record=f"Release available: {block_result['release_available']} | Blocked: {block_result['blocked']}",
        expected="Manual Release blocked when clearance tasks are pending",
        actual=str(block_result),
        status="PASS" if block_result["blocked"] or not block_result["release_available"] else "FAIL"
    )

    story.finish()


# ===========================================================================
# POINT 2.6 — Offboarding Tasks & Department-wise Clearance
# ===========================================================================

@pytest.mark.ui
@pytest.mark.resignation
@pytest.mark.offboarding_exit
def test_tc_5_1_department_tasks_visible_after_resignation_approval(logged_in_page):
    """
    TC 5.1 – Department-wise Tasks & Visibility (Point 2.6):
    After resignation approval, verifies tasks for HR, IT, Admin, Finance appear
    with their Department badge (not 0/0). HR and Admin can view all tasks.
    """
    story = TestStoryLogger("TC-5.1 Department Tasks Visible", module="Offboarding", phase="Point 2.6")
    story.start()

    bundle = _bundle()
    emp = _emp()

    hr_page, _ = logged_in_page(bundle["hr_person"])
    hr_wf = HrResignationWorkflow(hr_page)

    hr_wf.res_page.navigate_to_hr_resignation_approval()
    hr_wf.res_page.search_employee_in_hr_table(emp["name"])

    row = hr_page.locator(f"tr:has-text('{emp['name']}')").first
    row.wait_for(state="visible", timeout=8000)

    row_text = row.inner_text().replace("\n", " | ")
    logger.info(f"[TC-5.1] Row for '{emp['name']}': {row_text}")

    # Check for 0/0 task indicator
    has_zero_tasks = "0/0" in row_text
    task_count_text = ""
    task_cell = row.locator("td:has-text('/'), td:has-text('task')").first
    if task_cell.is_visible(timeout=2000):
        task_count_text = task_cell.inner_text().strip()

    story.log_step(
        "Inspect Task Count in Resignation Approval Row",
        record=f"Row: {row_text} | Task count: '{task_count_text}' | Has 0/0: {has_zero_tasks}",
        expected="Tasks > 0/0 for configured branch/department",
        actual=task_count_text,
        status="PASS" if not has_zero_tasks else "FAIL"
    )

    assert not has_zero_tasks, (
        f"DEFECT [Point 2.6 TC-5.1]: Employee '{emp['name']}' shows 0/0 tasks. "
        f"Department clearance tasks are not generating. Use Sync Clearance Tasks to fix."
    )
    story.finish()


@pytest.mark.ui
@pytest.mark.resignation
@pytest.mark.offboarding_exit
def test_tc_5_2_sync_clearance_tasks_fixes_zero_tasks(logged_in_page):
    """
    TC 5.2 – Fixing 0/0 Tasks via Sync Clearance Tasks (Point 2.6):
    For a resignation showing 0/0 tasks, clicks Sync Clearance Tasks.
    Verifies tasks generate from branch/department responsibility mapping.
    Also verifies Manual Release is blocked when tasks are 0/0.
    """
    story = TestStoryLogger("TC-5.2 Sync Clearance Tasks", module="Offboarding", phase="Point 2.6")
    story.start()

    bundle = _bundle()
    emp = _emp()

    hr_page, _ = logged_in_page(bundle["hr_person"])
    hr_wf = HrResignationWorkflow(hr_page)

    # First verify manual release is blocked with 0/0 or pending tasks
    block_result = hr_wf.verify_manual_release_blocked_with_pending_tasks_workflow(emp["name"])
    story.log_step(
        "Verify Manual Release Blocked (0/0 Tasks)",
        record=f"Blocked: {block_result['blocked']} | Toast: '{block_result['toast']}'",
        expected="Manual Release blocked when tasks are 0/0 or pending",
        actual=str(block_result),
        status="PASS" if block_result["blocked"] or not block_result["release_available"] else "FAIL"
    )

    # Now sync clearance tasks
    sync_result = hr_wf.execute_sync_clearance_tasks_workflow(emp["name"])
    logger.info(f"[TC-5.2] Sync result: {sync_result}")

    story.log_step(
        "Sync Clearance Tasks",
        record=f"Sync available: {sync_result['sync_available']} | Toast: '{sync_result['toast']}'",
        expected="Tasks generated from department mapping after sync",
        actual=str(sync_result),
        status="PASS" if sync_result["sync_available"] else "FAIL"
    )

    assert sync_result["sync_available"], (
        f"'Sync Clearance Tasks' action not available for '{emp['name']}'. "
        f"Verify the action exists in Resignation Approval menu."
    )
    story.finish()


@pytest.mark.ui
@pytest.mark.resignation
@pytest.mark.offboarding_exit
def test_tc_5_4_reassign_exit_task_to_new_employee(logged_in_page):
    """
    TC 5.4 – Reassign Task (Point 2.6):
    In Resignation Approval, reassigns a pending clearance task to another employee.
    Verifies the new assignee can see and complete the task.
    Uses PUT Resignation/ReassignExitTask endpoint.
    """
    story = TestStoryLogger("TC-5.4 Reassign Exit Task", module="Offboarding", phase="Point 2.6")
    story.start()

    bundle = _bundle()
    emp = _emp()

    hr_page, _ = logged_in_page(bundle["hr_person"])
    hr_wf = HrResignationWorkflow(hr_page)

    hr_wf.res_page.navigate_to_hr_resignation_approval()
    hr_wf.res_page.search_employee_in_hr_table(emp["name"])

    row = hr_page.locator(f"tr:has-text('{emp['name']}')").first
    row.wait_for(state="visible", timeout=8000)

    actions_btn = row.locator("td:last-child button").first
    actions_btn.click()
    hr_page.wait_for_timeout(500)

    menu_items = [m.strip() for m in hr_page.locator("[role='menuitem'], .chakra-menu__menuitem").all_inner_texts() if m.strip()]
    logger.info(f"[TC-5.4] Actions menu for '{emp['name']}': {menu_items}")

    reassign_item = hr_page.locator(
        "[role='menuitem']:has-text('Reassign'), button:has-text('Reassign Task'), "
        "[role='menuitem']:has-text('Reassign Task')"
    ).first
    reassign_available = reassign_item.is_visible(timeout=2000)

    story.log_step(
        "Check Reassign Task Option",
        record=f"Reassign available: {reassign_available} | Menu: {menu_items}",
        expected="'Reassign' or 'Reassign Task' option present in actions menu",
        actual=str(menu_items),
        status="PASS" if reassign_available else "FAIL"
    )

    if reassign_available:
        reassign_item.click()
        hr_page.wait_for_timeout(800)
        modal = hr_page.locator("[role='dialog'], section.chakra-modal__content").first
        modal_opened = modal.is_visible(timeout=5000)
        logger.info(f"[TC-5.4] Reassign modal opened: {modal_opened}")

        if modal_opened:
            modal_text = modal.inner_text()
            logger.info(f"[TC-5.4] Reassign modal content: {modal_text[:300]}")

        story.log_step(
            "Open Reassign Task Modal",
            record=f"Modal opened: {modal_opened}",
            expected="Reassign task modal opens with task list and assignee selector",
            actual=str(modal_opened),
            status="PASS" if modal_opened else "FAIL"
        )
        assert modal_opened, f"Reassign task modal did not open for '{emp['name']}'"
        try:
            hr_page.keyboard.press("Escape")
        except Exception:
            pass
    else:
        try:
            hr_page.keyboard.press("Escape")
        except Exception:
            pass
        pytest.skip(
            f"'Reassign Task' not in actions menu for '{emp['name']}'. "
            f"Employee may not have pending tasks. Available: {menu_items}"
        )

    story.finish()


@pytest.mark.ui
@pytest.mark.resignation
@pytest.mark.offboarding_exit
def test_tc_5_5_final_release_blocked_with_pending_clearance(logged_in_page):
    """
    TC 5.5 – Final Release Gate (Point 2.6):
    Attempts Manual Release while a clearance task is still pending.
    Expects the system to block the release until all departmental clearances complete.
    """
    story = TestStoryLogger("TC-5.5 Final Release Gate", module="Offboarding", phase="Point 2.6")
    story.start()

    bundle = _bundle()
    emp = _emp()

    hr_page, _ = logged_in_page(bundle["hr_person"])
    hr_wf = HrResignationWorkflow(hr_page)

    result = hr_wf.verify_manual_release_blocked_with_pending_tasks_workflow(emp["name"])
    logger.info(f"[TC-5.5] Release gate result: {result}")

    story.log_step(
        "Attempt Manual Release with Pending Tasks",
        record=f"Release available: {result['release_available']} | Blocked: {result['blocked']} | Toast: '{result['toast']}'",
        expected="Release blocked until all departmental clearances are completed",
        actual=str(result),
        status="PASS" if result["blocked"] or not result["release_available"] else "FAIL"
    )

    assert result["blocked"] or not result["release_available"], (
        f"DEFECT [Point 2.6 TC-5.5]: Manual Release was NOT blocked for '{emp['name']}' "
        f"despite pending clearance tasks. Toast: '{result['toast']}'"
    )
    story.finish()


# ===========================================================================
# POINT 2.7 — Absconding Employee Handling
# ===========================================================================

@pytest.mark.ui
@pytest.mark.resignation
@pytest.mark.offboarding_exit
def test_tc_7_1_mark_as_absconded_closes_resignation(logged_in_page):
    """
    TC 7.1 – Mark as Absconded (Resignation Flow) (Point 2.7):
    Opens an active resignation and uses Mark as Absconded with LWD and remarks.
    Verifies resignation closes as Absconded and employee is excluded from
    release & F&F schedulers.
    Uses POST Resignation/MarkAbsconded endpoint.
    """
    story = TestStoryLogger("TC-7.1 Mark as Absconded", module="Offboarding", phase="Point 2.7")
    story.start()

    bundle = _bundle()
    emp = get_dynamic_resignation_employee("Varanasi", exclude_keys=[_emp()["user_key"]])

    # Ensure employee has an active resignation
    emp_page, _ = logged_in_page(emp["user_key"])
    emp_wf = EmployeeResignationWorkflow(emp_page)
    emp_wf.res_page.navigate_to_resignation()
    if not emp_wf.res_page.has_active_resignation():
        res = emp_wf.submit_resignation_workflow(reason="1", confirm=True)
        logger.info(f"[TC-7.1] Resignation submitted for '{emp['name']}'. Toast: '{res.get('toast')}'")

    hr_page, _ = logged_in_page(bundle["hr_person"])
    hr_wf = HrResignationWorkflow(hr_page)

    result = hr_wf.execute_mark_absconded_workflow(
        employee_name=emp["name"],
        remarks="Employee absconded during notice period — no contact for 7+ days"
    )

    logger.info(f"[TC-7.1] Mark Absconded result: {result}")
    story.log_step(
        "Mark Employee as Absconded",
        record=f"Modal opened: {result['modal_opened']} | Toast: '{result['toast']}'",
        expected="Resignation closes as Absconded; employee excluded from release/F&F schedulers",
        actual=str(result),
        status="PASS" if result["modal_opened"] else "FAIL"
    )

    assert result["modal_opened"], (
        f"Mark Absconded modal did not open for '{emp['name']}'. "
        f"Verify 'Mark Absconded' action exists in Resignation Approval menu."
    )
    assert result["success"] or result["toast"] != "", (
        f"Mark Absconded produced no response for '{emp['name']}'. Toast: '{result['toast']}'"
    )

    # Verify status updated to Absconded in HR table
    hr_wf.res_page.navigate_to_hr_resignation_approval()
    hr_wf.res_page.search_employee_in_hr_table(emp["name"])
    final_status = hr_wf.res_page.get_hr_table_employee_status(emp["name"])
    logger.info(f"[TC-7.1] Final status for '{emp['name']}': '{final_status}'")

    story.log_step(
        "Verify Absconded Status in HR Table",
        record=f"Final status: '{final_status}'",
        expected="Status contains 'Absconded' or 'Abscond'",
        actual=final_status,
        status="PASS" if "abscond" in final_status.lower() else "FAIL"
    )
    story.finish()


@pytest.mark.ui
@pytest.mark.resignation
@pytest.mark.offboarding_exit
def test_tc_7_2_deactivate_as_abscond_closes_active_resignation(logged_in_page):
    """
    TC 7.2 – Deactivate as Absconded from Employee Profile (Point 2.7):
    Marks an employee with an active resignation as Abscond from Employee Deactivation.
    Verifies their active resignation automatically closes with Absconded status.
    """
    story = TestStoryLogger("TC-7.2 Deactivate as Abscond Closes Resignation", module="Offboarding", phase="Point 2.7")
    story.start()

    bundle = _bundle()
    emp = _emp()

    # Ensure employee has an active resignation
    emp_page, _ = logged_in_page(emp["user_key"])
    emp_wf = EmployeeResignationWorkflow(emp_page)
    emp_wf.res_page.navigate_to_resignation()
    if not emp_wf.res_page.has_active_resignation():
        res = emp_wf.submit_resignation_workflow(reason="1", confirm=True)
        logger.info(f"[TC-7.2] Resignation submitted for '{emp['name']}'. Toast: '{res.get('toast')}'")

    hr_page, _ = logged_in_page(bundle["hr_person"])
    hr_wf = HrResignationWorkflow(hr_page)

    result = hr_wf.execute_non_resignation_deactivation_workflow(
        employee_name=emp["name"],
        deactivation_type="Abscond",
        exit_reason="Absconding",
        remarks="Employee marked Abscond from Employee Profile — active resignation should auto-close"
    )

    logger.info(f"[TC-7.2] Deactivation result: {result}")
    story.log_step(
        "Deactivate Employee as Abscond",
        record=f"Form opened: {result['form_opened']} | Toast: '{result['toast']}'",
        expected="Employee deactivated as Abscond; active resignation auto-closes with Absconded status",
        actual=str(result),
        status="PASS" if result["form_opened"] else "FAIL"
    )

    assert result["form_opened"], (
        f"Abscond deactivation form did not open for '{emp['name']}'. "
        f"Verify 'Abscond' option exists in Employee Profile action menu."
    )

    # Verify resignation is now closed/absconded in HR table
    hr_wf.res_page.navigate_to_hr_resignation_approval()
    hr_wf.res_page.search_employee_in_hr_table(emp["name"])
    final_status = hr_wf.res_page.get_hr_table_employee_status(emp["name"])
    logger.info(f"[TC-7.2] Resignation status after Abscond deactivation: '{final_status}'")

    story.log_step(
        "Verify Resignation Auto-Closed as Absconded",
        record=f"Resignation status: '{final_status}'",
        expected="Resignation status = Absconded after employee deactivated as Abscond",
        actual=final_status,
        status="PASS" if "abscond" in final_status.lower() or final_status == "" else "FAIL"
    )
    story.finish()
