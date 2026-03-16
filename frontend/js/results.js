let shapChart;

function getGaugeColor(score) {
  if (score < 580) return '#ef4444';
  if (score < 650) return '#f97316';
  if (score < 700) return '#f59e0b';
  if (score < 750) return '#10b981';
  return '#2563eb';
}

function drawCreditGauge(score) {
  const canvas = document.getElementById('creditGauge');
  if (!canvas) return;
  const ctx = canvas.getContext('2d');
  const width = canvas.width;
  const height = canvas.height;
  const centerX = width / 2;
  const centerY = height - 10;
  const radius = Math.min(width / 2 - 20, height - 20);
  ctx.clearRect(0, 0, width, height);
  ctx.lineWidth = 18;
  ctx.lineCap = 'round';
  ctx.strokeStyle = '#e5e7eb';
  ctx.beginPath();
  ctx.arc(centerX, centerY, radius, Math.PI, 2 * Math.PI);
  ctx.stroke();
  ctx.strokeStyle = getGaugeColor(score);
  ctx.beginPath();
  ctx.arc(centerX, centerY, radius, Math.PI, Math.PI + (score - 300) / 550 * Math.PI);
  ctx.stroke();
  ctx.fillStyle = '#1f2937';
  ctx.font = '700 42px Inter';
  ctx.textAlign = 'center';
  ctx.fillText(String(score), centerX, centerY - 25);
}

function animateGauge(score) {
  let current = 300;
  const timer = setInterval(() => {
    current += Math.max(1, Math.round((score - current) / 8));
    drawCreditGauge(current);
    if (current >= score) {
      drawCreditGauge(score);
      clearInterval(timer);
    }
  }, 30);
}

function renderShapChart(values) {
  const canvas = document.getElementById('shapChart');
  if (!canvas) return;
  const labels = Object.keys(values);
  const data = Object.values(values);
  if (shapChart) shapChart.destroy();
  shapChart = new Chart(canvas, {
    type: 'bar',
    data: {
      labels,
      datasets: [{
        data,
        backgroundColor: data.map((value) => value >= 0 ? '#10b981' : '#ef4444')
      }]
    },
    options: { indexAxis: 'y' }
  });
}

function renderImprovementTips(tips) {
  const list = document.getElementById('tipsList');
  if (!list) return;
  list.innerHTML = tips.map((tip, index) => `<li><i class="fa-solid fa-circle-check"></i><div><strong>Tip ${index + 1}</strong><p class="muted">${sanitizeHTML(tip)}</p></div></li>`).join('');
}

async function recalculateWhatIf() {
  const appId = localStorage.getItem('loan_application_id');
  if (!appId) return;
  try {
    const result = await apiCall(ENDPOINTS.predictionWhatIf, 'POST', {
      application_id: Number(appId),
      amt_income_total: Number(document.getElementById('incomeSlider').value),
      amt_credit: Number(document.getElementById('loanSlider').value)
    });
    document.getElementById('whatIfPreview').textContent = `${result.credit_score} score / ${result.decision}`;
  } catch (error) {
    handleApiError(error);
  }
}

function initWhatIfSimulator() {
  const incomeSlider = document.getElementById('incomeSlider');
  const loanSlider = document.getElementById('loanSlider');
  if (!incomeSlider || !loanSlider) return;
  const sync = () => {
    document.getElementById('incomeSliderValue').textContent = formatCurrency(incomeSlider.value);
    document.getElementById('loanSliderValue').textContent = formatCurrency(loanSlider.value);
  };
  incomeSlider.addEventListener('input', sync);
  loanSlider.addEventListener('input', sync);
  document.getElementById('recalculateBtn').addEventListener('click', recalculateWhatIf);
  sync();
}

async function downloadPDFReport() {
  const result = JSON.parse(localStorage.getItem('loan_result') || '{}');
  const { jsPDF } = window.jspdf;
  const doc = new jsPDF();
  doc.setFontSize(18);
  doc.text('Loan Risk Assessment Report', 20, 20);
  doc.setFontSize(12);
  doc.text(`Decision: ${result.decision || '-'}`, 20, 40);
  doc.text(`Credit Score: ${result.credit_score || '-'}`, 20, 50);
  doc.text(`Default Probability: ${Math.round((result.default_probability || 0) * 100)}%`, 20, 60);
  doc.text(`Interest Rate: ${result.interest_rate || '-'}`, 20, 70);
  doc.text(`Risk Tier: ${result.risk_tier || '-'}`, 20, 80);
  doc.save('loan-risk-report.pdf');
}

async function loadResults() {
  if (!checkAuth()) return;
  initAppShell();
  await refreshCurrentUser();
  const result = JSON.parse(localStorage.getItem('loan_result') || 'null');
  if (!result) {
    const history = await apiCall(ENDPOINTS.predictionHistory);
    if (!history.length) {
      showToast('No result available yet.', 'error');
      return;
    }
    const latest = history[0];
    localStorage.setItem('loan_application_id', latest.id);
    localStorage.setItem('loan_result', JSON.stringify({
      default_probability: latest.default_probability,
      credit_score: latest.credit_score,
      decision: latest.decision,
      interest_rate: latest.interest_rate,
      risk_tier: latest.risk_tier,
      shap_values: latest.shap_values,
      improvement_tips: latest.improvement_tips,
      emi_estimate: latest.amt_annuity
    }));
    return loadResults();
  }
  const banner = document.getElementById('decisionBanner');
  banner.className = `decision-banner ${result.decision === 'APPROVED' ? 'decision-approved' : result.decision === 'DECLINED' ? 'decision-declined' : 'decision-review'}`;
  banner.querySelector('strong').textContent = result.decision;
  document.getElementById('defaultProbability').textContent = `${Math.round(result.default_probability * 100)}%`;
  document.getElementById('riskTier').textContent = result.risk_tier;
  document.getElementById('interestRate').textContent = result.interest_rate;
  document.getElementById('monthlyEmi').textContent = formatCurrency(result.emi_estimate);
  animateGauge(result.credit_score);
  renderShapChart(result.shap_values || {});
  renderImprovementTips(result.improvement_tips || []);
  initWhatIfSimulator();
  document.getElementById('downloadPdfBtn')?.addEventListener('click', downloadPDFReport);
}

document.addEventListener('DOMContentLoaded', loadResults);
