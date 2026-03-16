let historyItems = [];
let currentPage = 1;
const perPage = 10;
let filteredItems = [];

async function loadApplications() {
  historyItems = await apiCall(ENDPOINTS.myApplications);
  filteredItems = [...historyItems];
  renderTable(filteredItems);
}

function getHistoryDecision(item) {
  if (item.admin_decision === 'approved') return 'APPROVED';
  if (item.admin_decision === 'rejected') return 'DECLINED';
  return 'REVIEW REQUIRED';
}

function getHistoryScore(item) {
  return item.cibil_score || item.ai_cibil_style_score || '-';
}

function getHistoryRisk(item) {
  return item.ai_risk_category || 'Pending';
}

function renderTable(applications) {
  const tbody = document.getElementById('historyTableBody');
  const paged = applications.slice((currentPage - 1) * perPage, currentPage * perPage);
  if (!paged.length) {
    tbody.innerHTML = '<tr><td colspan="7" class="empty-state">No applications found.</td></tr>';
    renderPagination(applications.length);
    return;
  }
  tbody.innerHTML = paged.map((item, index) => `
    <tr>
      <td>${(currentPage - 1) * perPage + index + 1}</td>
      <td>${formatDate(item.created_at)}</td>
      <td>${formatCurrency(item.loan_amount_required)}</td>
      <td>${sanitizeHTML(String(getHistoryScore(item)))}</td>
      <td>${formatDecision(getHistoryDecision(item))}</td>
      <td>${sanitizeHTML(getHistoryRisk(item))}</td>
      <td class="action-row">
        <button class="btn btn-outline" onclick="viewDetails(${item.id})">View</button>
        <button class="btn btn-danger" onclick="deleteApplication(${item.id})">Delete</button>
      </td>
    </tr>
  `).join('');
  renderPagination(applications.length);
}

function filterApplications() {
  const status = document.getElementById('statusFilter').value;
  const search = document.getElementById('searchInput').value.toLowerCase();
  const from = document.getElementById('fromDate').value;
  const to = document.getElementById('toDate').value;
  const filtered = historyItems.filter((item) => {
    const decision = getHistoryDecision(item);
    const risk = getHistoryRisk(item).toLowerCase();
    const matchesStatus = !status || decision === status;
    const matchesSearch = !search || String(item.id).includes(search) || String(item.application_number || '').toLowerCase().includes(search) || risk.includes(search);
    const itemDate = item.created_at.slice(0, 10);
    const matchesFrom = !from || itemDate >= from;
    const matchesTo = !to || itemDate <= to;
    return matchesStatus && matchesSearch && matchesFrom && matchesTo;
  });
  filteredItems = filtered;
  currentPage = 1;
  renderTable(filteredItems);
}

function searchApplications() {
  filterApplications();
}

function resetFilters() {
  document.getElementById('statusFilter').value = '';
  document.getElementById('searchInput').value = '';
  document.getElementById('fromDate').value = '';
  document.getElementById('toDate').value = '';
  currentPage = 1;
  filteredItems = [...historyItems];
  renderTable(filteredItems);
}

function renderPagination(total) {
  document.getElementById('pageIndicator').textContent = `Page ${currentPage} of ${Math.max(1, Math.ceil(total / perPage))}`;
}

function goToPage(page) {
  const totalPages = Math.max(1, Math.ceil(filteredItems.length / perPage));
  currentPage = Math.max(1, Math.min(page, totalPages));
  renderTable(filteredItems);
}

async function viewDetails(id) {
  try {
    const item = await apiCall(ENDPOINTS.applicationById(id));
    document.getElementById('detailContent').innerHTML = `
      <div class="detail-grid">
        <div class="detail-item"><strong>Application No.</strong><p>${sanitizeHTML(item.application_number)}</p></div>
        <div class="detail-item"><strong>Loan Amount</strong><p>${formatCurrency(item.loan_amount_required)}</p></div>
        <div class="detail-item"><strong>Monthly Income</strong><p>${formatCurrency(item.monthly_income)}</p></div>
        <div class="detail-item"><strong>Score</strong><p>${sanitizeHTML(String(getHistoryScore(item)))}</p></div>
        <div class="detail-item"><strong>Decision</strong><p>${sanitizeHTML(getHistoryDecision(item))}</p></div>
        <div class="detail-item"><strong>Risk Category</strong><p>${sanitizeHTML(getHistoryRisk(item))}</p></div>
        <div class="detail-item"><strong>Loan Type</strong><p>${sanitizeHTML(item.loan_type || '-')}</p></div>
        <div class="detail-item"><strong>Status</strong><p>${sanitizeHTML(item.application_status || '-')}</p></div>
      </div>
      <canvas id="detailShapChart" height="220"></canvas>
    `;
    showModal('detailModal');
    new Chart(document.getElementById('detailShapChart'), {
      type: 'bar',
      data: {
        labels: Object.keys(item.ai_shap_values || {}),
        datasets: [{ data: Object.values(item.ai_shap_values || {}), backgroundColor: '#1e3a5f' }]
      },
      options: { indexAxis: 'y' }
    });
  } catch (error) {
    handleApiError(error);
  }
}

async function deleteApplication(id) {
  if (!confirm('Delete this application?')) return;
  try {
    await apiCall(ENDPOINTS.applicationById(id), 'DELETE');
    showToast('Application deleted', 'success');
    await loadApplications();
  } catch (error) {
    handleApiError(error);
  }
}

async function exportExcel() {
  const blob = await apiCall(ENDPOINTS.exportExcel, 'GET', null, 'blob');
  downloadFile(blob, 'applications.xlsx');
}

async function exportCSV() {
  const blob = await apiCall(ENDPOINTS.exportCsv, 'GET', null, 'blob');
  downloadFile(blob, 'applications.csv');
}

document.addEventListener('DOMContentLoaded', async () => {
  if (!checkAuth()) return;
  initAppShell();
  await refreshCurrentUser();
  await loadApplications();
  document.getElementById('statusFilter')?.addEventListener('change', filterApplications);
  document.getElementById('searchInput')?.addEventListener('input', searchApplications);
  document.getElementById('fromDate')?.addEventListener('change', filterApplications);
  document.getElementById('toDate')?.addEventListener('change', filterApplications);
  document.getElementById('resetFiltersBtn')?.addEventListener('click', resetFilters);
  document.getElementById('prevPageBtn')?.addEventListener('click', () => currentPage > 1 && goToPage(currentPage - 1));
  document.getElementById('nextPageBtn')?.addEventListener('click', () => goToPage(currentPage + 1));
  document.getElementById('exportExcelBtn')?.addEventListener('click', exportExcel);
  document.getElementById('exportCsvBtn')?.addEventListener('click', exportCSV);
});
