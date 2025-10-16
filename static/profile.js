// Auth State Management
let authToken = localStorage.getItem('auth_token');
let currentUser = null;
let allFields = []; // Store all canonical fields
let profileData = {}; // Store user's profile data

// Category icons mapping
const CATEGORY_ICONS = {
    'applicant': '👤',
    'spouse': '💑',
    'child': '👶',
    'employment': '💼',
    'emergency_contact': '🚨',
    'medical': '⚕️',
    'education': '🎓',
    'documents': '🪪',
    'other': 'ℹ️'
};

// Category display names
const CATEGORY_NAMES = {
    'applicant': 'Personal Information',
    'spouse': 'Spouse Information',
    'child': 'Child Information',
    'employment': 'Employment',
    'emergency_contact': 'Emergency Contact',
    'medical': 'Medical Information',
    'education': 'Education',
    'documents': 'Legal Documents',
    'other': 'Other Information'
};

// Get DOM elements
const userEmail = document.getElementById('userEmail');
const logoutBtn = document.getElementById('logoutBtn');
const errorMessage = document.getElementById('errorMessage');
const successMessage = document.getElementById('successMessage');
const loading = document.getElementById('loading');
const profileForm = document.getElementById('profileForm');
const profileSections = document.getElementById('profileSections');
const saveBtn = document.getElementById('saveBtn');
const profileStatus = document.getElementById('profileStatus');

// Initialize
init();

async function init() {
    // Check if user is logged in
    if (!authToken) {
        showError('Please log in first');
        setTimeout(() => {
            window.location.href = '/';
        }, 2000);
        return;
    }

    try {
        await loadCurrentUser();
        await loadCanonicalFields();
        await loadProfile();
        renderProfileForm();
    } catch (error) {
        console.error('Initialization error:', error);
        showError('Session expired. Redirecting to login...');
        setTimeout(() => {
            localStorage.removeItem('auth_token');
            window.location.href = '/';
        }, 2000);
    }
}

// Load current user info
async function loadCurrentUser() {
    const response = await fetch('/api/auth/me', {
        headers: { 'Authorization': `Bearer ${authToken}` }
    });
    
    if (!response.ok) {
        throw new Error('Failed to load user');
    }
    
    const data = await response.json();
    currentUser = data.user;
    userEmail.textContent = currentUser.email;
}

// Load all canonical fields from the database
async function loadCanonicalFields() {
    try {
        loading.classList.add('show');
        
        const response = await fetch('/api/fields', {
            headers: { 'Authorization': `Bearer ${authToken}` }
        });
        
        if (!response.ok) {
            throw new Error('Failed to load fields');
        }
        
        const result = await response.json();
        allFields = result.fields || [];
        
        console.log(`Loaded ${allFields.length} canonical fields`);
        
    } catch (error) {
        console.error('Error loading canonical fields:', error);
        showError('Failed to load field definitions');
        throw error;
    }
}

// Load user profile data
async function loadProfile() {
    try {
        const response = await fetch(`/api/users/${currentUser.id}/info/dict`, {
            headers: { 'Authorization': `Bearer ${authToken}` }
        });
        
        if (!response.ok) {
            throw new Error('Failed to load profile');
        }
        
        const result = await response.json();
        profileData = result.data || {};
        
        const fieldCount = Object.keys(profileData).length;
        profileStatus.textContent = `${fieldCount} fields saved`;
        profileStatus.style.color = fieldCount > 0 ? '#28a745' : '#999';
        
        console.log(`Loaded ${fieldCount} profile fields`);
        
    } catch (error) {
        console.error('Error loading profile:', error);
        showError('Failed to load profile data');
        profileStatus.textContent = 'Failed to load';
        profileStatus.style.color = '#dc3545';
    } finally {
        loading.classList.remove('show');
    }
}

// Render the profile form dynamically based on canonical fields
function renderProfileForm() {
    if (allFields.length === 0) {
        profileSections.innerHTML = `
            <div class="empty-state">
                <div class="empty-state-icon">📝</div>
                <h3>No fields yet</h3>
                <p>Upload a form to automatically discover and add fields to your profile!</p>
            </div>
        `;
        return;
    }

    // Group fields by category
    const fieldsByCategory = {};
    allFields.forEach(field => {
        const category = field.category || 'other';
        if (!fieldsByCategory[category]) {
            fieldsByCategory[category] = [];
        }
        fieldsByCategory[category].push(field);
    });

    // Sort categories (applicant first, then alphabetically)
    const categories = Object.keys(fieldsByCategory).sort((a, b) => {
        if (a === 'applicant') return -1;
        if (b === 'applicant') return 1;
        return a.localeCompare(b);
    });

    // Generate HTML for each category
    let html = '';
    categories.forEach(category => {
        const fields = fieldsByCategory[category];
        const icon = CATEGORY_ICONS[category] || '📄';
        const categoryName = CATEGORY_NAMES[category] || category.replace(/_/g, ' ').replace(/\b\w/g, c => c.toUpperCase());
        
        html += `
            <div class="section">
                <h2>
                    <span class="section-icon">${icon}</span>
                    ${categoryName}
                    <span class="field-count">${fields.length} fields</span>
                </h2>
                <div class="form-grid">
                    ${fields.map(field => generateFieldHTML(field)).join('')}
                </div>
            </div>
        `;
    });

    profileSections.innerHTML = html;

    // Populate with existing values
    populateFormValues();
}

// Generate HTML for a single field
function generateFieldHTML(field) {
    const fieldId = field.canonical_name.replace(/\./g, '_');
    const value = profileData[field.canonical_name] || '';
    const filledClass = value ? 'filled' : '';

    // Determine input type based on field_type
    let inputHTML = '';
    switch (field.field_type) {
        case 'date':
            inputHTML = `<input type="date" id="${fieldId}" name="${field.canonical_name}" value="${value}" class="${filledClass}">`;
            break;
        case 'email':
            inputHTML = `<input type="email" id="${fieldId}" name="${field.canonical_name}" value="${value}" placeholder="email@example.com" class="${filledClass}">`;
            break;
        case 'phone':
            inputHTML = `<input type="tel" id="${fieldId}" name="${field.canonical_name}" value="${value}" placeholder="(555) 123-4567" class="${filledClass}">`;
            break;
        case 'number':
            inputHTML = `<input type="number" id="${fieldId}" name="${field.canonical_name}" value="${value}" class="${filledClass}">`;
            break;
        case 'boolean':
            inputHTML = `
                <select id="${fieldId}" name="${field.canonical_name}" class="${filledClass}">
                    <option value="">Select...</option>
                    <option value="Yes" ${value === 'Yes' ? 'selected' : ''}>Yes</option>
                    <option value="No" ${value === 'No' ? 'selected' : ''}>No</option>
                </select>
            `;
            break;
        default: // text, address, etc.
            inputHTML = `<input type="text" id="${fieldId}" name="${field.canonical_name}" value="${value}" placeholder="${field.display_name}" class="${filledClass}">`;
    }

    let aliasInfo = '';
    if (field.aliases && field.aliases.length > 0) {
        const aliasPreview = field.aliases.slice(0, 3).join(', ');
        const moreCount = field.aliases.length > 3 ? ` (+${field.aliases.length - 3} more)` : '';
        aliasInfo = `<div class="field-info">Also matches: ${aliasPreview}${moreCount}</div>`;
    }

    return `
        <div class="form-group">
            <label for="${fieldId}">${field.display_name}</label>
            ${inputHTML}
            ${aliasInfo}
        </div>
    `;
}

// Populate form with existing values
function populateFormValues() {
    Object.keys(profileData).forEach(canonicalName => {
        const fieldId = canonicalName.replace(/\./g, '_');
        const input = document.getElementById(fieldId);
        if (input) {
            input.value = profileData[canonicalName];
            input.classList.add('filled');
        }
    });
}

// Handle form submission
profileForm.addEventListener('submit', async (e) => {
    e.preventDefault();
    await saveProfile();
});

// Save profile
async function saveProfile() {
    try {
        saveBtn.disabled = true;
        saveBtn.textContent = '💾 Saving...';

        // Collect all non-empty field values
        const formData = new FormData(profileForm);
        const dataToSave = {};
        
        for (const [canonicalName, value] of formData.entries()) {
            if (value && value.trim() !== '') {
                dataToSave[canonicalName] = value.trim();
            }
        }

        const fieldCount = Object.keys(dataToSave).length;

        if (fieldCount === 0) {
            showError('Please fill in at least one field');
            return;
        }

        // Use bulk save endpoint
        const response = await fetch(`/api/users/${currentUser.id}/info/bulk`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${authToken}`
            },
            body: JSON.stringify(dataToSave)
        });

        if (!response.ok) {
            throw new Error('Failed to save profile');
        }

        const result = await response.json();
        
        // Update local profile data
        profileData = dataToSave;
        
        // Update status
        profileStatus.textContent = `${result.success_count} fields saved`;
        profileStatus.style.color = '#28a745';
        
        showSuccess(`Successfully saved ${result.success_count} profile fields!`);

        // Update filled state
        document.querySelectorAll('.form-group input, .form-group select').forEach(input => {
            if (input.value && input.value.trim() !== '') {
                input.classList.add('filled');
            } else {
                input.classList.remove('filled');
            }
        });

    } catch (error) {
        console.error('Error saving profile:', error);
        showError('Failed to save profile. Please try again.');
    } finally {
        saveBtn.disabled = false;
        saveBtn.textContent = '💾 Save Profile';
    }
}

// Logout
logoutBtn.addEventListener('click', () => {
    localStorage.removeItem('auth_token');
    window.location.href = '/';
});

// Utility functions
function showError(message) {
    errorMessage.textContent = message;
    errorMessage.classList.add('show');
    successMessage.classList.remove('show');
    setTimeout(() => {
        errorMessage.classList.remove('show');
    }, 5000);
}

function showSuccess(message) {
    successMessage.textContent = message;
    successMessage.classList.add('show');
    errorMessage.classList.remove('show');
    setTimeout(() => {
        successMessage.classList.remove('show');
    }, 5000);
}
