/* ============================================
   LEARNING HUB - TradingBuddy
   JavaScript Module
   ============================================ */

// Course Data - Will be loaded from Firestore
let courseData = [];
let learningPaths = [];

// State
let currentView = 'grid';
let filteredCourses = [];
let userExperienceLevel = localStorage.getItem('tradingBuddy_experienceLevel') || null;
let isFirstVisit = !localStorage.getItem('tradingBuddy_hubVisited');
let displayedCourses = 9;
const COURSES_PER_PAGE = 9;

// DOM Elements - initialized in initLearningHub()
let welcomeModal;
let courseSearch;
let searchClear;
let categoryFilter;
let levelFilter;
let durationFilter;
let coursesGrid;
let coursesList;
let emptyState;
let courseCount;
let loadMoreBtn;
let loadMoreContainer;
let resetFiltersBtn;
let recommendedCourses;
let continueSection;
let continueCourses;
let learningPathsContainer;

// Initialize DOM references
function initDOMElements() {
    welcomeModal = document.getElementById('welcomeModal');
    courseSearch = document.getElementById('courseSearch');
    searchClear = document.getElementById('searchClear');
    categoryFilter = document.getElementById('categoryFilter');
    levelFilter = document.getElementById('levelFilter');
    durationFilter = document.getElementById('durationFilter');
    coursesGrid = document.getElementById('coursesGrid');
    coursesList = document.getElementById('coursesList');
    emptyState = document.getElementById('emptyState');
    courseCount = document.getElementById('courseCount');
    loadMoreBtn = document.getElementById('loadMoreBtn');
    loadMoreContainer = document.getElementById('loadMoreContainer');
    resetFiltersBtn = document.getElementById('resetFilters');
    recommendedCourses = document.getElementById('recommendedCourses');
    continueSection = document.getElementById('continueSection');
    continueCourses = document.getElementById('continueCourses');
    learningPathsContainer = document.getElementById('learningPaths');
}

// Load courses and learning paths from Firestore
async function loadCoursesFromDatabase() {
    if (!window.firestoreService) {
        console.log('⚠️ Firestore not available, courses will not load');
        return;
    }
    
    try {
        // Load all courses from Firestore
        console.log('📚 Loading courses from Firestore...');
        const courses = await window.firestoreService.getCourses();
        if (courses && courses.length > 0) {
            courseData = courses.map(course => ({
                ...course,
                id: parseInt(course.id) || course.id,
                progress: 0 // Will be updated with user progress
            }));
            console.log(`✅ Loaded ${courseData.length} courses from Firestore`);
        } else {
            console.warn('⚠️ No courses found in Firestore');
        }
        
        // Load learning paths from Firestore
        console.log('🛤️ Loading learning paths from Firestore...');
        const paths = await window.firestoreService.getLearningPaths();
        if (paths && paths.length > 0) {
            learningPaths = paths.map(path => ({
                ...path,
                id: parseInt(path.id) || path.id
            }));
            console.log(`✅ Loaded ${learningPaths.length} learning paths from Firestore`);
        } else {
            console.warn('⚠️ No learning paths found in Firestore');
        }
        
        filteredCourses = [...courseData];
    } catch (error) {
        console.error('❌ Error loading courses from Firestore:', error);
    }
}

// Load user progress from Firestore
async function loadUserProgress() {
    if (!window.firestoreService) {
        console.log('Firestore not available, using local data');
        return;
    }
    
    try {
        // Get overall learning progress
        const progress = await window.firestoreService.getLearningProgress();
        if (progress) {
            userExperienceLevel = progress.experienceLevel || userExperienceLevel;
            console.log('📚 Learning progress loaded from Firestore');
        }
        
        // Update course progress from Firestore
        for (let course of courseData) {
            const courseProgress = await window.firestoreService.getCourseProgress(course.id);
            if (courseProgress) {
                course.progress = courseProgress.progressPercent || 0;
                course.status = courseProgress.status;
            }
        }
        
        filteredCourses = [...courseData];
    } catch (error) {
        console.error('Error loading user progress:', error);
    }
}

// Initialize
async function initLearningHub() {
    // Initialize DOM element references first
    initDOMElements();
    
    // Load courses and learning paths from Firestore first
    await loadCoursesFromDatabase();
    
    // Then load user progress for those courses
    await loadUserProgress();
    
    initWelcomeModal();
    initEventListeners();
    initViewToggle();
    renderRecommendedCourses();
    renderContinueLearning();
    renderCourses();
    renderLearningPaths();
    updateStats();
}

// Run initialization when DOM is ready or immediately if already loaded
if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initLearningHub);
} else {
    // DOM is already ready, execute immediately
    initLearningHub();
}

// Welcome Modal for first-time users
// TODO: Re-enable when course progress tracking is implemented
// Should show if user has not started any courses yet
function initWelcomeModal() {
    // Disabled for now - hide the modal
    if (welcomeModal) {
        welcomeModal.classList.add('hidden');
        welcomeModal.style.display = 'none';
    }
    return;
    
    /* Original logic - re-enable later:
    if (!welcomeModal) {
        console.warn('Welcome modal element not found');
        return;
    }
    
    // Show modal for first-time visitors who haven't set experience level
    if (isFirstVisit && !userExperienceLevel) {
        welcomeModal.classList.remove('hidden');
        welcomeModal.style.display = 'flex';
    } else {
        welcomeModal.classList.add('hidden');
        welcomeModal.style.display = 'none';
    }

    // Experience button handlers - query fresh from DOM
    const experienceButtons = document.querySelectorAll('.experience-btn');
    console.log(`📚 Found ${experienceButtons.length} experience buttons`);
    
    experienceButtons.forEach(btn => {
        btn.addEventListener('click', (e) => {
            e.preventDefault();
            e.stopPropagation();
            const level = btn.dataset.level;
            console.log(`🎯 Experience level selected: ${level}`);
            handleExperienceSelection(level);
        });
    });
    
    // Also handle clicking the overlay to close (skip)
    const modalOverlay = welcomeModal.querySelector('.modal-overlay');
    if (modalOverlay) {
        modalOverlay.addEventListener('click', () => {
            handleExperienceSelection('skip');
        });
    }
    */
}

async function handleExperienceSelection(level) {
    console.log(`📝 Handling experience selection: ${level}`);
    
    userExperienceLevel = level;
    localStorage.setItem('tradingBuddy_experienceLevel', level);
    localStorage.setItem('tradingBuddy_hubVisited', 'true');
    isFirstVisit = false;

    // Save to Firestore if available
    if (window.firestoreService && level !== 'skip') {
        try {
            // Update learning progress with experience level
            await window.firestoreService.updateCourseProgress('progress', {
                experienceLevel: level
            });
            console.log('✅ Experience level saved to Firestore');
        } catch (error) {
            console.error('Error saving experience level:', error);
        }
    }

    // Hide the modal
    if (welcomeModal) {
        welcomeModal.classList.add('hidden');
        welcomeModal.style.display = 'none';
    }

    // Update recommendations based on level
    if (level !== 'skip' && levelFilter) {
        levelFilter.value = level === 'advanced' ? 'advanced' :
            level === 'intermediate' ? 'intermediate' : 'beginner';
        applyFilters();
    }

    renderRecommendedCourses();
}

// Event Listeners
function initEventListeners() {
    // Search
    courseSearch.addEventListener('input', debounce(handleSearch, 300));
    searchClear.addEventListener('click', clearSearch);

    // Filters
    categoryFilter.addEventListener('change', applyFilters);
    levelFilter.addEventListener('change', applyFilters);
    durationFilter.addEventListener('change', applyFilters);

    // Load More
    loadMoreBtn.addEventListener('click', loadMoreCourses);

    // Reset Filters
    resetFiltersBtn.addEventListener('click', resetFilters);
}

// View Toggle
function initViewToggle() {
    document.querySelectorAll('.view-btn').forEach(btn => {
        btn.addEventListener('click', () => {
            const view = btn.dataset.view;
            if (view === currentView) return;

            currentView = view;

            // Update active state
            document.querySelectorAll('.view-btn').forEach(b => b.classList.remove('active'));
            btn.classList.add('active');

            // Toggle views
            if (view === 'grid') {
                coursesGrid.style.display = 'grid';
                coursesList.style.display = 'none';
            } else {
                coursesGrid.style.display = 'none';
                coursesList.style.display = 'flex';
            }

            renderCourses();
        });
    });
}

// Search Handler
function handleSearch() {
    const query = courseSearch.value.toLowerCase().trim();
    searchClear.style.display = query ? 'block' : 'none';
    applyFilters();
}

function clearSearch() {
    courseSearch.value = '';
    searchClear.style.display = 'none';
    applyFilters();
}

// Filter Logic
function applyFilters() {
    const searchQuery = courseSearch.value.toLowerCase().trim();
    const category = categoryFilter.value;
    const level = levelFilter.value;
    const duration = durationFilter.value;

    filteredCourses = courseData.filter(course => {
        // Search
        if (searchQuery) {
            const searchableText = `${course.title} ${course.description} ${course.category}`.toLowerCase();
            if (!searchableText.includes(searchQuery)) return false;
        }

        // Category
        if (category !== 'all' && course.category !== category) return false;

        // Level
        if (level !== 'all' && course.level !== level) return false;

        // Duration
        if (duration !== 'all') {
            const d = course.duration;
            switch (duration) {
                case 'short': if (d >= 30) return false; break;
                case 'medium': if (d < 30 || d > 60) return false; break;
                case 'long': if (d < 60 || d > 120) return false; break;
                case 'comprehensive': if (d < 120) return false; break;
            }
        }

        return true;
    });

    displayedCourses = COURSES_PER_PAGE;
    renderCourses();
}

// Reset Filters
function resetFilters() {
    courseSearch.value = '';
    searchClear.style.display = 'none';
    categoryFilter.value = 'all';
    levelFilter.value = 'all';
    durationFilter.value = 'all';
    filteredCourses = [...courseData];
    displayedCourses = COURSES_PER_PAGE;
    renderCourses();
}

// Load More
function loadMoreCourses() {
    displayedCourses += COURSES_PER_PAGE;
    renderCourses();
}

// Render Functions
function renderCourses() {
    const coursesToShow = filteredCourses.slice(0, displayedCourses);

    // Update course count
    courseCount.textContent = `${filteredCourses.length} course${filteredCourses.length !== 1 ? 's' : ''}`;

    // Handle empty state
    if (filteredCourses.length === 0) {
        emptyState.style.display = 'block';
        coursesGrid.style.display = 'none';
        coursesList.style.display = 'none';
        loadMoreContainer.style.display = 'none';
        return;
    }

    emptyState.style.display = 'none';

    // Render based on view
    if (currentView === 'grid') {
        coursesGrid.style.display = 'grid';
        coursesList.style.display = 'none';
        coursesGrid.innerHTML = coursesToShow.map(createCourseCard).join('');
    } else {
        coursesGrid.style.display = 'none';
        coursesList.style.display = 'flex';
        coursesList.innerHTML = coursesToShow.map(createCourseListItem).join('');
    }

    // Show/hide load more
    loadMoreContainer.style.display = displayedCourses < filteredCourses.length ? 'block' : 'none';

    // Add click handlers
    addCourseClickHandlers();
}

function createCourseCard(course) {
    const categoryLabel = getCategoryLabel(course.category);
    const levelLabel = course.level.charAt(0).toUpperCase() + course.level.slice(1);

    return `
        <div class="course-card" data-course-id="${course.id}">
            <div class="course-card-image">
                <img src="${course.image}" alt="${course.title}" loading="lazy">
                <span class="course-category-badge ${course.category}">${categoryLabel}</span>
                <span class="course-level-badge ${course.level}">${levelLabel}</span>
            </div>
            <div class="course-card-content">
                <h3 class="course-card-title">${course.title}</h3>
                <p class="course-card-description">${course.description}</p>
                <div class="course-card-meta">
                    <span class="course-duration">
                        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                            <circle cx="12" cy="12" r="10"/>
                            <polyline points="12 6 12 12 16 14"/>
                        </svg>
                        ${formatDuration(course.duration)}
                    </span>
                    <span class="course-lessons">${course.lessons} lessons</span>
                </div>
                ${course.progress > 0 ? `
                    <div class="course-progress">
                        <div class="progress-bar">
                            <div class="progress-fill" style="width: ${course.progress}%"></div>
                        </div>
                        <span class="progress-text">${course.progress}% complete</span>
                    </div>
                ` : ''}
            </div>
        </div>
    `;
}

function createCourseListItem(course) {
    const categoryLabel = getCategoryLabel(course.category);
    const levelLabel = course.level.charAt(0).toUpperCase() + course.level.slice(1);

    return `
        <div class="course-list-item" data-course-id="${course.id}">
            <div class="course-list-image">
                <img src="${course.image}" alt="${course.title}" loading="lazy">
            </div>
            <div class="course-list-content">
                <div class="course-list-header">
                    <h3 class="course-list-title">${course.title}</h3>
                    <div class="course-list-badges">
                        <span class="course-category-badge ${course.category}">${categoryLabel}</span>
                        <span class="course-level-badge ${course.level}">${levelLabel}</span>
                    </div>
                </div>
                <p class="course-list-description">${course.description}</p>
                <div class="course-list-meta">
                    <span class="course-duration">
                        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                            <circle cx="12" cy="12" r="10"/>
                            <polyline points="12 6 12 12 16 14"/>
                        </svg>
                        ${formatDuration(course.duration)}
                    </span>
                    <span>${course.lessons} lessons</span>
                    ${course.progress > 0 ? `<span>${course.progress}% complete</span>` : ''}
                </div>
            </div>
        </div>
    `;
}

function renderRecommendedCourses() {
    let recommended;

    if (userExperienceLevel === 'beginner' || userExperienceLevel === null) {
        // Show beginner-friendly featured courses
        recommended = courseData.filter(c => c.featured && c.level === 'beginner').slice(0, 3);
        if (recommended.length < 3) {
            recommended = courseData.filter(c => c.level === 'beginner').slice(0, 3);
        }
    } else if (userExperienceLevel === 'intermediate') {
        recommended = courseData.filter(c => c.featured && c.level === 'intermediate').slice(0, 3);
        if (recommended.length < 3) {
            recommended = courseData.filter(c => c.level === 'intermediate').slice(0, 3);
        }
    } else if (userExperienceLevel === 'advanced') {
        recommended = courseData.filter(c => c.level === 'advanced').slice(0, 3);
    } else {
        // Skip - show featured across all levels
        recommended = courseData.filter(c => c.featured).slice(0, 4);
    }

    recommendedCourses.innerHTML = recommended.map(course => `
        <div class="course-card featured-course-card" data-course-id="${course.id}">
            ${course.featured ? '<span class="featured-badge">Recommended</span>' : ''}
            <div class="course-card-image">
                <img src="${course.image}" alt="${course.title}" loading="lazy">
                <span class="course-category-badge ${course.category}">${getCategoryLabel(course.category)}</span>
            </div>
            <div class="course-card-content">
                <h3 class="course-card-title">${course.title}</h3>
                <p class="course-card-description">${course.description}</p>
                <div class="course-card-meta">
                    <span class="course-duration">
                        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                            <circle cx="12" cy="12" r="10"/>
                            <polyline points="12 6 12 12 16 14"/>
                        </svg>
                        ${formatDuration(course.duration)}
                    </span>
                    <span class="course-lessons">${course.lessons} lessons</span>
                </div>
            </div>
        </div>
    `).join('');

    addCourseClickHandlers();
}

function renderContinueLearning() {
    // Get courses in progress from localStorage
    const inProgress = getInProgressCourses();

    if (inProgress.length === 0) {
        continueSection.style.display = 'none';
        return;
    }

    continueSection.style.display = 'block';
    continueCourses.innerHTML = inProgress.map(course => `
        <div class="course-card continue-card" data-course-id="${course.id}">
            <div class="course-card-image">
                <img src="${course.image}" alt="${course.title}" loading="lazy">
                <span class="course-category-badge ${course.category}">${getCategoryLabel(course.category)}</span>
            </div>
            <div class="course-card-content">
                <h3 class="course-card-title">${course.title}</h3>
                <div class="course-progress">
                    <div class="progress-bar">
                        <div class="progress-fill" style="width: ${course.progress}%"></div>
                    </div>
                    <span class="progress-text">${course.progress}% complete</span>
                </div>
                <div class="course-card-meta">
                    <span class="course-duration">
                        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                            <circle cx="12" cy="12" r="10"/>
                            <polyline points="12 6 12 12 16 14"/>
                        </svg>
                        ${formatDuration(course.duration)}
                    </span>
                    <span class="course-lessons">${course.lessons} lessons</span>
                </div>
            </div>
        </div>
    `).join('');

    addCourseClickHandlers();
}

function renderLearningPaths() {
    learningPathsContainer.innerHTML = learningPaths.map(path => `
        <div class="path-card" data-path-id="${path.id}">
            <div class="path-icon">${path.icon}</div>
            <h3 class="path-title">${path.title}</h3>
            <p class="path-description">${path.description}</p>
            <div class="path-meta">
                <span class="path-meta-item">
                    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                        <path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20"/>
                        <path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z"/>
                    </svg>
                    ${path.courses} courses
                </span>
                <span class="path-meta-item">
                    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                        <circle cx="12" cy="12" r="10"/>
                        <polyline points="12 6 12 12 16 14"/>
                    </svg>
                    ${path.duration}
                </span>
            </div>
        </div>
    `).join('');

    // Add click handlers for paths
    document.querySelectorAll('.path-card').forEach(card => {
        card.addEventListener('click', () => {
            const pathId = card.dataset.pathId;
            console.log('Opening learning path:', pathId);
            // TODO: Navigate to learning path detail page
        });
    });
}

// Click Handlers
function addCourseClickHandlers() {
    document.querySelectorAll('.course-card, .course-list-item').forEach(card => {
        card.addEventListener('click', () => {
            const courseId = card.dataset.courseId;
            openCourse(courseId);
        });
    });
}

function openCourse(courseId) {
    // Handle both string and integer IDs from Firestore
    const course = courseData.find(c => String(c.id) === String(courseId));
    if (course) {
        console.log('Opening course:', course.title);
        
        // Get the course slug (use slug if available, otherwise fall back to id)
        const courseSlug = course.slug || course.id;
        
        // Navigate to course viewer with the course slug (absolute path)
        window.location.href = `/html/fragments/learning-hub/course-viewer.html?course=${courseSlug}`;
    }
}

function startCourse(courseId) {
    // Save to in-progress courses
    let progress = JSON.parse(localStorage.getItem('tradingBuddy_courseProgress') || '{}');
    if (!progress[courseId]) {
        progress[courseId] = { progress: 10, started: new Date().toISOString() };
        localStorage.setItem('tradingBuddy_courseProgress', JSON.stringify(progress));

        // Update UI
        renderContinueLearning();
        updateStats();
    }
}

// Helper Functions
function getInProgressCourses() {
    const progress = JSON.parse(localStorage.getItem('tradingBuddy_courseProgress') || '{}');
    return courseData
        .filter(course => progress[course.id] && progress[course.id].progress > 0 && progress[course.id].progress < 100)
        .map(course => ({
            ...course,
            progress: progress[course.id].progress
        }))
        .slice(0, 4);
}

function updateStats() {
    const progress = JSON.parse(localStorage.getItem('tradingBuddy_courseProgress') || '{}');

    let completed = 0;
    let inProgress = 0;
    let totalMinutes = 0;

    Object.entries(progress).forEach(([courseId, data]) => {
        // Handle both string and integer IDs
        const course = courseData.find(c => String(c.id) === String(courseId));
        if (course) {
            if (data.progress >= 100) {
                completed++;
                totalMinutes += course.duration;
            } else if (data.progress > 0) {
                inProgress++;
                totalMinutes += Math.floor(course.duration * (data.progress / 100));
            }
        }
    });

    document.getElementById('coursesCompleted').textContent = completed;
    document.getElementById('coursesInProgress').textContent = inProgress;
    document.getElementById('totalHours').textContent = totalMinutes >= 60
        ? `${Math.floor(totalMinutes / 60)}h`
        : `${totalMinutes}m`;
}

function getCategoryLabel(category) {
    const labels = {
        'fundamentals': 'Fundamentals',
        'smc': 'SMC',
        'supply-demand': 'S&D',
        'ict': 'ICT',
        'risk-management': 'Risk',
        'psychology': 'Psychology'
    };
    return labels[category] || category;
}

function formatDuration(minutes) {
    if (minutes >= 60) {
        const hours = Math.floor(minutes / 60);
        const mins = minutes % 60;
        return mins > 0 ? `${hours}h ${mins}m` : `${hours}h`;
    }
    return `${minutes}m`;
}

function debounce(func, wait) {
    let timeout;
    return function executedFunction(...args) {
        const later = () => {
            clearTimeout(timeout);
            func(...args);
        };
        clearTimeout(timeout);
        timeout = setTimeout(later, wait);
    };
}

// Reset welcome modal (for testing)
function resetWelcomeModal() {
    localStorage.removeItem('tradingBuddy_experienceLevel');
    localStorage.removeItem('tradingBuddy_hubVisited');
    userExperienceLevel = null;
    isFirstVisit = true;
    if (welcomeModal) {
        welcomeModal.classList.remove('hidden');
        welcomeModal.style.display = 'flex';
    }
    console.log('🔄 Welcome modal reset - refresh the page to see it again');
}

// Export for potential external use
window.LearningHub = {
    get courseData() { return courseData; },
    get learningPaths() { return learningPaths; },
    openCourse,
    applyFilters,
    resetFilters,
    resetWelcomeModal
};