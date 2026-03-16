async function loadAiReportPage() {
  if (!checkReviewerAuth()) return;
  initAppShell();
  await refreshCurrentUser();
  const id = new URLSearchParams(window.location.search).get('id') || localStorage.getItem('selected_application_id');
  if (!id) return;
  const data = await apiCall(ENDPOINTS.aiReport(id));
  document.getElementById('aiProbability').textContent = `${data.default_probability}%`;
  document.getElementById('aiRiskCategory').textContent = data.risk_category;
  document.getElementById('aiScore').textContent = data.cibil_style_score;
  document.getElementById('aiRate').textContent = data.suggested_interest_rate;
  document.getElementById('aiEligibleAmount').textContent = formatCurrency(data.max_eligible_amount);
  document.getElementById('aiTenure').textContent = `${data.recommended_tenure} months`;
  document.getElementById('riskFactors').innerHTML = data.risk_factors.map((x) => `<li>${sanitizeHTML(x)}</li>`).join('');
  document.getElementById('positiveFactors').innerHTML = data.positive_factors.map((x) => `<li>${sanitizeHTML(x)}</li>`).join('');
  document.getElementById('improvementSuggestions').innerHTML = data.improvement_suggestions.map((x) => `<li>${sanitizeHTML(x)}</li>`).join('');
  new Chart(document.getElementById('adminShapChart'), {
    type: 'bar',
    data: { labels: Object.keys(data.shap_values), datasets: [{ data: Object.values(data.shap_values), backgroundColor: '#1a237e' }] },
    options: { indexAxis: 'y' }
  });
}
document.addEventListener('DOMContentLoaded', loadAiReportPage);
