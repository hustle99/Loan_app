async function loadUserDashboard() {
  if (!checkAuth()) return;
  initAppShell();
  await refreshCurrentUser();
  const apps = await apiCall(ENDPOINTS.myApplications);
  const notifications = await apiCall(ENDPOINTS.notifications);
  const list = document.getElementById('notificationList');
  if (list) {
    list.innerHTML = notifications.length ? notifications.slice(0, 6).map((item) => `
      <div class="notif-item">
        <strong>${sanitizeHTML(item.title)}</strong>
        <p class="muted">${sanitizeHTML(item.message)}</p>
      </div>
    `).join('') : '<div class="empty-state">No notifications yet.</div>';
  }
  const activeHost = document.getElementById('activeApplications');
  if (activeHost) {
    activeHost.innerHTML = apps.length ? apps.map((item) => `
      <div class="card">
        <strong>${sanitizeHTML(item.application_number)}</strong>
        <p>${sanitizeHTML(item.loan_type)} | ${formatCurrency(item.loan_amount_required)}</p>
        <p class="muted">${sanitizeHTML(item.application_status)}</p>
        <div class="action-row">
          <a class="btn btn-outline" href="application-status.html?id=${item.id}">Track</a>
          <a class="btn btn-outline" href="documents.html?id=${item.id}">Documents</a>
        </div>
      </div>
    `).join('') : '<div class="empty-state">No applications yet. Start a new loan request.</div>';
  }
}

document.addEventListener('DOMContentLoaded', loadUserDashboard);
