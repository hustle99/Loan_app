async function loadLoanDetailsPage() {
  if (!checkAuth()) return;
  initAppShell();
  await refreshCurrentUser();
  const id = new URLSearchParams(window.location.search).get('id') || localStorage.getItem('selected_application_id');
  if (!id) return;
  const app = await apiCall(ENDPOINTS.applicationById(id));
  document.getElementById('approvedAmount').textContent = formatCurrency(app.approved_amount || 0);
  document.getElementById('approvedRate').textContent = `${app.approved_rate || 0}%`;
  document.getElementById('approvedTenure').textContent = `${app.approved_tenure || 0} months`;
  document.getElementById('approvedEmi').textContent = formatCurrency(app.approved_emi || 0);
  document.getElementById('processingFee').textContent = formatCurrency(app.processing_fee || 0);
  document.getElementById('firstEmiDate').textContent = app.first_emi_date ? formatDate(app.first_emi_date) : '-';
  document.getElementById('outstandingBalance').textContent = formatCurrency((app.approved_amount || 0) - (app.processing_fee || 0));
}
document.addEventListener('DOMContentLoaded', loadLoanDetailsPage);
