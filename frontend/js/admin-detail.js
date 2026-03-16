async function loadAdminDetailPage() {
  if (!checkReviewerAuth()) return;
  initAppShell();
  await refreshCurrentUser();
  const id = new URLSearchParams(window.location.search).get('id');
  if (!id) return;
  localStorage.setItem('selected_application_id', id);
  const app = await apiCall(ENDPOINTS.adminApplicationById(id));
  document.getElementById('applicationDetailTitle').textContent = app.application_number;
  document.getElementById('applicationDetailBody').innerHTML = `
    <div class="detail-grid">
      <div class="detail-item"><strong>Application Number</strong><p>${sanitizeHTML(app.application_number)}</p></div>
      <div class="detail-item"><strong>Applicant</strong><p>${sanitizeHTML(app.personal_info?.full_name || '-')}</p></div>
      <div class="detail-item"><strong>Loan Type</strong><p>${sanitizeHTML(app.loan_type || '-')}</p></div>
      <div class="detail-item"><strong>Loan Amount</strong><p>${formatCurrency(app.loan_amount_required)}</p></div>
      <div class="detail-item"><strong>Monthly Income</strong><p>${formatCurrency(app.monthly_income)}</p></div>
      <div class="detail-item"><strong>Status</strong><p>${sanitizeHTML(app.application_status || '-')}</p></div>
      <div class="detail-item"><strong>AI Probability</strong><p>${app.ai_default_probability != null ? `${app.ai_default_probability}%` : 'Pending'}</p></div>
      <div class="detail-item"><strong>AI Risk Category</strong><p>${sanitizeHTML(app.ai_risk_category || 'Pending')}</p></div>
      <div class="detail-item"><strong>AI Recommendation</strong><p>${sanitizeHTML(app.ai_recommended_decision || 'Pending')}</p></div>
      <div class="detail-item"><strong>Suggested Rate</strong><p>${sanitizeHTML(app.ai_suggested_rate || 'Pending')}</p></div>
      <div class="detail-item"><strong>Eligible Amount</strong><p>${app.ai_max_eligible_amount ? formatCurrency(app.ai_max_eligible_amount) : 'Pending'}</p></div>
      <div class="detail-item"><strong>Recommended Tenure</strong><p>${app.ai_recommended_tenure ? `${app.ai_recommended_tenure} months` : 'Pending'}</p></div>
    </div>
    <div class="card" style="margin-top:16px;">
      <h3>Key Risk Factors</h3>
      <ul>${(app.ai_risk_factors || []).map((factor) => `<li>${sanitizeHTML(factor)}</li>`).join('') || '<li>No AI risk factors available</li>'}</ul>
      <h3>Positive Factors</h3>
      <ul>${(app.ai_positive_factors || []).map((factor) => `<li>${sanitizeHTML(factor)}</li>`).join('') || '<li>No positive factors available</li>'}</ul>
    </div>
  `;
  const aiReportLink = document.getElementById('openAiReportLink');
  if (aiReportLink) aiReportLink.href = `ai-report.html?id=${app.id}`;
}

async function decideApplication(decision) {
  const id = localStorage.getItem('selected_application_id');
  const payload = {
    decision,
    remarks: document.getElementById('adminRemarks').value,
    approved_amount: Number(document.getElementById('approvedAmountInput').value || 0),
    approved_rate: Number(document.getElementById('approvedRateInput').value || 0),
    approved_tenure: Number(document.getElementById('approvedTenureInput').value || 0),
    processing_fee: Number(document.getElementById('processingFeeInput').value || 0)
  };
  await apiCall(ENDPOINTS.adminDecide(id), 'PUT', payload);
  showToast('Decision saved', 'success');
  await loadAdminDetailPage();
}
document.addEventListener('DOMContentLoaded', () => {
  loadAdminDetailPage();
  document.getElementById('approveBtn')?.addEventListener('click', () => decideApplication('approved'));
  document.getElementById('rejectBtn')?.addEventListener('click', () => decideApplication('rejected'));
  document.getElementById('moreInfoBtn')?.addEventListener('click', () => decideApplication('more_info'));
});
