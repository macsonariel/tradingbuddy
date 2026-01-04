/* ============================================
   LEARNING HUB - TradingBuddy
   JavaScript Module
   ============================================ */

// Course Data - Sample courses for different categories and levels
const courseData = [
    // Fundamentals - Beginner
    {
        id: 1,
        title: "Introduction to Trading",
        description: "Learn the basics of financial markets, how trading works, and essential terminology every trader should know.",
        category: "fundamentals",
        level: "beginner",
        duration: 45,
        lessons: 8,
        image: "https://images.unsplash.com/photo-1611974789855-9c2a0a7236a3?w=400&h=250&fit=crop",
        progress: 0,
        featured: true
    },
    {
        id: 2,
        title: "Understanding Candlestick Charts",
        description: "Master the art of reading candlestick patterns and understand what they reveal about market sentiment.",
        category: "fundamentals",
        level: "beginner",
        duration: 60,
        lessons: 12,
        image: "https://images.unsplash.com/photo-1642790106117-e829e14a795f?w=400&h=250&fit=crop",
        progress: 0,
        featured: true
    },
    {
        id: 3,
        title: "Market Structure Basics",
        description: "Understand how markets move, identify trends, ranges, and learn to read price action effectively.",
        category: "fundamentals",
        level: "beginner",
        duration: 55,
        lessons: 10,
        image: "https://images.unsplash.com/photo-1590283603385-17ffb3a7f29f?w=400&h=250&fit=crop",
        progress: 0
    },

    // Smart Money Concepts
    {
        id: 4,
        title: "Smart Money Concepts Fundamentals",
        description: "Discover how institutional traders move markets and learn to identify their footprints in price action.",
        category: "smc",
        level: "intermediate",
        duration: 90,
        lessons: 15,
        image: "https://images.unsplash.com/photo-1551288049-bebda4e38f71?w=400&h=250&fit=crop",
        progress: 0,
        featured: true
    },
    {
        id: 5,
        title: "Order Blocks & Breaker Blocks",
        description: "Learn to identify and trade order blocks - key institutional supply and demand zones.",
        category: "smc",
        level: "intermediate",
        duration: 75,
        lessons: 12,
        image: "https://images.unsplash.com/photo-1460925895917-afdab827c52f?w=400&h=250&fit=crop",
        progress: 0
    },
    {
        id: 6,
        title: "Fair Value Gaps (FVG) Trading",
        description: "Master the concept of imbalance in price and learn to trade fair value gaps effectively.",
        category: "smc",
        level: "intermediate",
        duration: 60,
        lessons: 10,
        image: "https://images.unsplash.com/photo-1535320903710-d993d3d77d29?w=400&h=250&fit=crop",
        progress: 0
    },
    {
        id: 7,
        title: "Change of Character (CHoCH) & BOS",
        description: "Understand market structure shifts and learn to identify trend changes before they happen.",
        category: "smc",
        level: "advanced",
        duration: 80,
        lessons: 14,
        image: "https://images.unsplash.com/photo-1504868584819-f8e8b4b6d7e3?w=400&h=250&fit=crop",
        progress: 0
    },

    // Supply & Demand
    {
        id: 8,
        title: "Supply & Demand Zones Essentials",
        description: "Learn to identify high-probability supply and demand zones where institutions accumulate and distribute.",
        category: "supply-demand",
        level: "beginner",
        duration: 70,
        lessons: 11,
        image: "https://images.unsplash.com/photo-1526304640581-d334cdbbf45e?w=400&h=250&fit=crop",
        progress: 0
    },
    {
        id: 9,
        title: "Zone Refinement Techniques",
        description: "Advanced techniques for refining supply and demand zones to improve entry precision.",
        category: "supply-demand",
        level: "intermediate",
        duration: 65,
        lessons: 10,
        image: "https://images.unsplash.com/photo-1559526324-4b87b5e36e44?w=400&h=250&fit=crop",
        progress: 0
    },
    {
        id: 10,
        title: "Trading Fresh vs Tested Zones",
        description: "Learn the difference between fresh and tested zones and how to trade them with different strategies.",
        category: "supply-demand",
        level: "advanced",
        duration: 55,
        lessons: 9,
        image: "https://images.unsplash.com/photo-1611162617474-5b21e879e113?w=400&h=250&fit=crop",
        progress: 0
    },

    // ICT Concepts
    {
        id: 11,
        title: "ICT Concepts Introduction",
        description: "Get started with Inner Circle Trader methodology and understand the core principles.",
        category: "ict",
        level: "intermediate",
        duration: 120,
        lessons: 20,
        image: "https://images.unsplash.com/photo-1518186285589-2f7649de83e0?w=400&h=250&fit=crop",
        progress: 0,
        featured: true
    },
    {
        id: 12,
        title: "Liquidity Concepts & Stop Hunts",
        description: "Understand how smart money hunts liquidity and learn to position yourself on the right side.",
        category: "ict",
        level: "intermediate",
        duration: 85,
        lessons: 14,
        image: "https://images.unsplash.com/photo-1642790595397-7047dc98fa72?w=400&h=250&fit=crop",
        progress: 0
    },
    {
        id: 13,
        title: "Optimal Trade Entry (OTE)",
        description: "Master the ICT Optimal Trade Entry technique using Fibonacci and premium/discount arrays.",
        category: "ict",
        level: "advanced",
        duration: 70,
        lessons: 12,
        image: "https://images.unsplash.com/photo-1563986768609-322da13575f3?w=400&h=250&fit=crop",
        progress: 0
    },
    {
        id: 14,
        title: "ICT Kill Zones & Session Times",
        description: "Learn the most volatile trading sessions and when smart money is most active.",
        category: "ict",
        level: "intermediate",
        duration: 50,
        lessons: 8,
        image: "https://images.unsplash.com/photo-1501167786227-4cba60f6d58f?w=400&h=250&fit=crop",
        progress: 0
    },

    // Risk Management
    {
        id: 15,
        title: "Risk Management Fundamentals",
        description: "The most important skill in trading - learn to protect your capital and trade sustainably.",
        category: "risk-management",
        level: "beginner",
        duration: 60,
        lessons: 10,
        image: "https://images.unsplash.com/photo-1554224155-6726b3ff858f?w=400&h=250&fit=crop",
        progress: 0,
        featured: true
    },
    {
        id: 16,
        title: "Position Sizing Strategies",
        description: "Learn different position sizing methods and how to calculate appropriate risk per trade.",
        category: "risk-management",
        level: "intermediate",
        duration: 45,
        lessons: 7,
        image: "https://images.unsplash.com/photo-1579532537598-459ecdaf39cc?w=400&h=250&fit=crop",
        progress: 0
    },
    {
        id: 17,
        title: "Advanced Risk Metrics",
        description: "Understand drawdown, risk-reward ratios, expectancy, and other key performance metrics.",
        category: "risk-management",
        level: "advanced",
        duration: 55,
        lessons: 9,
        image: "https://images.unsplash.com/photo-1551288049-bebda4e38f71?w=400&h=250&fit=crop",
        progress: 0
    },

    // Trading Psychology
    {
        id: 18,
        title: "Trading Psychology 101",
        description: "Master your emotions and develop the mental framework needed for consistent trading.",
        category: "psychology",
        level: "beginner",
        duration: 50,
        lessons: 8,
        image: "https://images.unsplash.com/photo-1507003211169-0a1dd7228f2d?w=400&h=250&fit=crop",
        progress: 0
    },
    {
        id: 19,
        title: "Overcoming Fear & Greed",
        description: "Practical techniques to manage the two most destructive emotions in trading.",
        category: "psychology",
        level: "intermediate",
        duration: 65,
        lessons: 11,
        image: "https://images.unsplash.com/photo-1494883759339-0b042055a4ee?w=400&h=250&fit=crop",
        progress: 0
    },
    {
        id: 20,
        title: "Building a Trading Routine",
        description: "Create sustainable habits and routines that support long-term trading success.",
        category: "psychology",
        level: "beginner",
        duration: 40,
        lessons: 6,
        image: "https://images.unsplash.com/photo-1434030216411-0b793f4b4173?w=400&h=250&fit=crop",
        progress: 0
    }
];

// Learning Paths Data
const learningPaths = [
    {
        id: 1,
        title: "Complete Beginner's Journey",
        description: "Start from zero and build a solid foundation in trading fundamentals, risk management, and psychology.",
        icon: "🚀",
        courses: 6,
        duration: "8 hours",
        level: "beginner"
    },
    {
        id: 2,
        title: "Smart Money Mastery",
        description: "Deep dive into institutional trading concepts, order flow, and market manipulation patterns.",
        icon: "🎯",
        courses: 8,
        duration: "12 hours",
        level: "intermediate"
    },
    {
        id: 3,
        title: "ICT Trading Strategy",
        description: "Complete ICT methodology from basics to advanced concepts with real trading examples.",
        icon: "📊",
        courses: 10,
        duration: "15 hours",
        level: "intermediate"
    },
    {
        id: 4,
        title: "Risk & Psychology Master",
        description: "Focus on the mental game and risk management to become a consistent, disciplined trader.",
        icon: "🧠",
        courses: 5,
        duration: "6 hours",
        level: "all"
    }
];

// State
let currentView = 'grid';
let filteredCourses = [...courseData];
let userExperienceLevel = localStorage.getItem('tradingBuddy_experienceLevel') || null;
let isFirstVisit = !localStorage.getItem('tradingBuddy_hubVisited');
let displayedCourses = 9;
const COURSES_PER_PAGE = 9;

// DOM Elements
const welcomeModal = document.getElementById('welcomeModal');
const courseSearch = document.getElementById('courseSearch');
const searchClear = document.getElementById('searchClear');
const categoryFilter = document.getElementById('categoryFilter');
const levelFilter = document.getElementById('levelFilter');
const durationFilter = document.getElementById('durationFilter');
const coursesGrid = document.getElementById('coursesGrid');
const coursesList = document.getElementById('coursesList');
const emptyState = document.getElementById('emptyState');
const courseCount = document.getElementById('courseCount');
const loadMoreBtn = document.getElementById('loadMoreBtn');
const loadMoreContainer = document.getElementById('loadMoreContainer');
const resetFiltersBtn = document.getElementById('resetFilters');
const recommendedCourses = document.getElementById('recommendedCourses');
const continueSection = document.getElementById('continueSection');
const continueCourses = document.getElementById('continueCourses');
const learningPathsContainer = document.getElementById('learningPaths');

// Initialize
function initLearningHub() {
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
function initWelcomeModal() {
    if (isFirstVisit && !userExperienceLevel) {
        welcomeModal.classList.remove('hidden');
    } else {
        welcomeModal.classList.add('hidden');
    }

    // Experience button handlers
    document.querySelectorAll('.experience-btn').forEach(btn => {
        btn.addEventListener('click', () => {
            const level = btn.dataset.level;
            handleExperienceSelection(level);
        });
    });
}

function handleExperienceSelection(level) {
    userExperienceLevel = level;
    localStorage.setItem('tradingBuddy_experienceLevel', level);
    localStorage.setItem('tradingBuddy_hubVisited', 'true');

    welcomeModal.classList.add('hidden');

    // Update recommendations based on level
    if (level !== 'skip') {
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
    const course = courseData.find(c => c.id === parseInt(courseId));
    if (course) {
        console.log('Opening course:', course.title);
        // TODO: Navigate to course detail page
        // For now, simulate starting a course
        startCourse(courseId);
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
        const course = courseData.find(c => c.id === parseInt(courseId));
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

// Export for potential external use
window.LearningHub = {
    courseData,
    learningPaths,
    openCourse,
    applyFilters,
    resetFilters
};