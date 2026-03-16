async function loadAdminSettingsPage() {
  if (!checkAuth(true)) return;
  initAppShell();
  await refreshCurrentUser();
  const settings = await apiCall(ENDPOINTS.adminSettings);
  document.getElementById('settingsJson').value = JSON.stringify(Object.fromEntries(settings.map((item) => [item.key, item.value])), null, 2);
}

async function saveAdminSettings() {
  const payload = JSON.parse(document.getElementById('settingsJson').value);
  await apiCall(ENDPOINTS.adminSettings, 'PUT', payload);
  showToast('Settings saved', 'success');
}
document.addEventListener('DOMContentLoaded', () => {
  loadAdminSettingsPage();
  document.getElementById('saveAdminSettingsBtn')?.addEventListener('click', saveAdminSettings);
});
