function getToken() {
  return localStorage.getItem('loan_token');
}

function getStoredUser() {
  const raw = localStorage.getItem('loan_user');
  return raw ? JSON.parse(raw) : null;
}

function setAuthSession(token, user) {
  localStorage.setItem('loan_token', token);
  localStorage.setItem('loan_user', JSON.stringify(user));
}

function clearAuthSession() {
  localStorage.removeItem('loan_token');
  localStorage.removeItem('loan_user');
  localStorage.removeItem('loan_result');
  localStorage.removeItem('loan_application_id');
}

async function apiCall(endpoint, method = 'GET', data = null, responseType = 'json') {
  const headers = {};
  const token = getToken();
  if (token) headers.Authorization = `Bearer ${token}`;
  if (!(data instanceof FormData) && data !== null) headers['Content-Type'] = 'application/json';

  const response = await fetch(`${API_URL}${endpoint}`, {
    method,
    headers,
    body: data === null ? null : data instanceof FormData ? data : JSON.stringify(data)
  });

  if (!response.ok) {
    let message = 'Request failed';
    try {
      const errorData = await response.json();
      if (Array.isArray(errorData.detail)) {
        message = errorData.detail
          .map((item) => {
            const location = Array.isArray(item.loc) ? item.loc.slice(1).join(' -> ') : 'field';
            return `${location}: ${item.msg}`;
          })
          .join('; ');
      } else if (typeof errorData.detail === 'string') {
        message = errorData.detail;
      } else if (errorData.detail && typeof errorData.detail === 'object') {
        message = JSON.stringify(errorData.detail);
      } else if (typeof errorData.message === 'string') {
        message = errorData.message;
      }
    } catch (error) {
      message = `${response.status} ${response.statusText}`;
    }
    throw new Error(message);
  }

  if (responseType === 'blob') return response.blob();
  if (responseType === 'text') return response.text();
  return response.json();
}

function showToast(message, type = 'info') {
  let container = document.querySelector('.toast-container');
  if (!container) {
    container = document.createElement('div');
    container.className = 'toast-container';
    document.body.appendChild(container);
  }
  const toast = document.createElement('div');
  toast.className = `toast toast-${type === 'error' ? 'error' : type === 'success' ? 'success' : 'info'}`;
  toast.textContent = message;
  container.appendChild(toast);
  setTimeout(() => toast.remove(), 3500);
}

function showModal(id) {
  const modal = document.getElementById(id);
  if (modal) modal.classList.add('active');
}

function hideModal(id) {
  const modal = document.getElementById(id);
  if (modal) modal.classList.remove('active');
}

function formatCurrency(amount) {
  return new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR', maximumFractionDigits: 0 }).format(Number(amount || 0));
}

function formatDate(date) {
  return new Date(date).toLocaleString('en-IN', { dateStyle: 'medium', timeStyle: 'short' });
}

function formatDecision(decision) {
  if (decision === 'APPROVED') return '<span class="badge badge-success">Approved</span>';
  if (decision === 'DECLINED') return '<span class="badge badge-danger">Declined</span>';
  return '<span class="badge badge-warning">Review Required</span>';
}

function showLoading() {
  const overlay = document.getElementById('globalLoading');
  if (overlay) overlay.classList.add('active');
}

function hideLoading() {
  const overlay = document.getElementById('globalLoading');
  if (overlay) overlay.classList.remove('active');
}

function handleApiError(error) {
  console.error(error);
  const message = typeof error === 'string'
    ? error
    : error?.message || 'Something went wrong';
  showToast(message, 'error');
}

function downloadFile(blob, filename) {
  const url = URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.href = url;
  link.download = filename;
  link.click();
  URL.revokeObjectURL(url);
}

function sanitizeHTML(value) {
  return String(value ?? '').replace(/[&<>"']/g, (char) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[char]));
}

function renderUserIdentity() {
  const user = getStoredUser();
  document.querySelectorAll('[data-user-name]').forEach((node) => {
    node.textContent = user ? user.full_name : 'Guest';
  });
  document.querySelectorAll('[data-user-avatar]').forEach((node) => {
    node.textContent = user ? user.full_name.split(' ').map((part) => part[0]).slice(0, 2).join('').toUpperCase() : 'G';
  });
  document.querySelectorAll('[data-admin-only]').forEach((node) => {
    node.style.display = user && user.role === 'admin' ? '' : 'none';
  });
}

function initAppShell() {
  renderUserIdentity();
  const menuButton = document.querySelector('.mobile-menu-btn');
  const sidebar = document.querySelector('.sidebar');
  if (menuButton && sidebar) {
    menuButton.addEventListener('click', () => sidebar.classList.toggle('open'));
  }
}
