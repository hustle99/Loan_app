async function loadAdminDashboard() {
  if (!checkReviewerAuth()) return;
  initAppShell();
  await refreshCurrentUser();
  const stats = await apiCall(ENDPOINTS.adminStats);
  Object.entries({
    newApplicationsToday: stats.new_applications_today,
    pendingAiReview: stats.pending_ai_review,
    pendingAdminDecision: stats.pending_admin_decision,
    pendingDocuments: stats.pending_documents,
    approvedThisMonth: stats.approved_this_month,
    rejectedThisMonth: stats.rejected_this_month,
    totalDisbursed: formatCurrency(stats.total_disbursed),
    defaultRate: `${stats.default_rate}%`
  }).forEach(([id, value]) => { const node = document.getElementById(id); if (node) node.textContent = value; });
  const monthly = await apiCall(ENDPOINTS.adminReportMonthly);
  new Chart(document.getElementById('adminMonthlyTrendChart'), { type: 'line', data: { labels: monthly.map((x) => x.label), datasets: [{ data: monthly.map((x) => x.value), borderColor: '#1a237e' }] } });
}
document.addEventListener('DOMContentLoaded', loadAdminDashboard);
