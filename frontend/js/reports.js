let reportsMonthlyChart;
let reportsRiskChart;
let incomeScatterChart;
let ageChart;
let defaultTrendChart;

async function loadReports() {
  const summary = await apiCall(ENDPOINTS.reportsSummary);
  document.getElementById('summaryTotalApplications').textContent = summary.total_applications;
  document.getElementById('summaryApprovalRate').textContent = `${summary.approval_rate}%`;
  document.getElementById('summaryDefaultRate').textContent = `${summary.default_rate}%`;
  document.getElementById('summaryAvgScore').textContent = Math.round(summary.avg_credit_score);
  renderMonthlyBar(await apiCall(ENDPOINTS.reportsMonthly));
  const riskData = await apiCall(ENDPOINTS.reportsRisk);
  renderRiskPie(riskData);
  const applications = await apiCall(ENDPOINTS.applications);
  renderIncomeScatter(applications);
  renderAgeChart(applications);
  renderDefaultTrend(applications);
}

function renderMonthlyBar(data) {
  reportsMonthlyChart?.destroy();
  reportsMonthlyChart = new Chart(document.getElementById('reportsMonthlyChart'), {
    type: 'bar',
    data: { labels: data.map((item) => item.label), datasets: [{ data: data.map((item) => item.value), backgroundColor: '#1e3a5f' }] }
  });
}

function renderRiskPie(data) {
  reportsRiskChart?.destroy();
  reportsRiskChart = new Chart(document.getElementById('reportsRiskChart'), {
    type: 'pie',
    data: { labels: data.map((item) => item.label), datasets: [{ data: data.map((item) => item.value), backgroundColor: ['#1e3a5f', '#10b981', '#f59e0b', '#ef4444'] }] }
  });
}

function renderIncomeScatter(data) {
  incomeScatterChart?.destroy();
  incomeScatterChart = new Chart(document.getElementById('incomeScatterChart'), {
    type: 'scatter',
    data: {
      datasets: [{
        label: 'Income vs Score',
        data: data.map((item) => ({ x: item.amt_income_total, y: item.credit_score })),
        backgroundColor: '#f59e0b'
      }]
    }
  });
}

function renderAgeChart(data) {
  const buckets = { '18-25': 0, '26-35': 0, '36-45': 0, '46-60': 0, '60+': 0 };
  data.forEach((item) => {
    if (item.age_years <= 25) buckets['18-25'] += 1;
    else if (item.age_years <= 35) buckets['26-35'] += 1;
    else if (item.age_years <= 45) buckets['36-45'] += 1;
    else if (item.age_years <= 60) buckets['46-60'] += 1;
    else buckets['60+'] += 1;
  });
  ageChart?.destroy();
  ageChart = new Chart(document.getElementById('ageChart'), {
    type: 'bar',
    data: { labels: Object.keys(buckets), datasets: [{ data: Object.values(buckets), backgroundColor: '#10b981' }] }
  });
}

function renderDefaultTrend(data) {
  const monthly = {};
  data.forEach((item) => {
    const label = item.created_at.slice(0, 7);
    if (!monthly[label]) monthly[label] = { total: 0, declined: 0 };
    monthly[label].total += 1;
    if (item.decision === 'DECLINED') monthly[label].declined += 1;
  });
  const labels = Object.keys(monthly).sort();
  defaultTrendChart?.destroy();
  defaultTrendChart = new Chart(document.getElementById('defaultTrendChart'), {
    type: 'line',
    data: {
      labels,
      datasets: [{
        label: 'Default Rate %',
        data: labels.map((label) => monthly[label].total ? Math.round((monthly[label].declined / monthly[label].total) * 100) : 0),
        borderColor: '#ef4444',
        backgroundColor: 'rgba(239,68,68,0.15)',
        fill: true
      }]
    }
  });
}

async function exportReportPDF() {
  const blob = await apiCall(ENDPOINTS.reportsPdf, 'GET', null, 'blob');
  downloadFile(blob, 'loan-report.pdf');
}

async function exportReportExcel() {
  const blob = await apiCall(ENDPOINTS.reportsExcel, 'GET', null, 'blob');
  downloadFile(blob, 'loan-report.xlsx');
}

function filterByDateRange() {
  loadReports();
}

document.addEventListener('DOMContentLoaded', async () => {
  if (!checkAuth()) return;
  initAppShell();
  await refreshCurrentUser();
  await loadReports();
  document.getElementById('exportReportPdfBtn')?.addEventListener('click', exportReportPDF);
  document.getElementById('exportReportExcelBtn')?.addEventListener('click', exportReportExcel);
  document.getElementById('reportFromDate')?.addEventListener('change', filterByDateRange);
  document.getElementById('reportToDate')?.addEventListener('change', filterByDateRange);
});
