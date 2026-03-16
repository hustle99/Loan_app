let adminUsersData = [];

async function loadAdminStats() {
  const data = await apiCall(ENDPOINTS.adminStats);
  document.getElementById('adminUsersCount').textContent = data.total_users;
  document.getElementById('adminAppsCount').textContent = data.total_applications;
  document.getElementById('adminApprovalRate').textContent = `${data.approval_rate}%`;
  document.getElementById('adminDefaultRate').textContent = `${data.default_rate}%`;
  document.getElementById('adminAvgScore').textContent = Math.round(data.avg_credit_score);
  document.getElementById('adminSystemStatus').textContent = 'Healthy';
}

async function loadUsers() {
  adminUsersData = await apiCall(ENDPOINTS.adminUsers);
  const tbody = document.getElementById('adminUsersBody');
  tbody.innerHTML = adminUsersData.map((user) => `
    <tr>
      <td>${sanitizeHTML(user.full_name)}</td>
      <td>${sanitizeHTML(user.email)}</td>
      <td>
        <select onchange="changeUserRole(${user.id}, this.value)" class="form-select">
          <option value="user" ${user.role === 'user' ? 'selected' : ''}>User</option>
          <option value="admin" ${user.role === 'admin' ? 'selected' : ''}>Admin</option>
        </select>
      </td>
      <td>${user.is_active ? '<span class="badge badge-success">Active</span>' : '<span class="badge badge-danger">Inactive</span>'}</td>
      <td>${formatDate(user.created_at)}</td>
      <td class="action-row">
        <label class="switch">
          <input type="checkbox" ${user.is_active ? 'checked' : ''} onchange="toggleUserStatus(${user.id}, this.checked)">
          <span class="slider"></span>
        </label>
        <button class="btn btn-danger" onclick="deleteUser(${user.id})">Delete</button>
      </td>
    </tr>
  `).join('');
}

async function toggleUserStatus(id, value) {
  try {
    await apiCall(ENDPOINTS.adminUserById(id), 'PUT', { is_active: value });
    showToast('User status updated', 'success');
  } catch (error) {
    handleApiError(error);
  }
}

async function deleteUser(id) {
  if (!confirm('Delete this user?')) return;
  try {
    await apiCall(ENDPOINTS.adminUserById(id), 'DELETE');
    showToast('User deleted', 'success');
    await loadUsers();
  } catch (error) {
    handleApiError(error);
  }
}

async function changeUserRole(id, role) {
  try {
    await apiCall(ENDPOINTS.adminUserById(id), 'PUT', { role });
    showToast('User role updated', 'success');
  } catch (error) {
    handleApiError(error);
  }
}

async function loadAllApplications() {
  const items = await apiCall(ENDPOINTS.adminApplications);
  const tbody = document.getElementById('adminApplicationsBody');
  tbody.innerHTML = items.map((item) => `
    <tr>
      <td>#${item.id}</td>
      <td>${formatDate(item.created_at)}</td>
      <td>${formatCurrency(item.amt_credit)}</td>
      <td>${item.credit_score}</td>
      <td>${formatDecision(item.decision)}</td>
      <td class="action-row">
        <button class="btn btn-success" onclick="overrideDecision(${item.id}, 'APPROVED')">Approve</button>
        <button class="btn btn-danger" onclick="overrideDecision(${item.id}, 'DECLINED')">Decline</button>
      </td>
    </tr>
  `).join('');
}

async function overrideDecision(id, decision) {
  const reason = prompt(`Reason for ${decision.toLowerCase()} decision:`) || 'Manual review';
  try {
    await apiCall(ENDPOINTS.adminOverride(id), 'PUT', { decision, reason });
    showToast('Decision updated', 'success');
    await loadAllApplications();
  } catch (error) {
    handleApiError(error);
  }
}

async function loadModelPerformance() {
  const data = await apiCall(ENDPOINTS.adminPerformance);
  document.getElementById('modelName').textContent = data.best_model;
  document.getElementById('modelAuc').textContent = data.auc_score;
  document.getElementById('modelAccuracy').textContent = data.accuracy;
  document.getElementById('modelPrecision').textContent = data.precision;
  document.getElementById('modelRecall').textContent = data.recall;
  document.getElementById('lastTrainedAt').textContent = data.last_trained_at;
}

async function retrainModel() {
  const progress = document.getElementById('trainingProgress');
  progress.style.width = '15%';
  try {
    progress.style.width = '55%';
    await apiCall(ENDPOINTS.adminRetrain, 'POST');
    progress.style.width = '100%';
    showToast('Model retrained successfully', 'success');
    await loadModelPerformance();
  } catch (error) {
    handleApiError(error);
  }
}

async function loadAuditLogs() {
  const items = await apiCall(ENDPOINTS.adminLogs);
  const tbody = document.getElementById('auditLogsBody');
  tbody.innerHTML = items.map((item) => `
    <tr>
      <td>${item.user_id || '-'}</td>
      <td>${sanitizeHTML(item.action)}</td>
      <td>${sanitizeHTML(item.details)}</td>
      <td>${sanitizeHTML(item.ip_address)}</td>
      <td>${formatDate(item.timestamp)}</td>
    </tr>
  `).join('');
}

async function saveSettings() {
  try {
    await apiCall(ENDPOINTS.adminSettings, 'PUT', {
      approval_threshold: Number(document.getElementById('approvalThreshold').value),
      max_loan_amount: Number(document.getElementById('maxLoanAmount').value),
      min_income: Number(document.getElementById('minIncome').value),
      updated_at: new Date().toISOString()
    });
    showToast('Settings saved successfully', 'success');
  } catch (error) {
    handleApiError(error);
  }
}

async function loadSettings() {
  const data = await apiCall(ENDPOINTS.adminSettings);
  document.getElementById('approvalThreshold').value = data.approval_threshold;
  document.getElementById('maxLoanAmount').value = data.max_loan_amount;
  document.getElementById('minIncome').value = data.min_income;
}

document.addEventListener('DOMContentLoaded', async () => {
  if (!checkAuth(true)) return;
  initAppShell();
  await refreshCurrentUser();
  await loadAdminStats();
  await loadUsers();
  await loadAllApplications();
  await loadModelPerformance();
  await loadAuditLogs();
  await loadSettings();
  document.getElementById('retrainModelBtn')?.addEventListener('click', retrainModel);
  document.getElementById('saveSettingsBtn')?.addEventListener('click', saveSettings);
  document.querySelectorAll('.tab-btn').forEach((button) => {
    button.addEventListener('click', () => {
      document.querySelectorAll('.tab-btn').forEach((node) => node.classList.remove('active'));
      document.querySelectorAll('.tab-panel').forEach((node) => node.classList.remove('active'));
      button.classList.add('active');
      document.getElementById(button.dataset.tabTarget).classList.add('active');
    });
  });
});
