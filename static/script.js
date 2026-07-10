// Auth State Management
let authToken = localStorage.getItem('auth_token');
let currentUser = null;

// Get DOM elements
const authSection = document.getElementById('authSection');
const appSection = document.getElementById('appSection');
const authHeader = document.getElementById('authHeader');
const userEmail = document.getElementById('userEmail');
const userAvatar = document.getElementById('userAvatar');
const logoutBtn = document.getElementById('logoutBtn');
const errorMessage = document.getElementById('errorMessage');
const successMessage = document.getElementById('successMessage');

// Auth tabs
const authTabs = document.querySelectorAll('.auth-tab');
const authForms = document.querySelectorAll('.auth-form');

// Auth forms
const loginForm = document.getElementById('loginForm');
const signupForm = document.getElementById('signupForm');
const loginBtn = document.getElementById('loginBtn');
const signupBtn = document.getElementById('signupBtn');

// App elements
const formUpload = document.getElementById('formUpload');
const fileName = document.getElementById('fileName');
const submitBtn = document.getElementById('submitBtn');
const resultSection = document.getElementById('resultSection');
const resultImage = document.getElementById('resultImage');
const loading = document.getElementById('loading');

// Tier elements
const tierCards = document.querySelectorAll('.tier-card');
const tierResults = document.getElementById('tierResults');
const resultTierUsed = document.getElementById('resultTierUsed');
const resultCoverage = document.getElementById('resultCoverage');
const resultFieldsFilled = document.getElementById('resultFieldsFilled');
const resultCost = document.getElementById('resultCost');
const upgradePrompt = document.getElementById('upgradePrompt');
const upgradeMessage = document.getElementById('upgradeMessage');
const upgradeBtn = document.getElementById('upgradeBtn');

let selectedTier = 'auto';

// Initialize app
init();

async function init() {
    // Check if user is already logged in
    if (authToken) {
        try {
            await loadCurrentUser();
            showApp();
        } catch (error) {
            // Token is invalid, clear it
            localStorage.removeItem('auth_token');
            authToken = null;
            showAuth();
        }
    } else {
        showAuth();
    }
}

// Auth Tab Switching
authTabs.forEach(tab => {
    tab.addEventListener('click', () => {
        const tabName = tab.dataset.tab;
        
        // Update active tab
        authTabs.forEach(t => t.classList.remove('active'));
        tab.classList.add('active');
        
        // Show corresponding form
        authForms.forEach(form => {
            form.classList.remove('active');
            if (form.id === `${tabName}Form`) {
                form.classList.add('active');
            }
        });
    });
});

// Login Form
loginForm.addEventListener('submit', async (e) => {
    e.preventDefault();
    
    const email = document.getElementById('loginEmail').value;
    const password = document.getElementById('loginPassword').value;
    
    try {
        loginBtn.disabled = true;
        loginBtn.textContent = 'Logging in...';
        hideMessages();
        
        const response = await fetch('/api/auth/signin', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ email, password })
        });
        
        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.detail || 'Login failed');
        }
        
        const data = await response.json();
        authToken = data.session.access_token;
        localStorage.setItem('auth_token', authToken);
        currentUser = data.user;
        
        showSuccess('Login successful!');
        setTimeout(() => {
            showApp();
        }, 1000);
        
    } catch (error) {
        showError(error.message);
    } finally {
        loginBtn.disabled = false;
        loginBtn.textContent = 'Login';
    }
});

// Signup Form
signupForm.addEventListener('submit', async (e) => {
    e.preventDefault();
    
    const name = document.getElementById('signupName').value;
    const email = document.getElementById('signupEmail').value;
    const password = document.getElementById('signupPassword').value;
    
    try {
        signupBtn.disabled = true;
        signupBtn.textContent = 'Creating account...';
        hideMessages();
        
        const response = await fetch('/api/auth/signup', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ email, password, name })
        });
        
        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.detail || 'Signup failed');
        }
        
        const data = await response.json();
        
        if (data.session) {
            authToken = data.session.access_token;
            localStorage.setItem('auth_token', authToken);
            currentUser = data.user;
            
            showSuccess('Account created successfully!');
            setTimeout(() => {
                showApp();
            }, 1000);
        } else {
            showSuccess('Account created! Please check your email to verify.');
        }
        
    } catch (error) {
        showError(error.message);
    } finally {
        signupBtn.disabled = false;
        signupBtn.textContent = 'Sign Up';
    }
});

// Logout
logoutBtn.addEventListener('click', () => {
    localStorage.removeItem('auth_token');
    authToken = null;
    currentUser = null;
    showAuth();
    showSuccess('Logged out successfully');
});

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
    updateUserDisplay();
}

// Update user display
function updateUserDisplay() {
    if (currentUser) {
        userEmail.textContent = currentUser.email;
        const initial = currentUser.email[0].toUpperCase();
        userAvatar.textContent = initial;
        
        // Show/hide admin features based on role
        const adminBtn = document.querySelector('a[href="/static/admin.html"]');
        const templatesBtn = document.querySelector('a[href="/static/templates.html"]');
        const isAdmin = currentUser.role === 'admin' || currentUser.role === 'superadmin';
        
        if (adminBtn) {
            adminBtn.style.display = isAdmin ? 'inline-block' : 'none';
        }
        if (templatesBtn) {
            templatesBtn.style.display = isAdmin ? 'inline-block' : 'none';
        }
    }
}

// Show auth section
function showAuth() {
    authSection.classList.add('show');
    appSection.classList.remove('show');
    authHeader.classList.remove('show');
}

// Show app section
function showApp() {
    authSection.classList.remove('show');
    appSection.classList.add('show');
    authHeader.classList.add('show');
    updateUserDisplay();
}

// Tier selection
tierCards.forEach(card => {
    card.addEventListener('click', () => {
        // Remove selected from all cards
        tierCards.forEach(c => c.classList.remove('selected'));
        
        // Add selected to clicked card
        card.classList.add('selected');
        
        // Update selected tier
        selectedTier = card.dataset.tier;
        console.log(`Selected tier: ${selectedTier}`);
        
        // Hide results when changing tier
        tierResults.classList.remove('show');
    });
});

// Handle file selection
formUpload.addEventListener('change', (e) => {
    const file = e.target.files[0];
    if (file) {
        fileName.textContent = file.name;
        submitBtn.disabled = false;
        resultSection.classList.remove('show');
        hideMessages();
    } else {
        fileName.textContent = 'No file chosen';
        submitBtn.disabled = true;
    }
});

// Handle form submission
submitBtn.addEventListener('click', async () => {
    const file = formUpload.files[0];
    
    if (!file) {
        showError('Please select a file first');
        return;
    }

    const formData = new FormData();
    formData.append('file', file);

    try {
        submitBtn.disabled = true;
        loading.classList.add('show');
        resultSection.classList.remove('show');
        tierResults.classList.remove('show');
        hideMessages();

        // Build URL with tier parameter
        const url = `/api/fill-form?tier=${selectedTier}`;
        console.log(`Submitting with tier: ${selectedTier}`);

        // Send with auth token
        const response = await fetch(url, {
            method: 'POST',
            headers: {
                'Authorization': `Bearer ${authToken}`
            },
            body: formData
        });

        if (response.status === 401) {
            // Token expired, logout
            showError('Session expired. Please log in again.');
            setTimeout(() => {
                localStorage.removeItem('auth_token');
                authToken = null;
                showAuth();
            }, 2000);
            return;
        }

        if (!response.ok) {
            const errorData = await response.json();
            throw new Error(errorData.detail || 'Failed to process form');
        }

        // Backend now returns JSON with array of base64 pages and tier info
        const data = await response.json();
        const { pages, stats, filename, tier } = data;
        
        console.log(`Received ${pages.length} page(s) from backend`);
        console.log(`Tier info:`, tier);
        
        // Display tier results
        if (tier) {
            displayTierResults(tier);
        }
        
        // Convert base64 pages to blobs
        const pageBlobs = pages.map(base64Page => {
            const binaryString = atob(base64Page);
            const bytes = new Uint8Array(binaryString.length);
            for (let i = 0; i < binaryString.length; i++) {
                bytes[i] = binaryString.charCodeAt(i);
            }
            return new Blob([bytes], { type: 'image/png' });
        });
        
        // Store metadata
        const metadata = {
            name: filename,
            uploadedAt: new Date().toISOString(),
            stats: stats,
            pageCount: pages.length
        };
        
        // Open IndexedDB
        const dbRequest = indexedDB.open('SupaformDB', 1);
        
        dbRequest.onerror = () => {
            console.error('IndexedDB error:', dbRequest.error);
            showError('Failed to store document. Try a smaller file.');
            loading.classList.remove('show');
            submitBtn.disabled = false;
        };
        
        dbRequest.onupgradeneeded = (event) => {
            const db = event.target.result;
            if (!db.objectStoreNames.contains('documents')) {
                db.createObjectStore('documents');
            }
        };
        
        dbRequest.onsuccess = () => {
            const db = dbRequest.result;
            const transaction = db.transaction(['documents'], 'readwrite');
            const store = transaction.objectStore('documents');
            
            // Store array of page blobs
            store.put(pageBlobs, 'currentDocument');
            
            transaction.oncomplete = () => {
                // Store metadata in sessionStorage
                sessionStorage.setItem('currentDocumentMeta', JSON.stringify(metadata));
                
                // Redirect to document viewer
                window.location.href = '/static/document-viewer.html';
            };
            
            transaction.onerror = () => {
                console.error('Transaction error:', transaction.error);
                showError('Failed to store document');
                loading.classList.remove('show');
                submitBtn.disabled = false;
            };
        };

    } catch (error) {
        console.error('Error:', error);
        showError(error.message || 'An error occurred while processing the form');
        loading.classList.remove('show');
        submitBtn.disabled = false;
    }
});

// Display tier results
function displayTierResults(tierInfo) {
    // Update tier stats
    resultTierUsed.textContent = tierInfo.used.toUpperCase();
    resultCoverage.textContent = `${tierInfo.coverage.toFixed(1)}%`;
    resultFieldsFilled.textContent = `${tierInfo.metadata?.filled_fields || 0} / ${tierInfo.metadata?.total_fields || 0}`;
    resultCost.textContent = tierInfo.cost > 0 ? `$${tierInfo.cost.toFixed(4)}` : 'FREE';
    
    // Show upgrade prompt if available
    if (tierInfo.upgrade_available && tierInfo.upgrade_message) {
        upgradeMessage.textContent = tierInfo.upgrade_message;
        upgradePrompt.style.display = 'block';
    } else {
        upgradePrompt.style.display = 'none';
    }
    
    // Show tier results
    tierResults.classList.add('show');
    
    console.log('Tier results displayed:', tierInfo);
}

// Handle upgrade button click
upgradeBtn.addEventListener('click', () => {
    // Determine which tier to upgrade to
    const currentTier = selectedTier;
    
    if (currentTier === 'free') {
        // Suggest premium
        tierCards.forEach(card => {
            if (card.dataset.tier === 'premium') {
                card.click();
            }
        });
        showSuccess('Upgraded to Premium tier! Upload your form again to use it.');
    } else if (currentTier === 'auto') {
        // Suggest premium explicitly
        tierCards.forEach(card => {
            if (card.dataset.tier === 'premium') {
                card.click();
            }
        });
        showSuccess('Switched to Premium tier! Upload your form again to use it.');
    }
    
    // Scroll to top
    window.scrollTo({ top: 0, behavior: 'smooth' });
});

// Helper functions
function showError(message) {
    errorMessage.textContent = message;
    errorMessage.classList.add('show');
    successMessage.classList.remove('show');
}

function showSuccess(message) {
    successMessage.textContent = message;
    successMessage.classList.add('show');
    errorMessage.classList.remove('show');
}

function hideMessages() {
    errorMessage.classList.remove('show');
    successMessage.classList.remove('show');
}
