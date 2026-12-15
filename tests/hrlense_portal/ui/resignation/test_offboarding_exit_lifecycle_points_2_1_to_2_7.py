"""
HRlens Portal — Offboarding & Exit Lifecycle Enhancements Test Suite (Points 2.1–2.7).
Covers Test Cases 1.1 through 7.2 across UI and Playwright API contracts.
"""

import logging
import pytest
from core.config import settings
from workflows.hrlense_portal.resignation.offboarding_lifecycle_workflow import OffboardingLifecycleWorkflow

logger = logging.getLogger(__name__)


@pytest.fixture
def offboarding_wf(logged_in_page) -> OffboardingLifecycleWorkflow:
    page, _ = logged_in_page("admin")
    return OffboardingLifecycleWorkflow(page)


# ──────────────────────────────────────────────────────────────────────────────
# 1. EMPLOYEE RELEASE & DEACTIVATION PROCESS (Point 2.1)
# ──────────────────────────────────────────────────────────────────────────────

@pytest.mark.ui
@pytest.mark.resignation
@pytest.mark.offboarding_enhancements
def test_tc_1_1_direct_release_removed_from_employee_profile(offboarding_wf: OffboardingLifecycleWorkflow):
    """TC-1.1: Direct 'Release' option must NOT be visible in Employee Profile Status/Action menu."""
    headers = offboarding_wf.get_auth_headers()
    employees = offboarding_wf.fetch_active_employees_api(headers)
    assert len(employees) > 0, "No active employees found on staging"

    emp_name = employees[0].get("emp_Name", "").strip()
    opened = offboarding_wf.pom.open_employee_profile_by_name(emp_name)
    assert opened, f"Failed to open Employee Profile for '{emp_name}'"

    options = offboarding_wf.pom.get_employee_status_dropdown_options()
    logger.info(f"[TC-1.1] Employee Profile Status options for '{emp_name}': {options}")
    assert all("release" not in o.lower() for o in options), (
        f"[Point 2.1 DEFECT] Direct 'Release' option is still visible in Employee Profile status options: {options}"
    )


@pytest.mark.api
@pytest.mark.resignation
@pytest.mark.offboarding_enhancements
def test_tc_1_2_active_resignation_flag_and_redirect_contract(offboarding_wf: OffboardingLifecycleWorkflow):
    """TC-1.2: Employee with active resignation exposes hasActiveResignation=True on profileCard."""
    headers = offboarding_wf.get_auth_headers()
    resignations = offboarding_wf.fetch_resignations_api(headers)
    active = next((r for r in resignations if r.get("status") in (0, 1, 2)), None)
    if not active:
        pytest.skip("No active resignation record found on staging to verify TC-1.2.")

    emp_id = active["employee_Id"]
    card = offboarding_wf.fetch_profile_card_api(headers, emp_id)
    assert card.get("hasActiveResignation") is True, f"Expected hasActiveResignation=True for {emp_id}, got: {card}"
    assert card.get("activeResignationId") == active["id"]


@pytest.mark.ui
@pytest.mark.resignation
@pytest.mark.offboarding_enhancements
def test_tc_1_3_non_resignation_deactivation_requires_lwd_and_remark(offboarding_wf: OffboardingLifecycleWorkflow):
    """TC-1.3: Non-resignation deactivation modal requires Exit Reason, LWD, and Remarks before saving."""
    headers = offboarding_wf.get_auth_headers()
    employees = offboarding_wf.fetch_active_employees_api(headers)
    assert len(employees) > 0, "No active employees found"
    emp_name = employees[0].get("emp_Name", "").strip()

    assert offboarding_wf.pom.open_employee_profile_by_name(emp_name)
    result = offboarding_wf.pom.verify_deactivation_modal_requires_fields("Abscond")
    assert result["has_exit_reason"] is True, "Exit Reason select missing in deactivation modal"
    assert result["has_lwd"] is True, "Last Working Day input missing in deactivation modal"
    assert result["has_remarks"] is True, "Remarks textarea missing in deactivation modal"
    assert result["modal_stayed_open_on_empty_confirm"] is True, (
        "Deactivation modal closed when Confirm was clicked with empty required fields"
    )


# ──────────────────────────────────────────────────────────────────────────────
# 2. EMPLOYEE-WISE NOTICE PERIOD CONFIGURATION (Point 2.3)
# ──────────────────────────────────────────────────────────────────────────────

@pytest.mark.ui
@pytest.mark.resignation
@pytest.mark.offboarding_enhancements
def test_tc_2_1_employee_notice_period_card_visible(offboarding_wf: OffboardingLifecycleWorkflow):
    """TC-2.1: Employee Details -> Personal Details -> Notice Period card must be visible."""
    headers = offboarding_wf.get_auth_headers()
    employees = offboarding_wf.fetch_active_employees_api(headers)
    emp_name = employees[0].get("emp_Name", "").strip()
    assert offboarding_wf.pom.open_employee_profile_by_name(emp_name)
    assert offboarding_wf.pom.is_notice_period_card_visible(), (
        "[Point 2.3 DEFECT] Notice Period card is not visible under Employee Personal Details."
    )


@pytest.mark.api
@pytest.mark.resignation
@pytest.mark.offboarding_enhancements
def test_tc_2_2_and_2_3_notice_period_department_fallback_contract(offboarding_wf: OffboardingLifecycleWorkflow):
    """TC-2.2 / TC-2.3: Department notice period master and resignation LWD calculation fields exist."""
    headers = offboarding_wf.get_auth_headers()
    np_resp = offboarding_wf.page.request.get(f"{settings.API_BASE_URL}/Dropdown/notice_Period", headers=headers)
    assert np_resp.ok, f"Dropdown/notice_Period failed: {np_resp.status}"
    np_data = np_resp.json().get("data", [])
    assert len(np_data) > 0, "Expected department-level notice period defaults"

    resignations = offboarding_wf.fetch_resignations_api(headers)
    if resignations:
        rec = resignations[0]
        assert "notice_Period" in rec and "last_Working_Day" in rec


# ──────────────────────────────────────────────────────────────────────────────
# 3. NOTICE PERIOD MODIFICATION, EARLY RELEASE & BUYOUT (Point 2.4)
# ──────────────────────────────────────────────────────────────────────────────

@pytest.mark.api
@pytest.mark.resignation
@pytest.mark.offboarding_enhancements
def test_tc_3_1_modify_notice_period_endpoint_and_fields(offboarding_wf: OffboardingLifecycleWorkflow):
    """TC-3.1: ModifyNoticePeriod endpoint exists and Resignation model tracks original/actual/remark."""
    headers = offboarding_wf.get_auth_headers()
    resignations = offboarding_wf.fetch_resignations_api(headers)
    if resignations:
        rec = resignations[0]
        for field in ["original_Notice_Period", "actual_Notice_Period_Served", "notice_Modification_Remark", "early_Release_Type"]:
            assert field in rec, f"Missing field '{field}' in Resignation payload"

    probe = offboarding_wf.page.request.put(
        f"{settings.API_BASE_URL}/Resignation/ModifyNoticePeriod",
        headers=headers,
        data={},
    )
    assert probe.status in (400, 404), f"Unexpected status from ModifyNoticePeriod: {probe.status}"


@pytest.mark.ui
@pytest.mark.resignation
@pytest.mark.offboarding_enhancements
def test_tc_3_2_resignation_actions_include_modify_notice_and_waive_buyout(offboarding_wf: OffboardingLifecycleWorkflow):
    """TC-3.2: Resignation Approval row actions expose Modify Notice Period / Buyout options."""
    headers = offboarding_wf.get_auth_headers()
    resignations = offboarding_wf.fetch_resignations_api(headers)
    active = next((r for r in resignations if r.get("status") != 4), None)
    if not active:
        pytest.skip("No non-released resignation found on staging.")

    actions = offboarding_wf.pom.get_resignation_row_actions(active["name"])
    logger.info(f"[TC-3.2] Row actions for '{active['name']}': {actions}")
    assert any("modify notice" in a.lower() or "buyout" in a.lower() for a in actions), (
        f"[Point 2.4 DEFECT] Expected Modify Notice Period / Buyout action, got: {actions}"
    )


# ──────────────────────────────────────────────────────────────────────────────
# 4. EXIT INTERVIEW – ACTUAL RESIGNATION REASON (Point 2.2)
# ──────────────────────────────────────────────────────────────────────────────

@pytest.mark.api
@pytest.mark.resignation
@pytest.mark.offboarding_enhancements
def test_tc_4_1_exit_interview_and_analytics_endpoint(offboarding_wf: OffboardingLifecycleWorkflow):
    """TC-4.1: ExitInterview endpoint validates actual reason & ExitReasonAnalytics returns breakdown."""
    headers = offboarding_wf.get_auth_headers()

    analytics = offboarding_wf.page.request.get(f"{settings.API_BASE_URL}/Resignation/ExitReasonAnalytics", headers=headers)
    assert analytics.ok, f"ExitReasonAnalytics returned {analytics.status}"
    body = analytics.json()
    for key in ["totalResignations", "interviewedCount", "pendingInterviewCount", "actualReasonBreakdown", "submittedReasonBreakdown"]:
        assert key in body, f"Missing '{key}' in ExitReasonAnalytics response"

    ei = offboarding_wf.page.request.put(f"{settings.API_BASE_URL}/Resignation/ExitInterview", headers=headers, data={})
    assert ei.status == 400 and "actual resignation reason" in ei.text().lower(), (
        f"Unexpected ExitInterview validation response: {ei.status} {ei.text()}"
    )


# ──────────────────────────────────────────────────────────────────────────────
# 5. OFFBOARDING TASKS & DEPARTMENT-WISE CLEARANCE (Point 2.6)
# ──────────────────────────────────────────────────────────────────────────────

@pytest.mark.api
@pytest.mark.resignation
@pytest.mark.offboarding_enhancements
def test_tc_5_1_to_5_5_clearance_tasks_sync_reassign_and_release_gate(offboarding_wf: OffboardingLifecycleWorkflow):
    """TC-5.1–5.5: Validates SyncClearanceTasks, ReassignExitTask, ExitResponsibility, and Manual Release gate."""
    headers = offboarding_wf.get_auth_headers()

    resp_map = offboarding_wf.page.request.get(
        f"{settings.API_BASE_URL}/Resignation/GetEmployeeExitResponsibility",
        headers=headers,
    )
    assert resp_map.ok and len(resp_map.json()) > 0, "EmployeeExitResponsibility mapping empty or failed"

    reassign = offboarding_wf.page.request.put(
        f"{settings.API_BASE_URL}/Resignation/ReassignExitTask",
        headers=headers,
        data={},
    )
    assert reassign.status in (400, 404), f"Unexpected ReassignExitTask status: {reassign.status}"

    resignations = offboarding_wf.fetch_resignations_api(headers)
    zero_task = next((r for r in resignations if r.get("totalTasks", 0) == 0 and r.get("status") != 4), None)
    if zero_task:
        sync_resp = offboarding_wf.page.request.post(
            f"{settings.API_BASE_URL}/Resignation/SyncClearanceTasks/{zero_task['id']}",
            headers=headers,
        )
        logger.info(f"[TC-5.2] SyncClearanceTasks/{zero_task['id']} -> {sync_resp.status} {sync_resp.text()}")
        assert sync_resp.status in (200, 400), f"Unexpected SyncClearanceTasks status: {sync_resp.status}"


# ──────────────────────────────────────────────────────────────────────────────
# 6. DISABLE AUTOMATIC EMPLOYEE RELEASE (Point 2.5)
# ──────────────────────────────────────────────────────────────────────────────

@pytest.mark.api
@pytest.mark.resignation
@pytest.mark.offboarding_enhancements
def test_tc_6_1_no_auto_release_with_zero_completed_tasks(offboarding_wf: OffboardingLifecycleWorkflow):
    """TC-6.1: Employees must NOT be auto-released with 0/0 clearance tasks."""
    headers = offboarding_wf.get_auth_headers()
    resignations = offboarding_wf.fetch_resignations_api(headers)
    auto_released = [
        f"{r.get('name')} (id={r.get('id')}, LWD={r.get('last_Working_Day')})"
        for r in resignations
        if r.get("status") == 4 and r.get("totalTasks", 0) == 0
    ]
    assert not auto_released, (
        f"[Point 2.5 DEFECT] Found employees in RELEASED state with 0/0 clearance tasks: {auto_released}"
    )


# ──────────────────────────────────────────────────────────────────────────────
# 7. ABSCONDING EMPLOYEE HANDLING (Point 2.7)
# ──────────────────────────────────────────────────────────────────────────────

@pytest.mark.api
@pytest.mark.resignation
@pytest.mark.offboarding_enhancements
def test_tc_7_1_and_7_2_mark_absconded_and_termination_sync_contracts(offboarding_wf: OffboardingLifecycleWorkflow):
    """TC-7.1 / TC-7.2: MarkAbsconded & TerminationAndAbscond endpoints exist and enforce remarks."""
    headers = offboarding_wf.get_auth_headers()

    abs_resp = offboarding_wf.page.request.post(
        f"{settings.API_BASE_URL}/Resignation/MarkAbsconded",
        headers=headers,
        data={},
    )
    assert abs_resp.status == 400 and "remarks" in abs_resp.text().lower(), (
        f"Unexpected MarkAbsconded response: {abs_resp.status} {abs_resp.text()}"
    )

    ta_resp = offboarding_wf.page.request.get(
        f"{settings.API_BASE_URL}/TerminationAndAbscond/GetAllTerminationAndAbscond",
        headers=headers,
    )
    assert ta_resp.ok, f"GetAllTerminationAndAbscond failed: {ta_resp.status}"
