async function loadProfile() {
  const user = await refreshCurrentUser();
  if (!user) return;
  document.getElementById('profileName').textContent = user.full_name;
  document.getElementById('profileEmail').textContent = user.email;
  document.getElementById('profileRole').textContent = user.role;
  document.getElementById('profileJoined').textContent = formatDate(user.created_at);
  document.getElementById('profileFormName').value = user.full_name;
  document.getElementById('profileFormEmail').value = user.email;
}

async function updateProfile(event) {
  event.preventDefault();
  const payload = {
    full_name: document.getElementById('profileFormName').value.trim(),
    email: document.getElementById('profileFormEmail').value.trim()
  };
  try {
    const user = await apiCall(ENDPOINTS.updateProfile, 'PUT', payload);
    localStorage.setItem('loan_user', JSON.stringify(user));
    renderUserIdentity();
    showToast('Profile updated successfully', 'success');
    loadProfile();
  } catch (error) {
    handleApiError(error);
  }
}

async function changePassword(event) {
  event.preventDefault();
  const payload = {
    current_password: document.getElementById('currentPassword').value,
    new_password: document.getElementById('newPassword').value,
    confirm_password: document.getElementById('confirmPassword').value
  };
  try {
    await apiCall(ENDPOINTS.changePassword, 'POST', payload);
    showToast('Password updated successfully', 'success');
    event.target.reset();
  } catch (error) {
    handleApiError(error);
  }
}

async function loadMyStats() {
  const applications = await apiCall(ENDPOINTS.applications);
  const total = applications.length;
  const approved = applications.filter((item) => item.decision === 'APPROVED').length;
  const bestScore = applications.reduce((best, item) => Math.max(best, item.credit_score), 0);
  const lastDate = applications[0]?.created_at;
  document.getElementById('myTotalApplications').textContent = total;
  document.getElementById('myApprovalRate').textContent = total ? `${Math.round((approved / total) * 100)}%` : '0%';
  document.getElementById('myBestScore').textContent = bestScore;
  document.getElementById('myLastApplication').textContent = lastDate ? formatDate(lastDate) : 'No applications yet';
}

async function deleteAccount() {
  const password = document.getElementById('deleteAccountPassword').value;
  if (!password) {
    showToast('Enter your password to confirm account deletion', 'error');
    return;
  }
  try {
    await apiCall(ENDPOINTS.deleteAccount, 'DELETE', { password });
    clearAuthSession();
    window.location.href = 'index.html';
  } catch (error) {
    handleApiError(error);
  }
}

document.addEventListener('DOMContentLoaded', async () => {
  if (!checkAuth()) return;
  initAppShell();
  await loadProfile();
  await loadMyStats();
  document.getElementById('profileForm')?.addEventListener('submit', updateProfile);
  document.getElementById('passwordForm')?.addEventListener('submit', changePassword);
  document.getElementById('deleteAccountBtn')?.addEventListener('click', () => showModal('deleteAccountModal'));
  document.getElementById('confirmDeleteBtn')?.addEventListener('click', deleteAccount);
});
