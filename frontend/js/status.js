async function loadApplicationStatusPage() {
  if (!checkAuth()) return;
  initAppShell();
  await refreshCurrentUser();
  const id = new URLSearchParams(window.location.search).get('id') || localStorage.getItem('selected_application_id');
  if (!id) return;
  const data = await apiCall(ENDPOINTS.applicationStatus(id));
  document.getElementById('applicationNumber').textContent = data.application_number;
  document.getElementById('statusBadge').innerHTML = `<span class="badge badge-primary">${data.application_status}</span>`;
  document.getElementById('timelineList').innerHTML = data.timeline.map((item) => `
    <div class="timeline-item ${item.state}">
      <div class="timeline-dot"></div>
      <div><strong>${item.label}</strong><p class="muted">${item.state.toUpperCase()}</p></div>
    </div>
  `).join('');
  document.getElementById('nextSteps').innerHTML = data.next_steps.map((item) => `<li>${sanitizeHTML(item)}</li>`).join('');
}
document.addEventListener('DOMContentLoaded', loadApplicationStatusPage);
