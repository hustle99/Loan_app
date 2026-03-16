async function loadAdminApplicationsPage() {
  if (!checkReviewerAuth()) return;
  initAppShell();
  await refreshCurrentUser();
  const items = await apiCall(ENDPOINTS.adminApplications);
  document.getElementById('adminApplicationsTableBody').innerHTML = items.map((item) => `
    <tr>
      <td>${sanitizeHTML(item.application_number)}</td>
      <td>${sanitizeHTML(item.personal_info?.full_name || item.application_number)}</td>
      <td>${sanitizeHTML(item.loan_type)}</td>
      <td>${formatCurrency(item.loan_amount_required)}</td>
      <td>${sanitizeHTML(item.ai_risk_category || 'Not Analysed')}</td>
      <td><span class="badge badge-warning">${sanitizeHTML(item.application_status)}</span></td>
      <td>${formatDate(item.created_at)}</td>
      <td><a class="btn btn-outline" href="admin-application-detail.html?id=${item.id}">Open</a></td>
    </tr>
  `).join('');
}
document.addEventListener('DOMContentLoaded', loadAdminApplicationsPage);
