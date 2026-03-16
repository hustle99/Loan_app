let currentStep = 1;

function getInputValue(id) {
  return document.getElementById(id)?.value?.trim() || '';
}

function optionalValue(id) {
  const value = getInputValue(id);
  return value === '' ? null : value;
}

function optionalNumber(id) {
  const value = getInputValue(id);
  return value === '' ? null : Number(value);
}

function validateStep(step) {
  const checks = {
    1: [
      ['full_name', 'Full name is required'],
      ['date_of_birth', 'Date of birth is required'],
      ['father_spouse', 'Father or spouse name is required'],
      ['mother_name', 'Mother name is required'],
      ['pan_card_number', 'PAN is required'],
      ['aadhaar_number', 'Aadhaar is required']
    ],
    2: [
      ['current_address_line_1', 'Current address is required'],
      ['city', 'City is required'],
      ['state', 'State is required'],
      ['pin_code', 'PIN code is required'],
      ['mobile_number', 'Mobile number is required'],
      ['email_address', 'Email address is required'],
      ['emergency_contact_name', 'Emergency contact name is required'],
      ['emergency_contact_number', 'Emergency contact number is required']
    ],
    3: [
      ['company_name', 'Company or organization name is required'],
      ['designation', 'Designation is required'],
      ['office_address', 'Office address is required'],
      ['office_pin_code', 'Office PIN code is required'],
      ['monthly_income', 'Monthly income is required']
    ],
    4: [
      ['bank_name', 'Bank name is required'],
      ['bank_account_number', 'Account number is required'],
      ['ifsc_code', 'IFSC code is required']
    ],
    5: [
      ['loan_purpose', 'Loan purpose is required'],
      ['loan_amount_required', 'Loan amount is required'],
      ['loan_tenure_months', 'Loan tenure is required']
    ],
    6: [
      ['e_signature', 'E-signature is required']
    ]
  };

  const firstError = (checks[step] || []).find(([id]) => !getInputValue(id));
  if (firstError) {
    showToast(firstError[1], 'error');
    document.getElementById(firstError[0])?.focus();
    return false;
  }

  if (step === 1) {
    const pan = getInputValue('pan_card_number').toUpperCase();
    const aadhaar = getInputValue('aadhaar_number');
    if (!/^[A-Z]{5}[0-9]{4}[A-Z]$/.test(pan)) {
      showToast('Enter a valid PAN number', 'error');
      return false;
    }
    if (!/^[2-9][0-9]{11}$/.test(aadhaar)) {
      showToast('Enter a valid Aadhaar number', 'error');
      return false;
    }
  }

  if (step === 2) {
    const mobile = getInputValue('mobile_number');
    const alternate = getInputValue('alternate_mobile_number');
    const emergency = getInputValue('emergency_contact_number');
    const pin = getInputValue('pin_code');
    if (!/^[6-9][0-9]{9}$/.test(mobile)) {
      showToast('Enter a valid mobile number', 'error');
      return false;
    }
    if (alternate && !/^[6-9][0-9]{9}$/.test(alternate)) {
      showToast('Enter a valid alternate mobile number', 'error');
      return false;
    }
    if (!/^[6-9][0-9]{9}$/.test(emergency)) {
      showToast('Enter a valid emergency contact number', 'error');
      return false;
    }
    if (!/^[1-9][0-9]{5}$/.test(pin)) {
      showToast('Enter a valid PIN code', 'error');
      return false;
    }
  }

  if (step === 3) {
    const officePin = getInputValue('office_pin_code');
    const monthlyIncome = Number(getInputValue('monthly_income') || 0);
    const workMonths = Number(getInputValue('work_experience_months') || 0);
    if (!/^[1-9][0-9]{5}$/.test(officePin)) {
      showToast('Enter a valid office PIN code', 'error');
      return false;
    }
    if (monthlyIncome < 15000) {
      showToast('Monthly income must be at least ₹15,000', 'error');
      return false;
    }
    if (workMonths > 11) {
      showToast('Work experience months cannot exceed 11', 'error');
      return false;
    }
  }

  if (step === 4) {
    const ifsc = getInputValue('ifsc_code').toUpperCase();
    const cibil = optionalNumber('cibil_score');
    if (!/^[A-Z]{4}0[0-9]{6}$/.test(ifsc)) {
      showToast('Enter a valid IFSC code', 'error');
      return false;
    }
    if (cibil !== null && (cibil < 300 || cibil > 900)) {
      showToast('CIBIL score must be between 300 and 900', 'error');
      return false;
    }
  }

  if (step === 5) {
    const amount = Number(getInputValue('loan_amount_required') || 0);
    const tenure = Number(getInputValue('loan_tenure_months') || 0);
    const income = Number(getInputValue('monthly_income') || 0) + Number(getInputValue('other_monthly_income') || 0);
    const quickEmi = tenure > 0 ? amount / tenure : amount;
    if (amount < 10000 || amount > 10000000) {
      showToast('Loan amount must be between ₹10,000 and ₹1,00,00,000', 'error');
      return false;
    }
    if (tenure < 6 || tenure > 240) {
      showToast('Loan tenure must be between 6 and 240 months', 'error');
      return false;
    }
    if (income > 0 && quickEmi > income * 0.5) {
      showToast('Estimated EMI exceeds 50% of monthly income', 'error');
      return false;
    }
  }

  if (step === 6 && !document.getElementById('declaration_accepted').checked) {
    showToast('Please accept the declaration before submitting', 'error');
    return false;
  }

  return true;
}

function showStep(step) {
  currentStep = step;
  document.querySelectorAll('[data-step]').forEach((node) => { node.style.display = Number(node.dataset.step) === step ? 'block' : 'none'; });
  document.querySelectorAll('.step-pill').forEach((node) => node.classList.toggle('active', Number(node.dataset.stepPill) <= step));
  document.getElementById('progressBar').style.width = `${(step / 6) * 100}%`;
  if (step === 6) renderReview();
}

function nextStep() {
  if (!validateStep(currentStep)) return;
  if (currentStep < 6) showStep(currentStep + 1);
}

function prevStep() { if (currentStep > 1) showStep(currentStep - 1); }

function calculateAge() {
  const dob = document.getElementById('date_of_birth').value;
  if (!dob) return;
  const birthDate = new Date(dob);
  const today = new Date();
  let age = today.getFullYear() - birthDate.getFullYear();
  const monthDiff = today.getMonth() - birthDate.getMonth();
  if (monthDiff < 0 || (monthDiff === 0 && today.getDate() < birthDate.getDate())) age--;
  document.getElementById('age').value = age;
}

function updateAnnualIncome() {
  const monthly = Number(document.getElementById('monthly_income').value || 0);
  const other = Number(document.getElementById('other_monthly_income').value || 0);
  window.__annualIncome = (monthly + other) * 12;
}

function emiPreview() {
  const amount = Number(document.getElementById('loan_amount_required').value || 0);
  const tenure = Number(document.getElementById('loan_tenure_months').value || 1);
  const rate = 12 / 1200;
  const factor = Math.pow(1 + rate, tenure);
  const emi = amount ? (amount * rate * factor) / (factor - 1) : 0;
  document.getElementById('emiPreview').textContent = formatCurrency(emi);
}

function renderReview() {
  updateAnnualIncome();
  document.getElementById('reviewSummary').innerHTML = `
    <p><strong>Name:</strong> ${sanitizeHTML(document.getElementById('full_name').value)}</p>
    <p><strong>Loan Type:</strong> ${sanitizeHTML(document.getElementById('loan_type').value)}</p>
    <p><strong>Loan Amount:</strong> ${formatCurrency(document.getElementById('loan_amount_required').value)}</p>
    <p><strong>Monthly Income:</strong> ${formatCurrency(document.getElementById('monthly_income').value)}</p>
    <p><strong>State:</strong> ${sanitizeHTML(document.getElementById('state').value)}</p>
  `;
}

function buildPayload(saveAsDraft) {
  updateAnnualIncome();
  return {
    personal_info: {
      full_name: getInputValue('full_name'),
      date_of_birth: getInputValue('date_of_birth'),
      age: Number(getInputValue('age')),
      gender: getInputValue('gender'),
      marital_status: getInputValue('marital_status'),
      number_of_dependents: Number(getInputValue('dependents') || 0),
      father_or_spouse_name: getInputValue('father_spouse'),
      mother_name: getInputValue('mother_name'),
      nationality: getInputValue('nationality'),
      religion: '',
      caste_category: getInputValue('caste_category'),
      pan_card_number: getInputValue('pan_card_number').toUpperCase(),
      aadhaar_number: getInputValue('aadhaar_number')
    },
    contact_info: {
      current_address_line_1: getInputValue('current_address_line_1'),
      current_address_line_2: optionalValue('current_address_line_2'),
      city: getInputValue('city'),
      state: getInputValue('state'),
      pin_code: getInputValue('pin_code'),
      residence_type: getInputValue('residence_type'),
      years_at_current_address: Number(getInputValue('years_at_current_address') || 0),
      same_as_current_address: false,
      permanent_address: null,
      mobile_number: getInputValue('mobile_number'),
      alternate_mobile_number: optionalValue('alternate_mobile_number'),
      email_address: getInputValue('email_address'),
      emergency_contact_name: getInputValue('emergency_contact_name'),
      emergency_contact_number: getInputValue('emergency_contact_number')
    },
    employment_info: {
      employment_type: getInputValue('employment_type'),
      company_name: getInputValue('company_name') || 'NA',
      company_type: getInputValue('company_type'),
      designation: getInputValue('designation') || 'NA',
      department: '',
      employee_id: '',
      work_experience_years: Number(getInputValue('work_experience_years') || 0),
      work_experience_months: Number(getInputValue('work_experience_months') || 0),
      total_work_experience_years: Number(getInputValue('total_work_experience_years') || 0),
      office_address: getInputValue('office_address') || 'NA',
      office_pin_code: getInputValue('office_pin_code') || '400001',
      office_phone_number: '',
      monthly_income: Number(getInputValue('monthly_income') || 0),
      other_monthly_income: Number(getInputValue('other_monthly_income') || 0),
      annual_income: window.__annualIncome || 0,
      existing_emi_obligations: Number(getInputValue('existing_emi_obligations') || 0),
      itr_filed: true,
      itr_amount_last_year: window.__annualIncome || 0
    },
    financial_info: {
      bank_name: getInputValue('bank_name'),
      bank_account_number: getInputValue('bank_account_number'),
      ifsc_code: getInputValue('ifsc_code').toUpperCase(),
      account_type: getInputValue('account_type'),
      account_holder_name: getInputValue('full_name'),
      years_with_bank: Number(getInputValue('years_with_bank') || 0),
      cibil_score: optionalNumber('cibil_score'),
      existing_loans: [],
      total_outstanding_loans: Number(getInputValue('total_outstanding_loans') || 0),
      monthly_emi_existing_loans: Number(getInputValue('monthly_emi_existing_loans') || 0),
      credit_cards_count: 0,
      credit_card_limit: Number(getInputValue('credit_card_limit') || 0),
      credit_card_outstanding: Number(getInputValue('credit_card_outstanding') || 0),
      past_loan_defaults: false,
      bankruptcy_history: false,
      cheque_bounce_history: false
    },
    loan_details: {
      loan_type: getInputValue('loan_type'),
      loan_amount_required: Number(getInputValue('loan_amount_required') || 0),
      loan_purpose: getInputValue('loan_purpose'),
      loan_tenure_months: Number(getInputValue('loan_tenure_months') || 0),
      preferred_emi_date: Number(getInputValue('preferred_emi_date') || 5),
      co_applicant: getInputValue('co_applicant') === 'true',
      co_applicant_name: null,
      co_applicant_pan: null,
      co_applicant_income: 0,
      collateral_security: getInputValue('collateral_security'),
      collateral_value: Number(getInputValue('collateral_value') || 0),
      reference_1: { name: 'Reference One', mobile: '9876543211', relation: 'Friend' },
      reference_2: { name: 'Reference Two', mobile: '9876543212', relation: 'Relative' }
    },
    declaration_info: {
      declaration_accepted: document.getElementById('declaration_accepted').checked || saveAsDraft,
      e_signature: getInputValue('e_signature') || getInputValue('full_name')
    },
    save_as_draft: saveAsDraft
  };
}

async function submitApplication(saveAsDraft) {
  if (!saveAsDraft && !validateStep(6)) return;
  showLoading();
  try {
    const response = await apiCall(ENDPOINTS.applications, 'POST', buildPayload(saveAsDraft));
    localStorage.setItem('selected_application_id', response.id);
    window.location.href = 'application-status.html?id=' + response.id;
  } catch (error) {
    handleApiError(error);
  } finally {
    hideLoading();
  }
}

document.addEventListener('DOMContentLoaded', () => {
  if (!checkAuth()) return;
  initAppShell();
  refreshCurrentUser();
  showStep(1);
  document.getElementById('date_of_birth')?.addEventListener('change', calculateAge);
  document.getElementById('monthly_income')?.addEventListener('input', updateAnnualIncome);
  document.getElementById('other_monthly_income')?.addEventListener('input', updateAnnualIncome);
  document.getElementById('loan_amount_required')?.addEventListener('input', emiPreview);
  document.getElementById('loan_tenure_months')?.addEventListener('input', emiPreview);
});
