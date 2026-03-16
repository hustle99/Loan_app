async function loadAdminDocumentsPage() {
  if (!checkAuth(true)) return;
  initAppShell();
  await refreshCurrentUser();
  const apps = await apiCall(ENDPOINTS.adminApplications);
  const appsWithDocs = apps.filter((item) => ['docs_pending', 'docs_review', 'final_approved'].includes(item.application_status));
  document.getElementById('adminDocumentsList').innerHTML = appsWithDocs.map((app) => `
    <div class="card">
      <h3>${sanitizeHTML(app.application_number)}</h3>
      <p>${sanitizeHTML(app.personal_info?.full_name || '')}</p>
      <a class="btn btn-outline" href="documents.html?id=${app.id}">Open Document List</a>
    </div>
  `).join('') || '<div class="empty-state">No document reviews pending.</div>';
}
document.addEventListener('DOMContentLoaded', loadAdminDocumentsPage);
