// Document Viewer State
let currentPage = 1;
let totalPages = 1;
let zoomLevel = 1.0;
let documentData = null;
let pages = []; // Array of page image data

// Get DOM elements
const canvas = document.getElementById('documentCanvas');
const ctx = canvas.getContext('2d');
const canvasWrapper = document.getElementById('canvasWrapper');
const canvasContainer = document.getElementById('canvasContainer');
const loading = document.getElementById('loading');
const documentTitle = document.getElementById('documentTitle');
const currentPageEl = document.getElementById('currentPage');
const totalPagesEl = document.getElementById('totalPages');
const prevPageBtn = document.getElementById('prevPage');
const nextPageBtn = document.getElementById('nextPage');
const zoomInBtn = document.getElementById('zoomIn');
const zoomOutBtn = document.getElementById('zoomOut');
const fitWidthBtn = document.getElementById('fitWidth');
const zoomDisplay = document.getElementById('zoomDisplay');
const downloadBtn = document.getElementById('downloadBtn');
const pageThumbnails = document.getElementById('pageThumbnails');
const statsBar = document.getElementById('statsBar');

// Initialize
init();

async function init() {
    try {
        // Try to load metadata from sessionStorage
        const storedMeta = sessionStorage.getItem('currentDocumentMeta');
        if (!storedMeta) {
            showError('No document loaded. Please upload a form first.');
            setTimeout(() => {
                window.location.href = '/';
            }, 2000);
            return;
        }
        
        documentData = JSON.parse(storedMeta);
        totalPages = documentData.pageCount || 1;
        totalPagesEl.textContent = totalPages;
        
        // Load the page blobs array from IndexedDB
        const dbRequest = indexedDB.open('SupaformDB', 1);
        
        dbRequest.onerror = () => {
            console.error('IndexedDB error:', dbRequest.error);
            showError('Failed to load document from storage');
        };
        
        dbRequest.onsuccess = () => {
            const db = dbRequest.result;
            const transaction = db.transaction(['documents'], 'readonly');
            const store = transaction.objectStore('documents');
            const getRequest = store.get('currentDocument');
            
            getRequest.onsuccess = () => {
                const pageBlobs = getRequest.result;
                if (pageBlobs && Array.isArray(pageBlobs) && pageBlobs.length > 0) {
                    console.log(`Loaded ${pageBlobs.length} page(s) from IndexedDB`);
                    loadDocument(pageBlobs);
                } else {
                    showError('Document not found in storage');
                    setTimeout(() => {
                        window.location.href = '/';
                    }, 2000);
                }
            };
            
            getRequest.onerror = () => {
                console.error('Get request error:', getRequest.error);
                showError('Failed to retrieve document');
            };
        };
    } catch (error) {
        console.error('Initialization error:', error);
        showError('Failed to load document');
    }
}

async function loadDocument(pageBlobs) {
    try {
        loading.style.display = 'block';
        canvasWrapper.style.display = 'none';

        // Set document title
        documentTitle.textContent = documentData.name || 'Filled Form';

        // Load all page images
        const imageLoadPromises = pageBlobs.map((blob, index) => {
            return new Promise((resolve, reject) => {
                const img = new Image();
                const url = URL.createObjectURL(blob);
                
                img.onload = () => {
                    console.log(`Loaded page ${index + 1}: ${img.width}x${img.height}`);
                    resolve(img);
                    // Don't revoke URL yet, we need it for rendering
                };
                
                img.onerror = () => {
                    console.error(`Failed to load page ${index + 1}`);
                    reject(new Error(`Failed to load page ${index + 1}`));
                };
                
                img.src = url;
            });
        });
        
        // Wait for all images to load
        pages = await Promise.all(imageLoadPromises);
        console.log(`Successfully loaded all ${pages.length} page(s)`);
        
        totalPages = pages.length;
        totalPagesEl.textContent = totalPages;
        
        // Show stats if available
        if (documentData.stats) {
            showStats(documentData.stats);
        }
        
        // Render first page
        renderPage(1);
        
        // Generate thumbnails
        generateThumbnails();
        
        loading.style.display = 'none';
        canvasWrapper.style.display = 'block';
        
    } catch (error) {
        console.error('Error loading document:', error);
        showError('Failed to load document pages');
    }
}

function renderPage(pageNum) {
    if (pageNum < 1 || pageNum > totalPages) return;
    
    currentPage = pageNum;
    currentPageEl.textContent = currentPage;
    
    // Update navigation buttons
    prevPageBtn.disabled = (currentPage === 1);
    nextPageBtn.disabled = (currentPage === totalPages);
    
    // Get page image
    const img = pages[pageNum - 1];
    
    // Guard: if image not loaded yet, bail out
    if (!img || !img.width) {
        console.warn('Image not loaded yet, skipping render');
        return;
    }
    
    // Calculate canvas size with zoom
    const scaledWidth = img.width * zoomLevel;
    const scaledHeight = img.height * zoomLevel;
    
    canvas.width = scaledWidth;
    canvas.height = scaledHeight;
    
    // Draw image
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    ctx.drawImage(img, 0, 0, scaledWidth, scaledHeight);
    
    // Update thumbnail selection
    updateThumbnailSelection();
    
    // Scroll to top of canvas
    canvasContainer.scrollTop = 0;
}

function updateZoom(newZoom) {
    zoomLevel = Math.max(0.25, Math.min(3.0, newZoom)); // Clamp between 25% and 300%
    zoomDisplay.textContent = `${Math.round(zoomLevel * 100)}%`;
    renderPage(currentPage);
}

function fitToWidth() {
    if (pages.length === 0) return;
    
    const img = pages[currentPage - 1];
    if (!img || !img.width) return; // Guard against unloaded image
    
    const containerWidth = canvasContainer.clientWidth - 80; // Account for padding
    const newZoom = containerWidth / img.width;
    
    updateZoom(newZoom);
}

function generateThumbnails() {
    pageThumbnails.innerHTML = '';
    
    pages.forEach((img, index) => {
        // Skip if image not loaded
        if (!img || !img.width) {
            return;
        }
        
        const pageNum = index + 1;
        const thumbDiv = document.createElement('div');
        thumbDiv.className = 'page-thumbnail' + (pageNum === 1 ? ' active' : '');
        thumbDiv.dataset.page = pageNum;
        
        // Create thumbnail canvas
        const thumbCanvas = document.createElement('canvas');
        const thumbCtx = thumbCanvas.getContext('2d');
        
        // Calculate thumbnail size (max 200px width)
        const maxWidth = 200;
        const scale = maxWidth / img.width;
        thumbCanvas.width = img.width * scale;
        thumbCanvas.height = img.height * scale;
        
        thumbCtx.drawImage(img, 0, 0, thumbCanvas.width, thumbCanvas.height);
        
        thumbDiv.appendChild(thumbCanvas);
        thumbCanvas.className = 'page-thumbnail-img';
        
        const pageLabel = document.createElement('div');
        pageLabel.className = 'page-number';
        pageLabel.textContent = `Page ${pageNum}`;
        thumbDiv.appendChild(pageLabel);
        
        thumbDiv.addEventListener('click', () => {
            renderPage(pageNum);
        });
        
        pageThumbnails.appendChild(thumbDiv);
    });
}

function updateThumbnailSelection() {
    const thumbnails = pageThumbnails.querySelectorAll('.page-thumbnail');
    thumbnails.forEach((thumb, index) => {
        if (index + 1 === currentPage) {
            thumb.classList.add('active');
        } else {
            thumb.classList.remove('active');
        }
    });
}

function showStats(stats) {
    document.getElementById('totalFields').textContent = stats.total || 0;
    document.getElementById('filledFields').textContent = stats.filled || 0;
    document.getElementById('emptyFields').textContent = stats.empty || 0;
    
    const completion = stats.total > 0 
        ? Math.round((stats.filled / stats.total) * 100) 
        : 0;
    document.getElementById('completion').textContent = `${completion}%`;
    
    statsBar.style.display = 'flex';
}

function downloadDocument() {
    if (!documentData || !documentData.imageUrl) {
        alert('No document to download');
        return;
    }
    
    // Create download link
    const link = document.createElement('a');
    link.href = documentData.imageUrl;
    link.download = documentData.name || 'filled-form.png';
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
}

function showError(message) {
    loading.innerHTML = `
        <div style="color: #dc3545; font-weight: 600;">❌ Error</div>
        <p style="margin-top: 10px;">${message}</p>
    `;
}

// Event Listeners
prevPageBtn.addEventListener('click', () => {
    if (currentPage > 1) {
        renderPage(currentPage - 1);
    }
});

nextPageBtn.addEventListener('click', () => {
    if (currentPage < totalPages) {
        renderPage(currentPage + 1);
    }
});

zoomInBtn.addEventListener('click', () => {
    updateZoom(zoomLevel + 0.25);
});

zoomOutBtn.addEventListener('click', () => {
    updateZoom(zoomLevel - 0.25);
});

fitWidthBtn.addEventListener('click', () => {
    fitToWidth();
});

downloadBtn.addEventListener('click', () => {
    downloadDocument();
});

// Keyboard shortcuts
document.addEventListener('keydown', (e) => {
    switch(e.key) {
        case 'ArrowLeft':
            if (currentPage > 1) renderPage(currentPage - 1);
            break;
        case 'ArrowRight':
            if (currentPage < totalPages) renderPage(currentPage + 1);
            break;
        case '+':
        case '=':
            updateZoom(zoomLevel + 0.25);
            break;
        case '-':
            updateZoom(zoomLevel - 0.25);
            break;
        case '0':
            updateZoom(1.0);
            break;
    }
});

// Window resize - adjust fit to width if needed
let resizeTimeout;
window.addEventListener('resize', () => {
    clearTimeout(resizeTimeout);
    resizeTimeout = setTimeout(() => {
        // Re-render current page to adjust
        renderPage(currentPage);
    }, 250);
});

