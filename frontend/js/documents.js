let currentDocumentAppId = null;

async function loadDocumentsPage() {
  if (!checkAuth()) return;
  initAppShell();
  await refreshCurrentUser();
  currentDocumentAppId = new URLSearchParams(window.location.search).get('id') || localStorage.getItem('selected_application_id');
  if (!currentDocumentAppId) return;
  const data = await apiCall(ENDPOINTS.documentsByApp(currentDocumentAppId));
  document.getElementById('requiredDocuments').innerHTML = (data.checklist?.required_documents || []).map((doc) => `<li>${sanitizeHTML(doc)}</li>`).join('');
  document.getElementById('documentsTableBody').innerHTML = (data.documents || []).map((doc) => `
    <tr>
      <td>${sanitizeHTML(doc.document_type)}</td>
      <td>${sanitizeHTML(doc.document_name)}</td>
      <td><span class="badge badge-primary">${sanitizeHTML(doc.status)}</span></td>
      <td>${doc.rejection_reason ? sanitizeHTML(doc.rejection_reason) : '-'}</td>
      <td class="action-row">
        <button class="btn btn-outline" onclick="downloadDocument(${doc.id})">Download</button>
        <button class="btn btn-danger" onclick="deleteDocumentFile(${doc.id})">Delete</button>
      </td>
    </tr>
  `).join('') || '<tr><td colspan="5" class="empty-state">No documents uploaded yet.</td></tr>';
}

async function uploadDocument() {
  const fileInput = document.getElementById('documentFile');
  const type = document.getElementById('documentType').value;
  if (!fileInput.files.length) return showToast('Select a file first', 'error');
  const formData = new FormData();
  formData.append('file', fileInput.files[0]);
  await apiCall(ENDPOINTS.uploadDocument(currentDocumentAppId, type), 'POST', formData);
  showToast('Document uploaded successfully', 'success');
  loadDocumentsPage();
}

function downloadDocument(id) {
  window.open(`${API_URL}${ENDPOINTS.downloadDocument(id)}`, '_blank');
}

async function deleteDocumentFile(id) {
  await apiCall(ENDPOINTS.deleteDocument(id), 'DELETE');
  showToast('Document deleted', 'success');
  loadDocumentsPage();
}
document.addEventListener('DOMContentLoaded', () => {
  document.getElementById('uploadDocumentBtn')?.addEventListener('click', uploadDocument);
  loadDocumentsPage();
});
