
let uploadedImages = [];

document.addEventListener('DOMContentLoaded', function() {
    const imageInput = document.getElementById('imageInput');
    const uploadArea = document.getElementById('uploadArea');
    const imagePreview = document.getElementById('imagePreview');
    const backBtn = document.getElementById('backBtn');
    const skipBtn = document.getElementById('skipBtn');
    const nextBtn = document.getElementById('nextBtn');
    const loadingOverlay = document.getElementById('loadingOverlay');

    
    imageInput.addEventListener('change', handleFileSelect);
    uploadArea.addEventListener('click', () => imageInput.click());
    uploadArea.addEventListener('dragover', handleDragOver);
    uploadArea.addEventListener('dragleave', handleDragLeave);
    uploadArea.addEventListener('drop', handleDrop);

    backBtn.addEventListener('click', () => {
        window.location.href = '/';
    });

    skipBtn.addEventListener('click', () => {
        window.location.href = '/step3';
    });

    nextBtn.addEventListener('click', () => {
        window.location.href = '/step3';
    });
});

function handleFileSelect(event) {
    const files = Array.from(event.target.files);
    processFiles(files);
}

function handleDragOver(event) {
    event.preventDefault();
    uploadArea.classList.add('dragover');
}

function handleDragLeave(event) {
    event.preventDefault();
    uploadArea.classList.remove('dragover');
}

function handleDrop(event) {
    event.preventDefault();
    uploadArea.classList.remove('dragover');
    const files = Array.from(event.dataTransfer.files);
    processFiles(files);
}

function processFiles(files) {
    const imageFiles = files.filter(file => file.type.startsWith('image/'));
    
    if (imageFiles.length === 0) {
        showNotification('bro only images allowed fr', 'error');
        return;
    }
    
    imageFiles.forEach(file => {
        if (file.size > 16 * 1024 * 1024) {
            showNotification(`${file.name} is too big bro, max 16MB`, 'error');
            return;
        }
        uploadImage(file);
    });
}

function uploadImage(file) {
    const formData = new FormData();
    formData.append('image', file);
    
    showLoading(true);
    
    fetch('/api/upload-image', {
        method: 'POST',
        body: formData
    })
    .then(response => response.json())
    .then(data => {
        showLoading(false);
        if (data.error) {
            showNotification(data.error, 'error');
            return;
        }
        
        uploadedImages.push({
            file: file,
            filename: data.filename,
            imageId: data.image_id
        });
        
        showImagePreview(file, data.image_id);
        document.getElementById('nextBtn').disabled = false;
        showNotification('pic uploaded successfully!', 'success');
    })
    .catch(error => {
        showLoading(false);
        console.error('Error:', error);
        showNotification('pic upload failed bro', 'error');
    });
}

function showImagePreview(file, imageId) {
    const reader = new FileReader();
    reader.onload = function(e) {
        const imageItem = document.createElement('div');
        imageItem.className = 'image-item';
        imageItem.dataset.imageId = imageId;
        
        imageItem.innerHTML = `
            <img src="${e.target.result}" alt="Uploaded image">
            <button class="remove-btn" onclick="removeImage(${imageId})">
                ×
            </button>
        `;
        
        document.getElementById('imagePreview').appendChild(imageItem);
    };
    reader.readAsDataURL(file);
}

function removeImage(imageId) {
    uploadedImages = uploadedImages.filter(img => img.imageId !== imageId);
    const imageItem = document.querySelector(`[data-image-id="${imageId}"]`);
    if (imageItem) {
        imageItem.remove();
    }
    
    // Keep next button enabled even with no images (optional step)
    // document.getElementById('nextBtn').disabled = uploadedImages.length === 0;
}

function showLoading(show) {
    const loadingOverlay = document.getElementById('loadingOverlay');
    if (show) {
        loadingOverlay.classList.add('active');
    } else {
        loadingOverlay.classList.remove('active');
    }
}

function showNotification(message, type = 'info') {
    const notification = document.createElement('div');
    notification.className = `notification notification-${type}`;
    notification.textContent = message;
    
    notification.style.cssText = `
        position: fixed;
        top: 20px;
        right: 20px;
        padding: 15px 20px;
        border-radius: 8px;
        color: white;
        font-weight: 500;
        z-index: 1001;
        animation: slideIn 0.3s ease;
    `;
    
    switch(type) {
        case 'success':
            notification.style.background = '#00ff00';
            notification.style.color = '#000000';
            break;
        case 'error':
            notification.style.background = '#ff0000';
            break;
        case 'warning':
            notification.style.background = '#ffff00';
            notification.style.color = '#000000';
            break;
        default:
            notification.style.background = '#666666';
    }
    
    document.body.appendChild(notification);
    
    setTimeout(() => {
        notification.style.animation = 'slideOut 0.3s ease';
        setTimeout(() => {
            if (notification.parentNode) {
                notification.parentNode.removeChild(notification);
            }
        }, 300);
    }, 3000);
}

const style = document.createElement('style');
style.textContent = `
    @keyframes slideIn {
        from { transform: translateX(100%); opacity: 0; }
        to { transform: translateX(0); opacity: 1; }
    }
    
    @keyframes slideOut {
        from { transform: translateX(0); opacity: 1; }
        to { transform: translateX(100%); opacity: 0; }
    }
`;
document.head.appendChild(style);


