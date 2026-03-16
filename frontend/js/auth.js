function isLoggedIn() {
  return Boolean(getToken());
}

function getUser() {
  return getStoredUser();
}

function isAdmin() {
  const user = getUser();
  return Boolean(user && user.role === 'admin');
}

function isReviewer() {
  const user = getUser();
  return Boolean(user && ['admin', 'loan_officer'].includes(user.role));
}

function logout() {
  clearAuthSession();
  window.location.href = 'login.html';
}

async function login(identity, password) {
  const response = await apiCall(ENDPOINTS.login, 'POST', { identity, password });
  setAuthSession(response.access_token, response.user);
  return response;
}

async function register(name, mobileNumber, email, password, panNumber) {
  const response = await apiCall(ENDPOINTS.register, 'POST', {
    full_name: name,
    mobile_number: mobileNumber,
    email,
    password,
    pan_number: panNumber
  });
  setAuthSession(response.access_token, response.user);
  return response;
}

function checkAuth(adminOnly = false) {
  if (!isLoggedIn()) {
    window.location.href = 'login.html';
    return false;
  }
  if (adminOnly && !isAdmin()) {
    window.location.href = 'user-dashboard.html';
    return false;
  }
  return true;
}

function checkReviewerAuth() {
  if (!isLoggedIn()) {
    window.location.href = 'login.html';
    return false;
  }
  if (!isReviewer()) {
    window.location.href = 'user-dashboard.html';
    return false;
  }
  return true;
}

async function refreshCurrentUser() {
  try {
    const user = await apiCall(ENDPOINTS.me);
    localStorage.setItem('loan_user', JSON.stringify(user));
    renderUserIdentity();
    return user;
  } catch (error) {
    clearAuthSession();
    window.location.href = 'login.html';
    return null;
  }
}

document.addEventListener('DOMContentLoaded', () => {
  const loginForm = document.getElementById('loginForm');
  const registerForm = document.getElementById('registerForm');
  document.querySelectorAll('.toggle-password').forEach((button) => {
    button.addEventListener('click', () => {
      const input = document.getElementById(button.dataset.target);
      input.type = input.type === 'password' ? 'text' : 'password';
      button.innerHTML = input.type === 'password' ? '<i class="fa-regular fa-eye"></i>' : '<i class="fa-regular fa-eye-slash"></i>';
    });
  });

  if (loginForm) {
    loginForm.addEventListener('submit', async (event) => {
      event.preventDefault();
      showLoading();
      try {
        const formData = new FormData(loginForm);
        await login(formData.get('identity'), formData.get('password'));
        window.location.href = getUser()?.role === 'admin' || getUser()?.role === 'loan_officer' ? 'admin-dashboard.html' : 'user-dashboard.html';
      } catch (error) {
        handleApiError(error);
      } finally {
        hideLoading();
      }
    });
  }

  if (registerForm) {
    const passwordInput = registerForm.querySelector('input[name="password"]');
    const meter = document.querySelector('.strength-meter span');
    passwordInput.addEventListener('input', () => {
      const value = passwordInput.value;
      let score = 0;
      if (value.length >= 8) score += 1;
      if (/[A-Z]/.test(value)) score += 1;
      if (/[0-9]/.test(value)) score += 1;
      if (/[^A-Za-z0-9]/.test(value)) score += 1;
      meter.style.width = `${score * 25}%`;
      meter.style.background = score <= 1 ? 'var(--danger)' : score <= 2 ? 'var(--warning)' : 'var(--success)';
    });

    registerForm.addEventListener('submit', async (event) => {
      event.preventDefault();
      const formData = new FormData(registerForm);
      if (formData.get('password') !== formData.get('confirm_password')) {
        showToast('Passwords do not match', 'error');
        return;
      }
      if (!formData.get('terms')) {
        showToast('Please accept the terms', 'error');
        return;
      }
      showLoading();
      try {
        await register(
          formData.get('full_name'),
          formData.get('mobile_number'),
          formData.get('email'),
          formData.get('password'),
          formData.get('pan_number')
        );
        window.location.href = 'user-dashboard.html';
      } catch (error) {
        handleApiError(error);
      } finally {
        hideLoading();
      }
    });
  }

  document.querySelectorAll('[data-logout]').forEach((button) => button.addEventListener('click', logout));
});
