async function loadAdminReportsPage() {
  if (!checkAuth(true)) return;
  initAppShell();
  await refreshCurrentUser();
  const summary = await apiCall(ENDPOINTS.adminReportSummary);
  document.getElementById('statusSummary').textContent = JSON.stringify(summary.by_status);
  document.getElementById('typeSummary').textContent = JSON.stringify(summary.by_type);
  document.getElementById('stateSummary').textContent = JSON.stringify(summary.by_state);
}
document.addEventListener('DOMContentLoaded', loadAdminReportsPage);
