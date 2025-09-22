// ===== MAIN JAVASCRIPT FILE =====
// تنظیمات اصلی و توابع عمومی برای سیستم تست شخصیت

// ===== GLOBAL VARIABLES =====
let currentQuestionIndex = 0;
let quizData = {};
let userAnswers = [];
let quizTimer = null;
let startTime = null;

// ===== UTILITY FUNCTIONS =====

/**
 * تابع برای نمایش پیام‌های toast
 */
function showToast(message, type = 'info', duration = 3000) {
    // حذف toast قبلی اگر وجود دارد
    const existingToast = document.querySelector('.toast-notification');
    if (existingToast) {
        existingToast.remove();
    }

    // ایجاد المان toast
    const toast = document.createElement('div');
    toast.className = `toast-notification alert alert-${type}`;
    toast.style.cssText = `
        position: fixed;
        top: 20px;
        right: 20px;
        z-index: 9999;
        min-width: 300px;
        max-width: 500px;
        padding: 15px 20px;
        border-radius: 8px;
        box-shadow: 0 4px 12px rgba(0,0,0,0.15);
        transform: translateX(100%);
        transition: transform 0.3s ease-in-out;
        direction: rtl;
        text-align: right;
    `;
    
    toast.innerHTML = `
        <div class="d-flex align-items-center">
            <i class="fas fa-${getToastIcon(type)} me-2"></i>
            <span>${message}</span>
            <button type="button" class="btn-close ms-auto" onclick="this.parentElement.parentElement.remove()"></button>
        </div>
    `;

    document.body.appendChild(toast);

    // انیمیشن نمایش
    setTimeout(() => {
        toast.style.transform = 'translateX(0)';
    }, 100);

    // حذف خودکار
    setTimeout(() => {
        toast.style.transform = 'translateX(100%)';
        setTimeout(() => {
            if (toast.parentElement) {
                toast.remove();
            }
        }, 300);
    }, duration);
}

/**
 * تابع برای دریافت آیکون toast بر اساس نوع
 */
function getToastIcon(type) {
    const icons = {
        'success': 'check-circle',
        'danger': 'exclamation-triangle',
        'warning': 'exclamation-circle',
        'info': 'info-circle',
        'primary': 'star'
    };
    return icons[type] || 'info-circle';
}

/**
 * تابع برای نمایش loading spinner
 */
function showLoading(element, text = 'در حال بارگذاری...') {
    if (typeof element === 'string') {
        element = document.querySelector(element);
    }
    
    if (element) {
        element.innerHTML = `
            <div class="text-center p-4">
                <div class="spinner-border text-primary mb-3" role="status">
                    <span class="visually-hidden">Loading...</span>
                </div>
                <p class="text-muted">${text}</p>
            </div>
        `;
    }
}

/**
 * تابع برای مخفی کردن loading
 */
function hideLoading(element) {
    if (typeof element === 'string') {
        element = document.querySelector(element);
    }
    
    if (element) {
        element.innerHTML = '';
    }
}

/**
 * تابع برای ارسال درخواست AJAX
 */
async function makeRequest(url, options = {}) {
    const defaultOptions = {
        method: 'GET',
        headers: {
            'Content-Type': 'application/json',
            'X-CSRFToken': getCsrfToken()
        }
    };

    const finalOptions = { ...defaultOptions, ...options };

    try {
        const response = await fetch(url, finalOptions);
        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.message || 'خطا در ارتباط با سرور');
        }

        return data;
    } catch (error) {
        console.error('Request error:', error);
        showToast(error.message || 'خطا در ارتباط با سرور', 'danger');
        throw error;
    }
}

/**
 * تابع برای دریافت CSRF token
 */
function getCsrfToken() {
    const token = document.querySelector('[name=csrfmiddlewaretoken]');
    return token ? token.value : '';
}

/**
 * تابع برای فرمت کردن زمان
 */
function formatTime(seconds) {
    const minutes = Math.floor(seconds / 60);
    const remainingSeconds = seconds % 60;
    return `${minutes.toString().padStart(2, '0')}:${remainingSeconds.toString().padStart(2, '0')}`;
}

/**
 * تابع برای محاسبه درصد پیشرفت
 */
function calculateProgress(current, total) {
    return Math.round((current / total) * 100);
}

// ===== QUIZ FUNCTIONALITY =====

/**
 * شروع تست شخصیت
 */
async function startQuiz() {
    try {
        showLoading('#quiz-container', 'در حال آماده‌سازی تست...');
        
        const response = await makeRequest('/api/quiz/start/', {
            method: 'POST'
        });

        quizData = response;
        currentQuestionIndex = 0;
        userAnswers = [];
        startTime = new Date();

        // نمایش اولین سوال
        displayQuestion();
        
        // شروع تایمر
        startQuizTimer();
        
        showToast('تست شخصیت با موفقیت شروع شد!', 'success');
        
    } catch (error) {
        console.error('Error starting quiz:', error);
        showToast('خطا در شروع تست. لطفاً دوباره تلاش کنید.', 'danger');
    }
}

/**
 * نمایش سوال فعلی
 */
function displayQuestion() {
    const container = document.getElementById('quiz-container');
    const question = quizData.questions[currentQuestionIndex];
    
    if (!question) {
        finishQuiz();
        return;
    }

    const progress = calculateProgress(currentQuestionIndex + 1, quizData.questions.length);
    
    container.innerHTML = `
        <div class="card animate-fadeInUp">
            <div class="card-header">
                <div class="d-flex justify-content-between align-items-center">
                    <h5 class="mb-0">سوال ${currentQuestionIndex + 1} از ${quizData.questions.length}</h5>
                    <span class="badge bg-primary">${progress}%</span>
                </div>
                <div class="progress mt-2">
                    <div class="progress-bar progress-bar-animated" style="width: ${progress}%"></div>
                </div>
            </div>
            <div class="card-body">
                <h4 class="question-text mb-4">${question.text}</h4>
                <div class="answers-container">
                    ${question.answers.map((answer, index) => `
                        <div class="answer-option mb-3">
                            <input type="radio" 
                                   id="answer_${index}" 
                                   name="question_answer" 
                                   value="${answer.id}"
                                   class="form-check-input me-2">
                            <label for="answer_${index}" class="form-check-label answer-label">
                                ${answer.text}
                            </label>
                        </div>
                    `).join('')}
                </div>
            </div>
            <div class="card-footer">
                <div class="d-flex justify-content-between">
                    <button type="button" 
                            class="btn btn-outline-secondary" 
                            onclick="previousQuestion()"
                            ${currentQuestionIndex === 0 ? 'disabled' : ''}>
                        <i class="fas fa-arrow-right me-2"></i>
                        سوال قبلی
                    </button>
                    <button type="button" 
                            class="btn btn-primary" 
                            onclick="nextQuestion()">
                        ${currentQuestionIndex === quizData.questions.length - 1 ? 'اتمام تست' : 'سوال بعدی'}
                        <i class="fas fa-arrow-left ms-2"></i>
                    </button>
                </div>
            </div>
        </div>
    `;

    // اضافه کردن event listener برای انتخاب پاسخ
    const answerInputs = container.querySelectorAll('input[name="question_answer"]');
    answerInputs.forEach(input => {
        input.addEventListener('change', function() {
            // فعال کردن دکمه بعدی
            const nextBtn = container.querySelector('.btn-primary');
            nextBtn.disabled = false;
            
            // اضافه کردن کلاس selected به label
            container.querySelectorAll('.answer-label').forEach(label => {
                label.classList.remove('selected');
            });
            this.nextElementSibling.classList.add('selected');
        });
    });

    // بازیابی پاسخ قبلی اگر وجود دارد
    if (userAnswers[currentQuestionIndex]) {
        const savedAnswer = userAnswers[currentQuestionIndex];
        const savedInput = container.querySelector(`input[value="${savedAnswer.answer_id}"]`);
        if (savedInput) {
            savedInput.checked = true;
            savedInput.nextElementSibling.classList.add('selected');
        }
    }
}

/**
 * رفتن به سوال بعدی
 */
function nextQuestion() {
    const selectedAnswer = document.querySelector('input[name="question_answer"]:checked');
    
    if (!selectedAnswer) {
        showToast('لطفاً یکی از گزینه‌ها را انتخاب کنید.', 'warning');
        return;
    }

    // ذخیره پاسخ
    userAnswers[currentQuestionIndex] = {
        question_id: quizData.questions[currentQuestionIndex].id,
        answer_id: parseInt(selectedAnswer.value)
    };

    // رفتن به سوال بعدی یا اتمام تست
    if (currentQuestionIndex < quizData.questions.length - 1) {
        currentQuestionIndex++;
        displayQuestion();
    } else {
        finishQuiz();
    }
}

/**
 * رفتن به سوال قبلی
 */
function previousQuestion() {
    if (currentQuestionIndex > 0) {
        currentQuestionIndex--;
        displayQuestion();
    }
}

/**
 * اتمام تست و ارسال پاسخ‌ها
 */
async function finishQuiz() {
    try {
        showLoading('#quiz-container', 'در حال پردازش نتایج...');
        
        const endTime = new Date();
        const duration = Math.floor((endTime - startTime) / 1000);

        const response = await makeRequest('/api/quiz/submit/', {
            method: 'POST',
            body: JSON.stringify({
                session_id: quizData.session_id,
                answers: userAnswers,
                duration: duration
            })
        });

        // توقف تایمر
        if (quizTimer) {
            clearInterval(quizTimer);
        }

        // هدایت به صفحه نتایج
        window.location.href = `/quiz/results/${response.result_id}/`;
        
    } catch (error) {
        console.error('Error finishing quiz:', error);
        showToast('خطا در ارسال پاسخ‌ها. لطفاً دوباره تلاش کنید.', 'danger');
    }
}

/**
 * شروع تایمر تست
 */
function startQuizTimer() {
    const timerElement = document.getElementById('quiz-timer');
    if (!timerElement) return;

    let seconds = 0;
    
    quizTimer = setInterval(() => {
        seconds++;
        timerElement.textContent = formatTime(seconds);
    }, 1000);
}

// ===== RESULTS FUNCTIONALITY =====

/**
 * اشتراک‌گذاری نتایج
 */
function shareResults(platform, resultId) {
    const url = `${window.location.origin}/quiz/results/${resultId}/`;
    const text = 'تست شخصیت من را ببینید!';
    
    let shareUrl = '';
    
    switch (platform) {
        case 'telegram':
            shareUrl = `https://t.me/share/url?url=${encodeURIComponent(url)}&text=${encodeURIComponent(text)}`;
            break;
        case 'whatsapp':
            shareUrl = `https://wa.me/?text=${encodeURIComponent(text + ' ' + url)}`;
            break;
        case 'twitter':
            shareUrl = `https://twitter.com/intent/tweet?url=${encodeURIComponent(url)}&text=${encodeURIComponent(text)}`;
            break;
        case 'facebook':
            shareUrl = `https://www.facebook.com/sharer/sharer.php?u=${encodeURIComponent(url)}`;
            break;
        case 'linkedin':
            shareUrl = `https://www.linkedin.com/sharing/share-offsite/?url=${encodeURIComponent(url)}`;
            break;
        default:
            // کپی لینک
            navigator.clipboard.writeText(url).then(() => {
                showToast('لینک با موفقیت کپی شد!', 'success');
            });
            return;
    }
    
    if (shareUrl) {
        window.open(shareUrl, '_blank', 'width=600,height=400');
    }
}

/**
 * دانلود نتایج به صورت PDF
 */
async function downloadResults(resultId) {
    try {
        showToast('در حال آماده‌سازی فایل...', 'info');
        
        const response = await fetch(`/api/results/export/${resultId}/pdf/`);
        
        if (!response.ok) {
            throw new Error('خطا در دانلود فایل');
        }
        
        const blob = await response.blob();
        const url = window.URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `personality-test-result-${resultId}.pdf`;
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
        window.URL.revokeObjectURL(url);
        
        showToast('فایل با موفقیت دانلود شد!', 'success');
        
    } catch (error) {
        console.error('Error downloading results:', error);
        showToast('خطا در دانلود فایل. لطفاً دوباره تلاش کنید.', 'danger');
    }
}

// ===== CHART FUNCTIONALITY =====

/**
 * ایجاد نمودار امتیازات شخصیت
 */
function createPersonalityChart(canvasId, data) {
    const ctx = document.getElementById(canvasId);
    if (!ctx) return;

    new Chart(ctx, {
        type: 'radar',
        data: {
            labels: data.labels,
            datasets: [{
                label: 'امتیاز شما',
                data: data.scores,
                backgroundColor: 'rgba(99, 102, 241, 0.2)',
                borderColor: 'rgba(99, 102, 241, 1)',
                borderWidth: 2,
                pointBackgroundColor: 'rgba(99, 102, 241, 1)',
                pointBorderColor: '#fff',
                pointHoverBackgroundColor: '#fff',
                pointHoverBorderColor: 'rgba(99, 102, 241, 1)'
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    display: false
                }
            },
            scales: {
                r: {
                    beginAtZero: true,
                    max: 100,
                    ticks: {
                        stepSize: 20,
                        font: {
                            family: 'Vazir'
                        }
                    },
                    pointLabels: {
                        font: {
                            family: 'Vazir',
                            size: 12
                        }
                    }
                }
            }
        }
    });
}

/**
 * ایجاد نمودار مقایسه‌ای
 */
function createComparisonChart(canvasId, userData, averageData) {
    const ctx = document.getElementById(canvasId);
    if (!ctx) return;

    new Chart(ctx, {
        type: 'bar',
        data: {
            labels: userData.labels,
            datasets: [
                {
                    label: 'امتیاز شما',
                    data: userData.scores,
                    backgroundColor: 'rgba(99, 102, 241, 0.8)',
                    borderColor: 'rgba(99, 102, 241, 1)',
                    borderWidth: 1
                },
                {
                    label: 'میانگین کاربران',
                    data: averageData.scores,
                    backgroundColor: 'rgba(139, 92, 246, 0.8)',
                    borderColor: 'rgba(139, 92, 246, 1)',
                    borderWidth: 1
                }
            ]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    labels: {
                        font: {
                            family: 'Vazir'
                        }
                    }
                }
            },
            scales: {
                y: {
                    beginAtZero: true,
                    max: 100,
                    ticks: {
                        font: {
                            family: 'Vazir'
                        }
                    }
                },
                x: {
                    ticks: {
                        font: {
                            family: 'Vazir'
                        }
                    }
                }
            }
        }
    });
}

// ===== MODAL FUNCTIONALITY =====

/**
 * نمایش modal
 */
function showModal(modalId) {
    const modal = document.getElementById(modalId);
    if (modal) {
        modal.classList.add('show');
        document.body.style.overflow = 'hidden';
    }
}

/**
 * مخفی کردن modal
 */
function hideModal(modalId) {
    const modal = document.getElementById(modalId);
    if (modal) {
        modal.classList.remove('show');
        document.body.style.overflow = 'auto';
    }
}

// ===== NAVIGATION FUNCTIONALITY =====

/**
 * تنظیم navbar برای scroll
 */
function setupNavbar() {
    const navbar = document.querySelector('.navbar');
    if (!navbar) return;

    window.addEventListener('scroll', () => {
        if (window.scrollY > 50) {
            navbar.classList.add('scrolled');
        } else {
            navbar.classList.remove('scrolled');
        }
    });
}

/**
 * تنظیم mobile menu
 */
function setupMobileMenu() {
    const menuToggle = document.querySelector('.navbar-toggler');
    const navbarNav = document.querySelector('.navbar-nav');
    
    if (menuToggle && navbarNav) {
        menuToggle.addEventListener('click', () => {
            navbarNav.classList.toggle('show');
        });

        // بستن منو هنگام کلیک روی لینک‌ها
        const navLinks = navbarNav.querySelectorAll('.nav-link');
        navLinks.forEach(link => {
            link.addEventListener('click', () => {
                navbarNav.classList.remove('show');
            });
        });
    }
}

// ===== ANIMATION FUNCTIONALITY =====

/**
 * تنظیم انیمیشن‌های scroll
 */
function setupScrollAnimations() {
    const observerOptions = {
        threshold: 0.1,
        rootMargin: '0px 0px -50px 0px'
    };

    const observer = new IntersectionObserver((entries) => {
        entries.forEach(entry => {
            if (entry.isIntersecting) {
                entry.target.classList.add('animate-fadeInUp');
            }
        });
    }, observerOptions);

    // مشاهده المان‌های قابل انیمیشن
    const animateElements = document.querySelectorAll('.card, .feature-item, .personality-type');
    animateElements.forEach(el => observer.observe(el));
}

/**
 * تنظیم انیمیشن‌های hover
 */
function setupHoverAnimations() {
    const cards = document.querySelectorAll('.card');
    cards.forEach(card => {
        card.addEventListener('mouseenter', function() {
            this.style.transform = 'translateY(-5px)';
        });
        
        card.addEventListener('mouseleave', function() {
            this.style.transform = 'translateY(0)';
        });
    });
}

// ===== FORM VALIDATION =====

/**
 * اعتبارسنجی فرم‌ها
 */
function setupFormValidation() {
    const forms = document.querySelectorAll('form[data-validate]');
    
    forms.forEach(form => {
        form.addEventListener('submit', function(e) {
            e.preventDefault();
            
            const isValid = validateForm(this);
            if (isValid) {
                this.submit();
            }
        });
    });
}

/**
 * اعتبارسنجی یک فرم
 */
function validateForm(form) {
    let isValid = true;
    const inputs = form.querySelectorAll('input[required], select[required], textarea[required]');
    
    inputs.forEach(input => {
        if (!input.value.trim()) {
            showFieldError(input, 'این فیلد الزامی است.');
            isValid = false;
        } else {
            clearFieldError(input);
        }
    });
    
    return isValid;
}

/**
 * نمایش خطای فیلد
 */
function showFieldError(field, message) {
    field.classList.add('is-invalid');
    
    let errorElement = field.parentElement.querySelector('.invalid-feedback');
    if (!errorElement) {
        errorElement = document.createElement('div');
        errorElement.className = 'invalid-feedback';
        field.parentElement.appendChild(errorElement);
    }
    
    errorElement.textContent = message;
}

/**
 * پاک کردن خطای فیلد
 */
function clearFieldError(field) {
    field.classList.remove('is-invalid');
    
    const errorElement = field.parentElement.querySelector('.invalid-feedback');
    if (errorElement) {
        errorElement.remove();
    }
}

// ===== INITIALIZATION =====

/**
 * راه‌اندازی اولیه
 */
document.addEventListener('DOMContentLoaded', function() {
    // تنظیم navbar
    setupNavbar();
    
    // تنظیم mobile menu
    setupMobileMenu();
    
    // تنظیم انیمیشن‌ها
    setupScrollAnimations();
    setupHoverAnimations();
    
    // تنظیم اعتبارسنجی فرم‌ها
    setupFormValidation();
    
    // بستن modal‌ها با کلیک روی backdrop
    document.addEventListener('click', function(e) {
        if (e.target.classList.contains('modal')) {
            e.target.classList.remove('show');
            document.body.style.overflow = 'auto';
        }
    });
    
    // بستن modal‌ها با کلید Escape
    document.addEventListener('keydown', function(e) {
        if (e.key === 'Escape') {
            const openModal = document.querySelector('.modal.show');
            if (openModal) {
                openModal.classList.remove('show');
                document.body.style.overflow = 'auto';
            }
        }
    });
    
    console.log('🎉 سیستم تست شخصیت آماده است!');
});

// ===== EXPORT FUNCTIONS =====
// برای استفاده در سایر فایل‌ها
window.PersonalityTest = {
    startQuiz,
    shareResults,
    downloadResults,
    createPersonalityChart,
    createComparisonChart,
    showModal,
    hideModal,
    showToast,
    makeRequest
};