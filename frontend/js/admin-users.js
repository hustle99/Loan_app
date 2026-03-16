async function loadAdminUsersPage() {
  if (!checkAuth(true)) return;
  initAppShell();
  await refreshCurrentUser();
  const users = await apiCall(ENDPOINTS.adminUsers);
  document.getElementById('adminUsersTableBody').innerHTML = users.map((user) => `
    <tr>
      <td>${sanitizeHTML(user.full_name)}</td>
      <td>${sanitizeHTML(user.email)}</td>
      <td>${sanitizeHTML(user.mobile_number)}</td>
      <td>${sanitizeHTML(user.role)}</td>
      <td>${user.is_active ? 'Active' : 'Inactive'}</td>
    </tr>
  `).join('');
}
document.addEventListener('DOMContentLoaded', loadAdminUsersPage);
