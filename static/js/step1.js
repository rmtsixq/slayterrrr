// Step 1: Topic Input
document.addEventListener('DOMContentLoaded', function() {
    const topicInput = document.getElementById('topicInput');
    const nextBtn = document.getElementById('nextBtn');
    const loadingOverlay = document.getElementById('loadingOverlay');
    let selectedTemplate = 'modern'; // Default template

    // Template selection
    const templateCards = document.querySelectorAll('.template-card');
    templateCards.forEach(card => {
        card.addEventListener('click', function() {
            // Remove selected class from all cards
            templateCards.forEach(c => c.classList.remove('selected'));
            // Add selected class to clicked card
            this.classList.add('selected');
            selectedTemplate = this.dataset.template;
        });
    });

    // Select first template by default
    if (templateCards.length > 0) {
        templateCards[0].classList.add('selected');
    }

    nextBtn.addEventListener('click', function() {
        const topic = topicInput.value.trim();
        if (!topic) {
            showNotification('bro u gotta put something in there fr', 'error');
            return;
        }

        showLoading(true);

        fetch('/api/start-presentation', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ 
                topic: topic,
                template: selectedTemplate
            })
        })
        .then(response => response.json())
        .then(data => {
            showLoading(false);
            if (data.error) {
                showNotification(data.error, 'error');
                return;
            }
            window.location.href = '/step2';
        })
        .catch(error => {
            showLoading(false);
            console.error('Error:', error);
            showNotification('something went wrong bro', 'error');
        });
    });
});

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
