
document.addEventListener('DOMContentLoaded', function() {
    const backBtn = document.getElementById('backBtn');
    const nextBtn = document.getElementById('nextBtn');
    const imageDescriptions = document.getElementById('imageDescriptions');

    backBtn.addEventListener('click', () => {
        window.location.href = '/step2';
    });

    nextBtn.addEventListener('click', () => {
        const descriptions = document.querySelectorAll('.description-item');
        let allFilled = true;
        
        descriptions.forEach((desc, index) => {
            const descriptionInput = desc.querySelector('input[placeholder*="what\'s in this pic"]');
            const purposeInput = desc.querySelector('input[placeholder*="how u wanna use"]');
            
            if (!descriptionInput.value.trim() || !purposeInput.value.trim()) {
                allFilled = false;
            }
        });
        
        if (!allFilled) {
            showNotification('bro fill out all the descriptions fr', 'error');
            return;
        }
        
        saveDescriptions();
        window.location.href = '/step4';
    });

    // Load images and create description forms
    loadImagesAndCreateForms();
});

function loadImagesAndCreateForms() {
    // Get images from session/localStorage or make API call
    fetch('/api/get-images')
    .then(response => response.json())
    .then(data => {
        if (data.images) {
            createDescriptionForms(data.images);
        }
    })
    .catch(error => {
        console.error('Error loading images:', error);
        // Fallback: create empty forms
        createDescriptionForms([]);
    });
}

function createDescriptionForms(images) {
    const imageDescriptions = document.getElementById('imageDescriptions');
    imageDescriptions.innerHTML = '';
    
    images.forEach((img, index) => {
        const descriptionItem = document.createElement('div');
        descriptionItem.className = 'description-item';
        
        descriptionItem.innerHTML = `
            <h4>pic ${index + 1}</h4>
            <img src="/uploads/${img.filename}" alt="Image ${index + 1}">
            <input type="text" placeholder="what's in this pic? describe it..." 
                   data-image-id="${img.imageId}" data-type="description">
            <input type="text" placeholder="how u wanna use this pic in ur slides?" 
                   data-image-id="${img.imageId}" data-type="purpose">
        `;
        
        imageDescriptions.appendChild(descriptionItem);
    });
    
    document.getElementById('nextBtn').disabled = false;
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


