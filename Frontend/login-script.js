// Tab Navigation
const tabBtns = document.querySelectorAll('.tab-btn');
const authForms = document.querySelectorAll('.auth-form');

tabBtns.forEach(btn => {
    btn.addEventListener('click', () => {
        const targetTab = btn.getAttribute('data-tab');
        
        // Remove active class from all tabs and forms
        tabBtns.forEach(b => b.classList.remove('active'));
        authForms.forEach(f => f.classList.remove('active'));
        
        // Add active class to clicked tab
        btn.classList.add('active');
        
        // Show corresponding form
        if (targetTab === 'login') {
            document.getElementById('loginForm').classList.add('active');
        } else {
            document.getElementById('signupForm').classList.add('active');
        }
    });
});

// Password Toggle
const toggleLoginPassword = document.getElementById('toggleLoginPassword');
const toggleSignupPassword = document.getElementById('toggleSignupPassword');
const loginPassword = document.getElementById('loginPassword');
const signupPassword = document.getElementById('signupPassword');

toggleLoginPassword.addEventListener('click', () => {
    const type = loginPassword.getAttribute('type') === 'password' ? 'text' : 'password';
    loginPassword.setAttribute('type', type);
    toggleLoginPassword.querySelector('.eye-icon').textContent = type === 'password' ? '👁️' : '🙈';
});

toggleSignupPassword.addEventListener('click', () => {
    const type = signupPassword.getAttribute('type') === 'password' ? 'text' : 'password';
    signupPassword.setAttribute('type', type);
    toggleSignupPassword.querySelector('.eye-icon').textContent = type === 'password' ? '👁️' : '🙈';
});

// Password Strength Checker
const passwordInput = document.getElementById('signupPassword');
const strengthFill = document.getElementById('strengthFill');
const strengthText = document.getElementById('strengthText');

passwordInput.addEventListener('input', (e) => {
    const password = e.target.value;
    const strength = calculatePasswordStrength(password);
    
    strengthFill.className = 'strength-fill';
    
    if (strength.score === 0) {
        strengthFill.style.width = '0%';
        strengthText.textContent = 'Password strength';
        strengthText.style.color = 'var(--text-dim)';
    } else if (strength.score <= 2) {
        strengthFill.classList.add('weak');
        strengthText.textContent = 'Weak password';
        strengthText.style.color = 'var(--danger)';
    } else if (strength.score <= 3) {
        strengthFill.classList.add('medium');
        strengthText.textContent = 'Medium strength';
        strengthText.style.color = 'var(--warning)';
    } else {
        strengthFill.classList.add('strong');
        strengthText.textContent = 'Strong password!';
        strengthText.style.color = 'var(--success)';
    }
});

function calculatePasswordStrength(password) {
    let score = 0;
    
    if (!password) return { score: 0 };
    
    // Length
    if (password.length >= 8) score++;
    if (password.length >= 12) score++;
    
    // Has lowercase
    if (/[a-z]/.test(password)) score++;
    
    // Has uppercase
    if (/[A-Z]/.test(password)) score++;
    
    // Has numbers
    if (/\d/.test(password)) score++;
    
    // Has special characters
    if (/[^A-Za-z0-9]/.test(password)) score++;
    
    return { score: Math.min(score, 4) };
}

// Authentication is handled by Flask sessions; no localStorage login flags.
async function authSubmit(form, url, payload) {
    const button = form.querySelector('.submit-btn');
    const old = button.innerHTML;
    button.disabled = true;
    button.textContent = 'Please wait...';
    form.querySelector('.error-message')?.remove();
    try {
        const response = await fetch(url, {
            method: 'POST',
            headers: {'Content-Type': 'application/json', 'X-Requested-With': 'XMLHttpRequest'},
            body: JSON.stringify(payload)
        });
        const result = await response.json();
        if (!response.ok) throw new Error(result.error || 'Request failed.');
        window.location.href = '/index.html';
    } catch (error) {
        showError(form, error.message);
    } finally {
        button.disabled = false;
        button.innerHTML = old;
    }
}
function showError(form, message) {
    form.querySelector('.error-message')?.remove();
    const error = document.createElement('div');
    error.className = 'error-message';
    error.textContent = message;
    form.prepend(error);
}
const loginForm = document.getElementById('loginForm');
const signupForm = document.getElementById('signupForm');
loginForm.addEventListener('submit', e => {
    e.preventDefault();
    authSubmit(loginForm, '/login', {
        email: document.getElementById('loginEmail').value,
        password: document.getElementById('loginPassword').value
    });
});
signupForm.addEventListener('submit', e => {
    e.preventDefault();
    const password = document.getElementById('signupPassword').value;
    if (password !== document.getElementById('confirmPassword').value) {
        showError(signupForm, 'Passwords do not match.');
        return;
    }
    if (password.length < 8) {
        showError(signupForm, 'Use at least 8 characters.');
        return;
    }
    authSubmit(signupForm, '/signup', {
        name: document.getElementById('signupName').value,
        email: document.getElementById('signupEmail').value, password
    });
});
document.querySelectorAll('.social-btn.google').forEach(button => {
    button.addEventListener('click', () => { window.location.href = '/login/google'; });
});
document.querySelector('.forgot-link')?.addEventListener('click', e => {
    e.preventDefault();
    showError(loginForm, 'Password reset is not implemented in this academic demo.');
});
const oauthError = new URLSearchParams(location.search).get('oauth');
if (oauthError) {
    showError(loginForm, oauthError === 'collision' ? 'Use your original sign-in method.' :
        oauthError === 'disabled' ? 'Google sign-in is not configured.' : 'Google sign-in failed.');
}
fetch('/auth/status').then(r => r.json()).then(status => {
    if (status.logged_in) location.href = '/index.html';
    if (!status.google_enabled) {
        document.querySelectorAll('.social-btn.google').forEach(b => {
            b.disabled = true;
            b.textContent = 'Google (not configured)';
        });
    }
}).catch(() => {});
