
let currentStep = 1;
let uploadedImages = [];
let presentationData = {
    topic: '',
    images: [],
    slides: []
};


const steps = document.querySelectorAll('.step');
const topicInput = document.getElementById('topicInput');
const imageInput = document.getElementById('imageInput');
const uploadArea = document.getElementById('uploadArea');
const imagePreview = document.getElementById('imagePreview');
const imageDescriptions = document.getElementById('imageDescriptions');
const loadingOverlay = document.getElementById('loadingOverlay');
const successModal = document.getElementById('successModal');


document.addEventListener('DOMContentLoaded', function() {
    initializeEventListeners();
});

function initializeEventListeners() {
    
    document.getElementById('nextBtn1').addEventListener('click', nextStep1);
    
    
    document.getElementById('backBtn2').addEventListener('click', prevStep);
    document.getElementById('nextBtn2').addEventListener('click', nextStep2);
    
    
    document.getElementById('backBtn3').addEventListener('click', prevStep);
    document.getElementById('nextBtn3').addEventListener('click', nextStep3);
    
    
    document.getElementById('backBtn4').addEventListener('click', prevStep);
    document.getElementById('generateSlidesBtn').addEventListener('click', generateSlides);
    document.getElementById('generateImageBtn').addEventListener('click', generateAIImage);
    document.getElementById('createPowerPointBtn').addEventListener('click', createPowerPoint);
    
    
    document.getElementById('downloadBtn').addEventListener('click', downloadPresentation);
    document.getElementById('newPresentationBtn').addEventListener('click', resetPresentation);
    
    
    imageInput.addEventListener('change', handleFileSelect);
    uploadArea.addEventListener('click', () => imageInput.click());
    uploadArea.addEventListener('dragover', handleDragOver);
    uploadArea.addEventListener('dragleave', handleDragLeave);
    uploadArea.addEventListener('drop', handleDrop);
}


function nextStep1() {
    const topic = topicInput.value.trim();
    if (!topic) {
        showNotification('bro u gotta put something in there fr', 'error');
        return;
    }
    
    presentationData.topic = topic;
    
    
    fetch('/api/start-presentation', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify({ topic: topic })
    })
    .then(response => response.json())
    .then(data => {
        if (data.error) {
            showNotification(data.error, 'error');
            return;
        }
        showStep(2);
    })
    .catch(error => {
        console.error('Error:', error);
        showNotification('something went wrong bro', 'error');
    });
}

function nextStep2() {
    if (uploadedImages.length === 0) {
        showNotification('bro u need at least one pic fr', 'error');
        return;
    }
    
    
    createDescriptionForms();
    showStep(3);
}

function nextStep3() {
    
    const descriptions = document.querySelectorAll('.description-item');
    let allFilled = true;
    
    descriptions.forEach((desc, index) => {
        const descriptionInput = desc.querySelector('input[placeholder*="açıklama"]');
        const purposeInput = desc.querySelector('input[placeholder*="amacı"]');
        
        if (!descriptionInput.value.trim() || !purposeInput.value.trim()) {
            allFilled = false;
        }
    });
    
    if (!allFilled) {
        showNotification('bro fill out all the descriptions fr', 'error');
        return;
    }
    
    
    saveDescriptions();
    showStep(4);
}

function prevStep() {
    if (currentStep > 1) {
        showStep(currentStep - 1);
    }
}

function showStep(stepNumber) {
    steps.forEach(step => step.classList.remove('active'));
    document.getElementById(`step${stepNumber}`).classList.add('active');
    currentStep = stepNumber;
}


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
        
        
        document.getElementById('nextBtn2').disabled = false;
        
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
        
        imagePreview.appendChild(imageItem);
    };
    reader.readAsDataURL(file);
}

function removeImage(imageId) {
    
    uploadedImages = uploadedImages.filter(img => img.imageId !== imageId);
    
    
    const imageItem = document.querySelector(`[data-image-id="${imageId}"]`);
    if (imageItem) {
        imageItem.remove();
    }
    
    
    if (uploadedImages.length === 0) {
        document.getElementById('nextBtn2').disabled = true;
    }
}

function createDescriptionForms() {
    imageDescriptions.innerHTML = '';
    
    uploadedImages.forEach((img, index) => {
        const descriptionItem = document.createElement('div');
        descriptionItem.className = 'description-item';
        
        descriptionItem.innerHTML = `
            <h4>pic ${index + 1}</h4>
            <img src="${URL.createObjectURL(img.file)}" alt="Image ${index + 1}">
            <input type="text" placeholder="what's in this pic? describe it..." 
                   data-image-id="${img.imageId}" data-type="description">
            <input type="text" placeholder="how u wanna use this pic in ur slides?" 
                   data-image-id="${img.imageId}" data-type="purpose">
        `;
        
        imageDescriptions.appendChild(descriptionItem);
    });
    
    
    document.getElementById('nextBtn3').disabled = false;
}

function saveDescriptions() {
    const descriptions = document.querySelectorAll('.description-item');
    
    descriptions.forEach((desc, index) => {
        const descriptionInput = desc.querySelector('input[data-type="description"]');
        const purposeInput = desc.querySelector('input[data-type="purpose"]');
        
        const imageId = descriptionInput.dataset.imageId;
        
        
        fetch('/api/describe-image', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                image_id: parseInt(imageId),
                description: descriptionInput.value.trim(),
                purpose: purposeInput.value.trim()
            })
        })
        .then(response => response.json())
        .then(data => {
            if (data.error) {
                console.error('Description save error:', data.error);
            }
        })
        .catch(error => {
            console.error('Error:', error);
        });
    });
}


function generateSlides() {
    showLoading(true);
    document.getElementById('generationProgress').style.display = 'block';
    
    fetch('/api/generate-slides', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        }
    })
    .then(response => response.json())
    .then(data => {
        showLoading(false);
        document.getElementById('generationProgress').style.display = 'none';
        
        if (data.error) {
            showNotification(data.error, 'error');
            return;
        }
        
        
        showSlidesPreview(data.slides);
        
        
        document.getElementById('createPowerPointBtn').style.display = 'inline-flex';
        
        showNotification('slides cooked successfully!', 'success');
    })
    .catch(error => {
        showLoading(false);
        document.getElementById('generationProgress').style.display = 'none';
        console.error('Error:', error);
        showNotification('slide generation failed bro', 'error');
    });
}

function showSlidesPreview(slides) {
    const slidesPreview = document.getElementById('slidesPreview');
    slidesPreview.style.display = 'block';
    slidesPreview.innerHTML = '<h3>ur cooked slides:</h3>';
    
    slides.forEach((slide, index) => {
        const slideItem = document.createElement('div');
        slideItem.className = 'slide-item';
        slideItem.innerHTML = `
            <h4>slide ${index + 1}: ${slide.title}</h4>
            <p>${slide.content}</p>
            <small><strong>pic usage:</strong> ${slide.image_usage}</small>
        `;
        slidesPreview.appendChild(slideItem);
    });
}

function generateAIImage() {
    const prompt = document.getElementById('aiImagePrompt').value.trim();
    
    if (!prompt) {
        showNotification('bro u gotta describe what u want fr', 'error');
        return;
    }
    
    showLoading(true);
    
    fetch('/api/generate-ai-image', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify({ prompt: prompt })
    })
    .then(response => response.json())
    .then(data => {
        showLoading(false);
        
        if (data.error) {
            showNotification(data.error, 'error');
            return;
        }
        
        showNotification('ai image description cooked!', 'success');
        
        
        const descriptionDiv = document.createElement('div');
        descriptionDiv.className = 'ai-image-result';
        descriptionDiv.innerHTML = `
            <h4>ai image description:</h4>
            <p>${data.description}</p>
            <small>${data.note}</small>
        `;
        
        document.getElementById('aiImagePrompt').value = '';
        document.querySelector('.ai-image-form').appendChild(descriptionDiv);
    })
    .catch(error => {
        showLoading(false);
        console.error('Error:', error);
        showNotification('ai image generation failed bro', 'error');
    });
}

function createPowerPoint() {
    showLoading(true);
    
    fetch('/api/create-powerpoint', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        }
    })
    .then(response => response.json())
    .then(data => {
        showLoading(false);
        
        if (data.error) {
            showNotification(data.error, 'error');
            return;
        }
        
        
        window.downloadUrl = data.download_url;
        
        
        successModal.classList.add('active');
        
        showNotification('powerpoint cooked successfully!', 'success');
    })
    .catch(error => {
        showLoading(false);
        console.error('Error:', error);
        showNotification('powerpoint generation failed bro', 'error');
    });
}

function downloadPresentation() {
    if (window.downloadUrl) {
        window.open(window.downloadUrl, '_blank');
    }
    successModal.classList.remove('active');
}

function resetPresentation() {
    
    presentationData = {
        topic: '',
        images: [],
        slides: []
    };
    uploadedImages = [];
    
    
    topicInput.value = '';
    imagePreview.innerHTML = '';
    imageDescriptions.innerHTML = '';
    document.getElementById('slidesPreview').style.display = 'none';
    document.getElementById('createPowerPointBtn').style.display = 'none';
    document.getElementById('nextBtn2').disabled = true;
    document.getElementById('nextBtn3').disabled = true;
    
    
    showStep(1);
    
    successModal.classList.remove('active');
}


function showLoading(show) {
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
            notification.style.background = '#28a745';
            break;
        case 'error':
            notification.style.background = '#dc3545';
            break;
        case 'warning':
            notification.style.background = '#ffc107';
            notification.style.color = '#333';
            break;
        default:
            notification.style.background = '#17a2b8';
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
