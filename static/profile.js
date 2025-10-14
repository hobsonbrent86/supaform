// Auth State Management
let authToken = localStorage.getItem('auth_token');
let currentUser = null;

// Get DOM elements
const userEmail = document.getElementById('userEmail');
const logoutBtn = document.getElementById('logoutBtn');
const errorMessage = document.getElementById('errorMessage');
const successMessage = document.getElementById('successMessage');
const loading = document.getElementById('loading');
const profileForm = document.getElementById('profileForm');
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
        await loadProfile();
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

// Load profile data
async function loadProfile() {
    try {
        loading.classList.add('show');
        profileStatus.textContent = 'Loading...';
        
        const response = await fetch(`/api/users/${currentUser.id}/info/dict`, {
            headers: { 'Authorization': `Bearer ${authToken}` }
        });
        
        if (!response.ok) {
            throw new Error('Failed to load profile');
        }
        
        const result = await response.json();
        const profileData = result.data || {};
        
        // Populate form fields
        populateForm(profileData);
        
        const fieldCount = Object.keys(profileData).length;
        profileStatus.textContent = `${fieldCount} fields saved`;
        profileStatus.style.color = fieldCount > 0 ? '#28a745' : '#999';
        
        if (fieldCount > 0) {
            showSuccess(`Loaded ${fieldCount} profile fields`);
        }
    } catch (error) {
        console.error('Error loading profile:', error);
        showError('Failed to load profile data');
        profileStatus.textContent = 'Failed to load';
        profileStatus.style.color = '#dc3545';
    } finally {
        loading.classList.remove('show');
    }
}

// Populate form with data
function populateForm(data) {
    // Get all form inputs
    const inputs = profileForm.querySelectorAll('input, select');
    
    inputs.forEach(input => {
        const fieldName = input.name;
        if (fieldName && data[fieldName]) {
            input.value = data[fieldName];
        }
    });
}

// Get form data as object
function getFormData() {
    const formData = {};
    const inputs = profileForm.querySelectorAll('input, select');
    
    inputs.forEach(input => {
        const fieldName = input.name;
        const fieldValue = input.value.trim();
        
        // Only include non-empty fields
        if (fieldName && fieldValue) {
            formData[fieldName] = fieldValue;
        }
    });
    
    return formData;
}

// Save profile
profileForm.addEventListener('submit', async (e) => {
    e.preventDefault();
    
    try {
        saveBtn.disabled = true;
        saveBtn.textContent = '💾 Saving...';
        hideMessages();
        
        const formData = getFormData();
        const fieldNames = Object.keys(formData);
        
        if (fieldNames.length === 0) {
            showError('Please fill in at least one field');
            return;
        }
        
        // Save each field individually
        let successCount = 0;
        let failCount = 0;
        
        for (const [fieldName, fieldValue] of Object.entries(formData)) {
            try {
                const response = await fetch(`/api/users/${currentUser.id}/info`, {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                        'Authorization': `Bearer ${authToken}`
                    },
                    body: JSON.stringify({
                        field_name: fieldName,
                        field_value: fieldValue,
                        category: getCategoryForField(fieldName)
                    })
                });
                
                if (response.ok) {
                    successCount++;
                } else {
                    failCount++;
                    console.error(`Failed to save ${fieldName}`);
                }
            } catch (error) {
                failCount++;
                console.error(`Error saving ${fieldName}:`, error);
            }
        }
        
        if (successCount > 0) {
            showSuccess(`✅ Profile saved! ${successCount} fields updated.`);
            profileStatus.textContent = `${successCount} fields saved`;
            profileStatus.style.color = '#28a745';
        }
        
        if (failCount > 0) {
            showError(`⚠️ Some fields failed to save (${failCount}). Please try again.`);
        }
        
    } catch (error) {
        console.error('Error saving profile:', error);
        showError('Failed to save profile. Please try again.');
    } finally {
        saveBtn.disabled = false;
        saveBtn.textContent = '💾 Save Profile';
    }
});

// Get category for field (for organization)
function getCategoryForField(fieldName) {
    const categories = {
        personal: ['first_name', 'middle_name', 'last_name', 'date_of_birth', 'ssn', 'gender', 'marital_status', 'nationality'],
        contact: ['email', 'phone_home', 'phone_mobile', 'phone_work'],
        address: ['street_address_1', 'street_address_2', 'city', 'state', 'zip_code', 'country'],
        employment: ['company_name', 'job_title', 'department', 'employee_id', 'employment_start_date', 'annual_salary'],
        emergency: ['emergency_contact_name', 'emergency_contact_relationship', 'emergency_contact_phone'],
        medical: ['blood_type', 'allergies', 'medical_conditions', 'medications', 'insurance_provider', 'insurance_policy_number'],
        education: ['highest_degree', 'institution_name', 'graduation_year', 'major_field'],
        legal: ['drivers_license', 'passport_number', 'veteran_status', 'disability_status'],
        other: ['preferred_language', 'ethnicity']
    };
    
    for (const [category, fields] of Object.entries(categories)) {
        if (fields.includes(fieldName)) {
            return category;
        }
    }
    
    return 'other';
}

// Logout
logoutBtn.addEventListener('click', () => {
    localStorage.removeItem('auth_token');
    authToken = null;
    currentUser = null;
    window.location.href = '/';
});

// Helper functions
function showError(message) {
    errorMessage.textContent = message;
    errorMessage.classList.add('show');
    successMessage.classList.remove('show');
    
    // Auto-hide after 5 seconds
    setTimeout(() => {
        errorMessage.classList.remove('show');
    }, 5000);
}

function showSuccess(message) {
    successMessage.textContent = message;
    successMessage.classList.add('show');
    errorMessage.classList.remove('show');
    
    // Auto-hide after 5 seconds
    setTimeout(() => {
        successMessage.classList.remove('show');
    }, 5000);
}

function hideMessages() {
    errorMessage.classList.remove('show');
    successMessage.classList.remove('show');
}

