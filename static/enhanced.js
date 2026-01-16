/* ========================================
   WebMaster AI - Enhanced Interactions
   Alzheimer's Assistant UI Enhancement
   ======================================== */

// ========================================
// Utility Functions
// ========================================

const Utils = {
  // Debounce function for performance optimization
  debounce(func, wait) {
    let timeout;
    return function executedFunction(...args) {
      const later = () => {
        clearTimeout(timeout);
        func(...args);
      };
      clearTimeout(timeout);
      timeout = setTimeout(later, wait);
    };
  },

  // Throttle function for scroll events
  throttle(func, limit) {
    let inThrottle;
    return function() {
      const args = arguments;
      const context = this;
      if (!inThrottle) {
        func.apply(context, args);
        inThrottle = true;
        setTimeout(() => inThrottle = false, limit);
      }
    };
  },

  // Show loading state
  showLoading(element) {
    if (element) {
      element.classList.add('loading');
      element.disabled = true;
    }
  },

  // Hide loading state
  hideLoading(element) {
    if (element) {
      element.classList.remove('loading');
      element.disabled = false;
    }
  },

  // Show notification
  showNotification(message, type = 'info', duration = 3000) {
    const notification = document.createElement('div');
    notification.className = `notification notification-${type}`;
    notification.innerHTML = `
      <div class="notification-content">
        <span class="notification-message">${message}</span>
        <button class="notification-close" aria-label="Close notification">&times;</button>
      </div>
    `;
    
    // Add styles
    notification.style.cssText = `
      position: fixed;
      top: 20px;
      right: 20px;
      z-index: 1060;
      background: var(--bg-panel);
      border: 1px solid var(--border-primary);
      border-radius: var(--radius-lg);
      padding: var(--space-md);
      box-shadow: var(--shadow-xl);
      backdrop-filter: blur(8px);
      transform: translateX(100%);
      transition: transform var(--transition-normal);
      max-width: 400px;
    `;

    // Set colors based on type
    const colors = {
      success: 'var(--accent-success)',
      warning: 'var(--accent-warning)',
      danger: 'var(--accent-danger)',
      info: 'var(--accent-primary)'
    };
    
    notification.style.borderLeftColor = colors[type] || colors.info;

    document.body.appendChild(notification);

    // Animate in
    requestAnimationFrame(() => {
      notification.style.transform = 'translateX(0)';
    });

    // Close button functionality
    const closeBtn = notification.querySelector('.notification-close');
    closeBtn.addEventListener('click', () => {
      Utils.hideNotification(notification);
    });

    // Auto-hide
    if (duration > 0) {
      setTimeout(() => {
        Utils.hideNotification(notification);
      }, duration);
    }

    return notification;
  },

  // Hide notification
  hideNotification(notification) {
    notification.style.transform = 'translateX(100%)';
    setTimeout(() => {
      if (notification.parentNode) {
        notification.parentNode.removeChild(notification);
      }
    }, 250);
  },

  // Format file size
  formatFileSize(bytes) {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
  },

  // Validate email
  isValidEmail(email) {
    const re = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
    return re.test(email);
  },

  // Get device type
  getDeviceType() {
    return window.innerWidth <= 768 ? 'mobile' : 'desktop';
  }
};

// ========================================
// Enhanced Form Handling
// ========================================

class FormEnhancer {
  constructor() {
    this.init();
  }

  init() {
    this.enhanceFileInputs();
    this.enhanceFormValidation();
    this.enhanceFormSubmission();
  }

  enhanceFileInputs() {
    const fileInputs = document.querySelectorAll('input[type="file"]');
    
    fileInputs.forEach(input => {
      const wrapper = input.closest('.form-file') || this.createFileWrapper(input);
      const label = wrapper.querySelector('.form-file-label');
      
      if (label) {
        // Update label on file selection
        input.addEventListener('change', (e) => {
          const file = e.target.files[0];
          if (file) {
            label.classList.add('has-file');
            label.innerHTML = `
              <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"></path>
                <polyline points="14,2 14,8 20,8"></polyline>
                <line x1="16" y1="13" x2="8" y2="13"></line>
                <line x1="16" y1="17" x2="8" y2="17"></line>
                <polyline points="10,9 9,9 8,9"></polyline>
              </svg>
              <span>${file.name}</span>
              <small>(${Utils.formatFileSize(file.size)})</small>
            `;
          } else {
            label.classList.remove('has-file');
            label.innerHTML = `
              <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"></path>
                <polyline points="7,10 12,15 17,10"></polyline>
                <line x1="12" y1="15" x2="12" y2="3"></line>
              </svg>
              <span>Choose file or drag and drop</span>
            `;
          }
        });

        // Drag and drop functionality
        label.addEventListener('dragover', (e) => {
          e.preventDefault();
          label.style.borderColor = 'var(--accent-primary)';
          label.style.background = 'var(--bg-secondary)';
        });

        label.addEventListener('dragleave', (e) => {
          e.preventDefault();
          label.style.borderColor = 'var(--border-primary)';
          label.style.background = 'var(--bg-panel)';
        });

        label.addEventListener('drop', (e) => {
          e.preventDefault();
          const files = e.dataTransfer.files;
          if (files.length > 0) {
            input.files = files;
            input.dispatchEvent(new Event('change'));
          }
          label.style.borderColor = 'var(--border-primary)';
          label.style.background = 'var(--bg-panel)';
        });
      }
    });
  }

  createFileWrapper(input) {
    const wrapper = document.createElement('div');
    wrapper.className = 'form-file';
    
    const label = document.createElement('label');
    label.className = 'form-file-label';
    label.innerHTML = `
      <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
        <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"></path>
        <polyline points="7,10 12,15 17,10"></polyline>
        <line x1="12" y1="15" x2="12" y2="3"></line>
      </svg>
      <span>Choose file or drag and drop</span>
    `;
    
    input.parentNode.insertBefore(wrapper, input);
    wrapper.appendChild(input);
    wrapper.appendChild(label);
    
    return wrapper;
  }

  enhanceFormValidation() {
    const forms = document.querySelectorAll('form');
    
    forms.forEach(form => {
      const inputs = form.querySelectorAll('input, textarea, select');
      
      inputs.forEach(input => {
        // Real-time validation
        input.addEventListener('blur', () => {
          this.validateField(input);
        });

        input.addEventListener('input', Utils.debounce(() => {
          this.validateField(input);
        }, 300));

        // Email validation
        if (input.type === 'email') {
          input.addEventListener('input', () => {
            if (input.value && !Utils.isValidEmail(input.value)) {
              this.showFieldError(input, 'Please enter a valid email address');
            } else {
              this.clearFieldError(input);
            }
          });
        }

        // Required field validation
        if (input.hasAttribute('required')) {
          input.addEventListener('blur', () => {
            if (!input.value.trim()) {
              this.showFieldError(input, 'This field is required');
            } else {
              this.clearFieldError(input);
            }
          });
        }
      });

      // Form submission validation
      form.addEventListener('submit', (e) => {
        if (!this.validateForm(form)) {
          e.preventDefault();
          Utils.showNotification('Please fix the errors before submitting', 'warning');
        }
      });
    });
  }

  validateField(input) {
    const value = input.value.trim();
    let isValid = true;
    let errorMessage = '';

    // Required validation
    if (input.hasAttribute('required') && !value) {
      isValid = false;
      errorMessage = 'This field is required';
    }

    // Email validation
    if (input.type === 'email' && value && !Utils.isValidEmail(value)) {
      isValid = false;
      errorMessage = 'Please enter a valid email address';
    }

    // File validation
    if (input.type === 'file' && input.hasAttribute('required') && !input.files.length) {
      isValid = false;
      errorMessage = 'Please select a file';
    }

    if (!isValid) {
      this.showFieldError(input, errorMessage);
    } else {
      this.clearFieldError(input);
    }

    return isValid;
  }

  validateForm(form) {
    const inputs = form.querySelectorAll('input, textarea, select');
    let isValid = true;

    inputs.forEach(input => {
      if (!this.validateField(input)) {
        isValid = false;
      }
    });

    return isValid;
  }

  showFieldError(input, message) {
    this.clearFieldError(input);
    
    const errorElement = document.createElement('div');
    errorElement.className = 'field-error';
    errorElement.textContent = message;
    errorElement.style.cssText = `
      color: var(--accent-danger);
      font-size: var(--text-xs);
      margin-top: var(--space-xs);
      display: flex;
      align-items: center;
      gap: var(--space-xs);
    `;

    input.parentNode.appendChild(errorElement);
    input.style.borderColor = 'var(--accent-danger)';
  }

  clearFieldError(input) {
    const errorElement = input.parentNode.querySelector('.field-error');
    if (errorElement) {
      errorElement.remove();
    }
    input.style.borderColor = '';
  }

  enhanceFormSubmission() {
    const forms = document.querySelectorAll('form');
    
    forms.forEach(form => {
      form.addEventListener('submit', (e) => {
        const submitBtn = form.querySelector('button[type="submit"], input[type="submit"]');
        if (submitBtn) {
          Utils.showLoading(submitBtn);
          
          // Re-enable button after 10 seconds as fallback
          setTimeout(() => {
            Utils.hideLoading(submitBtn);
          }, 10000);
        }
      });
    });
  }
}

// ========================================
// Enhanced Camera Interface
// ========================================

class CameraEnhancer {
  constructor() {
    this.video = document.getElementById('video');
    this.captureBtn = document.getElementById('capture');
    this.result = document.getElementById('result');
    this.stream = null;
    
    if (this.video && this.captureBtn) {
      this.init();
    }
  }

  async init() {
    try {
      await this.initCamera();
      this.setupEventListeners();
      this.addCameraControls();
    } catch (error) {
      this.handleCameraError(error);
    }
  }

  async initCamera() {
    try {
      this.stream = await navigator.mediaDevices.getUserMedia({ 
        video: { 
          width: { ideal: 1280 },
          height: { ideal: 720 },
          facingMode: 'user'
        } 
      });
      
      this.video.srcObject = this.stream;
      
      // Wait for video to be ready
      return new Promise((resolve) => {
        this.video.onloadedmetadata = () => {
          this.video.play();
          resolve();
        };
      });
    } catch (error) {
      throw new Error('Camera access denied or not available');
    }
  }

  setupEventListeners() {
    // Capture button
    this.captureBtn.addEventListener('click', () => {
      this.captureAndSend();
    });

    // Keyboard shortcut
    document.addEventListener('keydown', (e) => {
      if (e.key === 'c' || e.key === ' ') {
        e.preventDefault();
        this.captureAndSend();
      }
    });

    // Video click to capture
    this.video.addEventListener('click', () => {
      this.captureAndSend();
    });
  }

  addCameraControls() {
    // Add camera controls overlay
    const controls = document.createElement('div');
    controls.className = 'camera-controls';
    controls.innerHTML = `
      <div class="camera-info">
        <span class="camera-status">Camera Ready</span>
        <span class="camera-hint">Click to capture or press 'C'</span>
      </div>
    `;
    
    controls.style.cssText = `
      position: absolute;
      bottom: 20px;
      left: 20px;
      right: 20px;
      background: rgba(0, 0, 0, 0.7);
      backdrop-filter: blur(8px);
      border-radius: var(--radius-lg);
      padding: var(--space-md);
      color: white;
      display: flex;
      justify-content: space-between;
      align-items: center;
      font-size: var(--text-sm);
    `;

    const videoContainer = this.video.parentNode;
    videoContainer.style.position = 'relative';
    videoContainer.appendChild(controls);
  }

  async captureAndSend() {
    if (!this.video.videoWidth || !this.video.videoHeight) {
      Utils.showNotification('Camera not ready yet', 'warning');
      return;
    }

    Utils.showLoading(this.captureBtn);
    this.result.textContent = 'Processing...';

    try {
      const canvas = document.createElement('canvas');
      canvas.width = this.video.videoWidth;
      canvas.height = this.video.videoHeight;
      
      const ctx = canvas.getContext('2d');
      ctx.drawImage(this.video, 0, 0);

      const blob = await new Promise(resolve => {
        canvas.toBlob(resolve, 'image/jpeg', 0.9);
      });

      const formData = new FormData();
      formData.append('image', blob, 'capture.jpg');

      const response = await fetch('/recognize', {
        method: 'POST',
        body: formData
      });

      const data = await response.json();
      this.handleRecognitionResponse(data);

    } catch (error) {
      console.error('Recognition error:', error);
      this.result.textContent = 'Error recognizing face. Please try again.';
      Utils.showNotification('Recognition failed. Please try again.', 'danger');
    } finally {
      Utils.hideLoading(this.captureBtn);
    }
  }

  handleRecognitionResponse(data) {
    console.log('Server response:', data);

    if (data.status === 'found') {
      this.result.innerHTML = `
        <div class="recognition-success">
          <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="var(--accent-success)" stroke-width="2">
            <path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"></path>
            <polyline points="22,4 12,14.01 9,11.01"></polyline>
          </svg>
          <span>Hello <strong>${data.name}</strong> (${data.relation})</span>
        </div>
      `;
      
      Utils.showNotification(`Recognized: ${data.name}`, 'success');
      
      // Add success animation
      this.result.style.animation = 'pulse 0.6s ease-in-out';
      setTimeout(() => {
        this.result.style.animation = '';
      }, 600);
      
    } else if (data.status === 'not_found') {
      this.result.innerHTML = `
        <div class="recognition-unknown">
          <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="var(--accent-warning)" stroke-width="2">
            <circle cx="12" cy="12" r="10"></circle>
            <line x1="15" y1="9" x2="9" y2="15"></line>
            <line x1="9" y1="9" x2="15" y2="15"></line>
          </svg>
          <span>Face not recognized. Redirecting...</span>
        </div>
      `;
      
      Utils.showNotification('Face not recognized', 'warning');
      
      setTimeout(() => {
        window.location.href = data.redirect_url;
      }, 1500);
      
    } else {
      this.result.textContent = 'Unexpected response from server.';
      Utils.showNotification('Server error. Please try again.', 'danger');
    }
  }

  handleCameraError(error) {
    console.error('Camera error:', error);
    this.result.textContent = 'Camera access denied or not available.';
    Utils.showNotification('Camera not available', 'danger');
  }

  destroy() {
    if (this.stream) {
      this.stream.getTracks().forEach(track => track.stop());
    }
  }
}

// ========================================
// Gallery Enhancement
// ========================================

class GalleryEnhancer {
  constructor() {
    this.init();
  }

  init() {
    this.enhanceImageLoading();
    this.addImageModal();
    this.enhanceTableInteractions();
  }

  enhanceImageLoading() {
    const images = document.querySelectorAll('img[src*="/photos/"]');
    
    images.forEach(img => {
      // Add loading placeholder
      img.style.background = 'var(--bg-secondary)';
      img.style.borderRadius = 'var(--radius-lg)';
      
      // Add error handling
      img.addEventListener('error', () => {
        img.style.background = 'var(--bg-tertiary)';
        img.alt = 'Image not available';
        img.style.display = 'flex';
        img.style.alignItems = 'center';
        img.style.justifyContent = 'center';
        img.style.color = 'var(--text-muted)';
        img.style.fontSize = 'var(--text-sm)';
      });

      // Add loading animation
      img.addEventListener('load', () => {
        img.style.opacity = '0';
        img.style.transition = 'opacity var(--transition-normal)';
        requestAnimationFrame(() => {
          img.style.opacity = '1';
        });
      });
    });
  }

  addImageModal() {
    const images = document.querySelectorAll('img[src*="/photos/"]');
    
    images.forEach(img => {
      img.style.cursor = 'pointer';
      img.addEventListener('click', () => {
        this.showImageModal(img.src, img.alt);
      });
    });
  }

  showImageModal(src, alt) {
    const modal = document.createElement('div');
    modal.className = 'image-modal';
    modal.innerHTML = `
      <div class="modal-overlay">
        <div class="modal-content">
          <button class="modal-close" aria-label="Close modal">&times;</button>
          <img src="${src}" alt="${alt}" class="modal-image">
          <div class="modal-caption">${alt}</div>
        </div>
      </div>
    `;

    modal.style.cssText = `
      position: fixed;
      top: 0;
      left: 0;
      right: 0;
      bottom: 0;
      z-index: var(--z-modal);
      background: rgba(0, 0, 0, 0.9);
      display: flex;
      align-items: center;
      justify-content: center;
      opacity: 0;
      transition: opacity var(--transition-normal);
    `;

    const overlay = modal.querySelector('.modal-overlay');
    const content = modal.querySelector('.modal-content');
    const closeBtn = modal.querySelector('.modal-close');
    const modalImg = modal.querySelector('.modal-image');

    overlay.style.cssText = `
      position: relative;
      max-width: 90vw;
      max-height: 90vh;
    `;

    content.style.cssText = `
      position: relative;
      background: var(--bg-panel);
      border-radius: var(--radius-xl);
      overflow: hidden;
      box-shadow: var(--shadow-xl);
    `;

    closeBtn.style.cssText = `
      position: absolute;
      top: var(--space-md);
      right: var(--space-md);
      background: rgba(0, 0, 0, 0.7);
      color: white;
      border: none;
      border-radius: 50%;
      width: 40px;
      height: 40px;
      font-size: 20px;
      cursor: pointer;
      z-index: 1;
      display: flex;
      align-items: center;
      justify-content: center;
    `;

    modalImg.style.cssText = `
      max-width: 100%;
      max-height: 80vh;
      display: block;
    `;

    const caption = modal.querySelector('.modal-caption');
    caption.style.cssText = `
      padding: var(--space-md);
      text-align: center;
      color: var(--text-secondary);
      font-size: var(--text-sm);
    `;

    document.body.appendChild(modal);

    // Animate in
    requestAnimationFrame(() => {
      modal.style.opacity = '1';
    });

    // Close functionality
    const closeModal = () => {
      modal.style.opacity = '0';
      setTimeout(() => {
        if (modal.parentNode) {
          modal.parentNode.removeChild(modal);
        }
      }, 250);
    };

    closeBtn.addEventListener('click', closeModal);
    overlay.addEventListener('click', (e) => {
      if (e.target === overlay) {
        closeModal();
      }
    });

    document.addEventListener('keydown', (e) => {
      if (e.key === 'Escape') {
        closeModal();
      }
    });
  }

  enhanceTableInteractions() {
    const table = document.querySelector('table');
    if (!table) return;

    const rows = table.querySelectorAll('tbody tr');
    
    rows.forEach(row => {
      row.style.transition = 'all var(--transition-fast)';
      
      row.addEventListener('mouseenter', () => {
        row.style.transform = 'translateX(4px)';
        row.style.boxShadow = 'var(--shadow-md)';
      });
      
      row.addEventListener('mouseleave', () => {
        row.style.transform = 'translateX(0)';
        row.style.boxShadow = 'none';
      });
    });
  }
}

// ========================================
// SOS Enhancement
// ========================================

class SOSEnhancer {
  constructor() {
    this.init();
  }

  init() {
    this.enhanceSOSButton();
    this.addLocationServices();
  }

  enhanceSOSButton() {
    const sosBtn = document.querySelector('.btn-danger, button[onclick*="getLocation"]');
    if (!sosBtn) return;

    sosBtn.addEventListener('click', (e) => {
      e.preventDefault();
      this.handleSOSClick();
    });
  }

  async handleSOSClick() {
    const sosBtn = document.querySelector('.btn-danger, button[onclick*="getLocation"]');
    
    // Add confirmation
    if (!confirm('Are you sure you want to send an SOS alert? This will notify all your caregivers.')) {
      return;
    }

    Utils.showLoading(sosBtn);
    Utils.showNotification('Getting your location...', 'info');

    try {
      const position = await this.getCurrentPosition();
      await this.sendSOSAlert(position);
    } catch (error) {
      console.error('SOS error:', error);
      Utils.showNotification('Failed to send SOS alert. Please try again.', 'danger');
    } finally {
      Utils.hideLoading(sosBtn);
    }
  }

  getCurrentPosition() {
    return new Promise((resolve, reject) => {
      if (!navigator.geolocation) {
        reject(new Error('Geolocation not supported'));
        return;
      }

      navigator.geolocation.getCurrentPosition(
        (position) => {
          resolve({
            latitude: position.coords.latitude,
            longitude: position.coords.longitude
          });
        },
        (error) => {
          reject(error);
        },
        {
          enableHighAccuracy: true,
          timeout: 10000,
          maximumAge: 0
        }
      );
    });
  }

  async sendSOSAlert(position) {
    const location = `${position.latitude},${position.longitude}`;
    
    const formData = new FormData();
    formData.append('location', location);

    const response = await fetch('/sos', {
      method: 'POST',
      body: formData
    });

    const data = await response.json();

    if (data.status === 'success') {
      Utils.showNotification('SOS alert sent successfully!', 'success', 5000);
    } else {
      throw new Error(data.message || 'Failed to send SOS alert');
    }
  }

  addLocationServices() {
    // Add location permission request
    if ('geolocation' in navigator) {
      navigator.geolocation.getCurrentPosition(
        () => {
          console.log('Location permission granted');
        },
        () => {
          console.log('Location permission denied');
        }
      );
    }
  }
}

// ========================================
// Initialize Everything
// ========================================

document.addEventListener('DOMContentLoaded', () => {
  // Initialize all enhancers
  new FormEnhancer();
  new CameraEnhancer();
  new GalleryEnhancer();
  new SOSEnhancer();

  // Add page transition animations
  document.body.classList.add('animate-fade-in');

  // Add scroll animations
  const observerOptions = {
    threshold: 0.1,
    rootMargin: '0px 0px -50px 0px'
  };

  const observer = new IntersectionObserver((entries) => {
    entries.forEach(entry => {
      if (entry.isIntersecting) {
        entry.target.style.opacity = '1';
        entry.target.style.transform = 'translateY(0)';
      }
    });
  }, observerOptions);

  // Observe cards and sections
  document.querySelectorAll('.card, .grid > *').forEach(el => {
    el.style.opacity = '0';
    el.style.transform = 'translateY(20px)';
    el.style.transition = 'all var(--transition-slow)';
    observer.observe(el);
  });

  // Add keyboard navigation
  document.addEventListener('keydown', (e) => {
    // Escape key to close modals
    if (e.key === 'Escape') {
      const modals = document.querySelectorAll('.image-modal');
      modals.forEach(modal => {
        const closeBtn = modal.querySelector('.modal-close');
        if (closeBtn) closeBtn.click();
      });
    }
  });

  console.log('WebMaster AI - Enhanced UI initialized successfully!');
});

// ========================================
// Export for potential module usage
// ========================================

if (typeof module !== 'undefined' && module.exports) {
  module.exports = { Utils, FormEnhancer, CameraEnhancer, GalleryEnhancer, SOSEnhancer };
}
