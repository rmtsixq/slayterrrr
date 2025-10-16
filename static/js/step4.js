
document.addEventListener('DOMContentLoaded', function() {
    const backBtn = document.getElementById('backBtn');
    const generateSlidesBtn = document.getElementById('generateSlidesBtn');
    const generateImageBtn = document.getElementById('generateImageBtn');
    const createPowerPointBtn = document.getElementById('createPowerPointBtn');
    const downloadBtn = document.getElementById('downloadBtn');
    const newPresentationBtn = document.getElementById('newPresentationBtn');
    const successModal = document.getElementById('successModal');

    backBtn.addEventListener('click', () => {
        window.location.href = '/step3';
    });

    generateSlidesBtn.addEventListener('click', generateSlides);
    generateImageBtn.addEventListener('click', generateAIImage);
    createPowerPointBtn.addEventListener('click', createPowerPoint);
    downloadBtn.addEventListener('click', downloadPresentation);
    newPresentationBtn.addEventListener('click', resetPresentation);
});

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
        
        
        if (data.download_url) {
            showDownloadButtons(data);
            
            
            setTimeout(() => {
                if (data.view_url) {
                    window.open(data.view_url, '_blank');
                }
            }, 2000);
        }
        
        showNotification('slides cooked successfully! viewer açılıyor...', 'success');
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

function showDownloadButtons(data) {
    const buttonContainer = document.createElement('div');
    buttonContainer.className = 'download-buttons';
    buttonContainer.style.cssText = `
        text-align: center;
        margin: 20px 0;
        padding: 20px;
        background: rgba(255, 255, 255, 0.1);
        border-radius: 15px;
    `;
    
    buttonContainer.innerHTML = `
        <h3 style="color: #ff6b6b; margin-bottom: 15px;">🎯 Sunumun Hazır!</h3>
        <p style="color: #ccc; margin-bottom: 15px;">✨ Viewer otomatik açılacak...</p>
        <button onclick="downloadPresentation('${data.download_url}')" 
                style="background: linear-gradient(45deg, #ff6b6b, #ff8e8e); color: white; border: none; padding: 15px 30px; border-radius: 25px; font-size: 16px; cursor: pointer; margin: 10px; transition: all 0.3s ease;">
            📥 Sunumu İndir
        </button>
        <button onclick="viewPresentation('${data.view_url}')" 
                style="background: linear-gradient(45deg, #4ecdc4, #44a08d); color: white; border: none; padding: 15px 30px; border-radius: 25px; font-size: 16px; cursor: pointer; margin: 10px; transition: all 0.3s ease;">
            👀 Sunumu Görüntüle
        </button>
    `;
    
    const slidesPreview = document.getElementById('slidesPreview');
    slidesPreview.appendChild(buttonContainer);
}

function downloadPresentation(url) {
    window.open(url, '_blank');
}

function viewPresentation(url) {
    window.open(url, '_blank');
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
    window.location.href = '/';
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
