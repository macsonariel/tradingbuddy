/* ============================================
   COURSE VIEWER - TradingBuddy
   Dynamic Course Viewer with Service Integration
   ============================================ */

import { ContentLoader } from './content-loader.js';

// ============================================
// STATE
// ============================================
const state = {
    courseId: null,
    lessonSlug: null,
    course: null,
    lessons: [],
    currentLesson: null,
    currentLessonIndex: 0,
    userProgress: {},
    sidebarExpanded: true,
    notesPanelVisible: false
};

// ============================================
// INITIALIZATION
// ============================================
export async function initCourseViewer() {
    console.log('[CourseViewer] Initializing...');
    
    // Parse URL parameters
    parseUrlParams();
    
    if (!state.courseId) {
        showError('No course specified. Please select a course from the Learning Hub.');
        return;
    }
    
    try {
        // Load course data
        await loadCourseData();
        
        // Hide loading overlay
        hideLoading();
        
        // Initialize UI components
        initSidebar();
        initNotes();
        initNavigation();
        
        // Load the first or specified lesson
        if (state.lessonSlug) {
            const lessonIndex = state.lessons.findIndex(l => l.slug === state.lessonSlug);
            if (lessonIndex >= 0) {
                await navigateToLesson(lessonIndex);
            } else {
                await navigateToLesson(0);
            }
        } else {
            await navigateToLesson(0);
        }
        
        console.log('[CourseViewer] Initialized successfully');
    } catch (error) {
        console.error('[CourseViewer] Initialization error:', error);
        showError(error.message || 'Failed to load course. Please try again.');
    }
}

function parseUrlParams() {
    const params = new URLSearchParams(window.location.search);
    state.courseId = params.get('course') || 'introduction-to-trading';
    state.lessonSlug = params.get('lesson');
    console.log('[CourseViewer] URL params - course:', state.courseId, 'lesson:', state.lessonSlug);
}

// ============================================
// DATA LOADING
// ============================================
async function loadCourseData() {
    console.log('[CourseViewer] Loading course data for:', state.courseId);
    
    // For now, we'll use mock data that matches our seed structure
    // In production, this would fetch from Firebase
    state.course = getMockCourseData(state.courseId);
    
    if (!state.course) {
        throw new Error(`Course not found: ${state.courseId}`);
    }
    
    // Flatten lessons from all sections
    state.lessons = [];
    state.course.sections.forEach(section => {
        section.lessons.forEach(lesson => {
            state.lessons.push({
                ...lesson,
                sectionTitle: section.title,
                sectionSlug: section.slug
            });
        });
    });
    
    // Load saved progress (try Firebase first, then localStorage)
    await loadProgressFromFirebase() || loadProgressFromStorage();
    
    // Update UI with course info
    updateCourseInfo();
    renderSidebarNav();
}

function getMockCourseData(courseId) {
    // Mock data matching our seed structure - 5 sections, 22 lessons
    const courses = {
        'introduction-to-trading': {
            id: 'introduction-to-trading',
            title: 'Introduction to Trading',
            description: 'Master the fundamentals of trading cryptocurrency markets.',
            category: 'fundamentals',
            level: 'beginner',
            duration: '2 hours',
            sections: [
                // Section 1: What is Trading (4 lessons)
                {
                    slug: 'what-is-trading',
                    title: 'What is Trading?',
                    lessons: [
                        {
                            slug: '1-1-defining-trading',
                            title: 'Defining Trading',
                            duration: '5 min',
                            type: 'lesson',
                            contentFile: 'lessons/chapter_1_what_is_trading/1_1_defining-trading.html',
                            completed: false
                        },
                        {
                            slug: '1-2-why-people-trade',
                            title: 'Why People Trade',
                            duration: '5 min',
                            type: 'lesson',
                            contentFile: 'lessons/chapter_1_what_is_trading/1_2_why-people-trade.html',
                            completed: false
                        },
                        {
                            slug: '1-3-types-of-markets',
                            title: 'Types of Markets',
                            duration: '6 min',
                            type: 'lesson',
                            contentFile: 'lessons/chapter_1_what_is_trading/1_3_types-of-markets.html',
                            completed: false
                        },
                        {
                            slug: '1-4-trading-styles-timeframes',
                            title: 'Trading Styles & Timeframes',
                            duration: '6 min',
                            type: 'lesson',
                            contentFile: 'lessons/chapter_1_what_is_trading/1_4_trading-styles-timeframes.html',
                            hasQuiz: true,
                            completed: false
                        }
                    ]
                },
                // Section 2: Understanding Financial Markets (5 lessons)
                {
                    slug: 'understanding-financial-markets',
                    title: 'Understanding Financial Markets',
                    lessons: [
                        {
                            slug: '2-1-how-markets-work',
                            title: 'How Markets Work',
                            duration: '6 min',
                            type: 'lesson',
                            contentFile: 'lessons/chapter_2_understanding_financial_markets/2_1_how-markets-work.html',
                            completed: false
                        },
                        {
                            slug: '2-2-market-participants-structure',
                            title: 'Market Participants & Structure',
                            duration: '7 min',
                            type: 'lesson',
                            contentFile: 'lessons/chapter_2_understanding_financial_markets/2_2_market-participants-structure.html',
                            completed: false
                        },
                        {
                            slug: '2-3-what-moves-markets',
                            title: 'What Moves Markets',
                            duration: '6 min',
                            type: 'lesson',
                            contentFile: 'lessons/chapter_2_understanding_financial_markets/2_3_what-moves-markets.html',
                            completed: false
                        },
                        {
                            slug: '2-4-spot-vs-derivatives',
                            title: 'Spot vs Derivatives',
                            duration: '7 min',
                            type: 'lesson',
                            contentFile: 'lessons/chapter_2_understanding_financial_markets/2_4_spot-vs-derivatives.html',
                            completed: false
                        },
                        {
                            slug: '2-5-leverage-and-margin',
                            title: 'Leverage and Margin',
                            duration: '8 min',
                            type: 'lesson',
                            contentFile: 'lessons/chapter_2_understanding_financial_markets/2_5_leverage-and-margin.html',
                            hasQuiz: true,
                            completed: false
                        }
                    ]
                },
                // Section 3: The Trading Mindset (5 lessons)
                {
                    slug: 'the-trading-mindset',
                    title: 'The Trading Mindset',
                    lessons: [
                        {
                            slug: '3-1-psychology-of-trading',
                            title: 'Psychology of Trading',
                            duration: '6 min',
                            type: 'lesson',
                            contentFile: 'lessons/chapter_3_the_trading_mindset/3_1_psychology-of-trading.html',
                            completed: false
                        },
                        {
                            slug: '3-2-emotional-discipline',
                            title: 'Emotional Discipline',
                            duration: '5 min',
                            type: 'lesson',
                            contentFile: 'lessons/chapter_3_the_trading_mindset/3_2_emotional-discipline.html',
                            completed: false
                        },
                        {
                            slug: '3-3-developing-patience-and-discipline',
                            title: 'Developing Patience and Discipline',
                            duration: '6 min',
                            type: 'lesson',
                            contentFile: 'lessons/chapter_3_the_trading_mindset/3_3_developing-patience-and-discipline.html',
                            completed: false
                        },
                        {
                            slug: '3-4-building-a-trading-routine',
                            title: 'Building a Trading Routine',
                            duration: '5 min',
                            type: 'lesson',
                            contentFile: 'lessons/chapter_3_the_trading_mindset/3_4_building-a-trading-routine.html',
                            completed: false
                        },
                        {
                            slug: '3-5-handling-losses-and-setbacks',
                            title: 'Handling Losses and Setbacks',
                            duration: '6 min',
                            type: 'lesson',
                            contentFile: 'lessons/chapter_3_the_trading_mindset/3_5_handling-losses-and-setbacks.html',
                            hasQuiz: true,
                            completed: false
                        }
                    ]
                },
                // Section 4: Risk Management Fundamentals (5 lessons)
                {
                    slug: 'risk-management-fundamentals',
                    title: 'Risk Management Fundamentals',
                    lessons: [
                        {
                            slug: '4-1-why-risk-management-matters',
                            title: 'Why Risk Management Matters',
                            duration: '5 min',
                            type: 'lesson',
                            contentFile: 'lessons/chapter_4_risk_management_fundamentals/4_1_why-risk-management-matters.html',
                            completed: false
                        },
                        {
                            slug: '4-2-position-sizing',
                            title: 'Position Sizing',
                            duration: '7 min',
                            type: 'lesson',
                            contentFile: 'lessons/chapter_4_risk_management_fundamentals/4_2_position-sizing.html',
                            completed: false
                        },
                        {
                            slug: '4-3-stop-losses',
                            title: 'Stop Losses',
                            duration: '6 min',
                            type: 'lesson',
                            contentFile: 'lessons/chapter_4_risk_management_fundamentals/4_3_stop-losses.html',
                            completed: false
                        },
                        {
                            slug: '4-4-risk-reward-ratios',
                            title: 'Risk/Reward Ratios',
                            duration: '6 min',
                            type: 'lesson',
                            contentFile: 'lessons/chapter_4_risk_management_fundamentals/4_4_risk-reward-ratios.html',
                            completed: false
                        },
                        {
                            slug: '4-5-portfolio-management',
                            title: 'Portfolio Management',
                            duration: '5 min',
                            type: 'lesson',
                            contentFile: 'lessons/chapter_4_risk_management_fundamentals/4_5_portfolio-management.html',
                            hasQuiz: true,
                            completed: false
                        }
                    ]
                },
                // Section 5: Getting Started with Trading (5 lessons)
                {
                    slug: 'getting-started-with-trading',
                    title: 'Getting Started with Trading',
                    lessons: [
                        {
                            slug: '5-1-choosing-trading-platform',
                            title: 'Choosing a Trading Platform',
                            duration: '6 min',
                            type: 'lesson',
                            contentFile: 'lessons/chapter_5_getting_started_with_trading/5_1_choosing-trading-platform.html',
                            completed: false
                        },
                        {
                            slug: '5-2-platform-navigation',
                            title: 'Platform Navigation',
                            duration: '7 min',
                            type: 'lesson',
                            contentFile: 'lessons/chapter_5_getting_started_with_trading/5_2_platform-navigation.html',
                            completed: false
                        },
                        {
                            slug: '5-3-first-trade',
                            title: 'Your First Trade',
                            duration: '8 min',
                            type: 'lesson',
                            contentFile: 'lessons/chapter_5_getting_started_with_trading/5_3_first-trade.html',
                            completed: false
                        },
                        {
                            slug: '5-4-understanding-trading-costs',
                            title: 'Understanding Trading Costs',
                            duration: '5 min',
                            type: 'lesson',
                            contentFile: 'lessons/chapter_5_getting_started_with_trading/5_4_understanding-trading-costs.html',
                            completed: false
                        },
                        {
                            slug: '5-5-building-learning-plan',
                            title: 'Building Your Learning Plan',
                            duration: '5 min',
                            type: 'lesson',
                            contentFile: 'lessons/chapter_5_getting_started_with_trading/5_5_building-learning-plan.html',
                            hasQuiz: true,
                            completed: false
                        }
                    ]
                }
            ]
        }
    };
    
    return courses[courseId];
}

function updateCourseInfo() {
    // Update sidebar course info
    document.getElementById('courseTitleSidebar').textContent = state.course.title;
    document.getElementById('courseCategoryPill').textContent = state.course.category;
    document.getElementById('courseCategoryPill').className = `course-category-pill ${state.course.category}`;
    document.getElementById('courseLevelPill').textContent = state.course.level;
    document.getElementById('courseLevelPill').className = `course-level-pill ${state.course.level}`;
    
    // Update progress
    updateProgressDisplay();
}

function updateProgressDisplay() {
    const completedCount = state.lessons.filter(l => l.completed).length;
    const totalCount = state.lessons.length;
    const progressPercent = totalCount > 0 ? Math.round((completedCount / totalCount) * 100) : 0;
    
    // Update progress circle
    document.getElementById('progressCircleFill').style.strokeDasharray = `${progressPercent}, 100`;
    document.getElementById('miniProgressCircleFill').style.strokeDasharray = `${progressPercent}, 100`;
    document.getElementById('progressPercent').textContent = `${progressPercent}%`;
    document.getElementById('progressText').textContent = `${completedCount} of ${totalCount} lessons completed`;
    
    // Calculate remaining time
    const remainingLessons = state.lessons.filter(l => !l.completed);
    const remainingMinutes = remainingLessons.reduce((sum, l) => {
        const mins = parseInt(l.duration) || 5;
        return sum + mins;
    }, 0);
    document.getElementById('timeRemaining').textContent = remainingMinutes > 0 ? `~${remainingMinutes}m remaining` : 'Complete!';
}

// ============================================
// SIDEBAR RENDERING
// ============================================
function renderSidebarNav() {
    const nav = document.getElementById('courseNav');
    const miniNav = document.getElementById('miniNav');
    
    let navHtml = '';
    let miniHtml = '';
    
    state.course.sections.forEach((section, sectionIndex) => {
        const completedInSection = section.lessons.filter(l => l.completed).length;
        const totalInSection = section.lessons.length;
        const sectionComplete = completedInSection === totalInSection;
        
        navHtml += `
            <div class="module-group" data-section="${section.slug}">
                <div class="module-header ${sectionComplete ? '' : 'expanded'}" data-section-index="${sectionIndex}">
                    <div class="module-info">
                        <span class="module-number">Section ${sectionIndex + 1}</span>
                        <span class="module-title">${section.title}</span>
                    </div>
                    <div class="module-meta">
                        <span class="module-progress">${completedInSection}/${totalInSection}</span>
                        ${sectionComplete ? `
                            <svg class="module-check completed" width="16" height="16" viewBox="0 0 24 24" fill="currentColor">
                                <path d="M9 16.17L4.83 12l-1.42 1.41L9 19 21 7l-1.41-1.41z"/>
                            </svg>
                        ` : `
                            <svg class="module-chevron" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                                <polyline points="6 9 12 15 18 9"/>
                            </svg>
                        `}
                    </div>
                </div>
                <ul class="lesson-list expanded">
                    ${section.lessons.map((lesson, lessonIndex) => {
                        const globalIndex = state.lessons.findIndex(l => l.slug === lesson.slug);
                        const isActive = globalIndex === state.currentLessonIndex;
                        const isCompleted = lesson.completed;
                        
                        return `
                            <li class="lesson-item ${isCompleted ? 'completed' : ''} ${isActive ? 'active' : ''}" 
                                data-lesson-index="${globalIndex}" data-lesson-slug="${lesson.slug}">
                                <span class="lesson-status ${isActive && !isCompleted ? 'current' : ''}">
                                    ${isCompleted ? `
                                        <svg width="14" height="14" viewBox="0 0 24 24" fill="currentColor">
                                            <path d="M9 16.17L4.83 12l-1.42 1.41L9 19 21 7l-1.41-1.41z"/>
                                        </svg>
                                    ` : isActive ? `
                                        <span class="current-dot"></span>
                                    ` : `
                                        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                                            <circle cx="12" cy="12" r="10"/>
                                        </svg>
                                    `}
                                </span>
                                <span class="lesson-title">${lesson.title}</span>
                                <span class="lesson-duration">${lesson.duration}</span>
                            </li>
                        `;
                    }).join('')}
                </ul>
            </div>
        `;
        
        // Mini nav button
        miniHtml += `
            <button class="mini-module-btn ${sectionComplete ? 'completed' : completedInSection > 0 ? 'in-progress' : ''}" 
                    data-section-index="${sectionIndex}" 
                    title="Section ${sectionIndex + 1}: ${section.title}">
                ${sectionIndex + 1}
            </button>
        `;
    });
    
    nav.innerHTML = navHtml;
    miniNav.innerHTML = miniHtml;
    
    // Add click listeners to lesson items
    nav.querySelectorAll('.lesson-item').forEach(item => {
        item.addEventListener('click', () => {
            const index = parseInt(item.dataset.lessonIndex);
            navigateToLesson(index);
        });
    });
    
    // Add click listeners to section headers
    nav.querySelectorAll('.module-header').forEach(header => {
        header.addEventListener('click', () => {
            header.classList.toggle('collapsed');
        });
    });
    
    // Add click listeners to mini nav
    miniNav.querySelectorAll('.mini-module-btn').forEach(btn => {
        btn.addEventListener('click', () => {
            expandSidebar();
            const sectionIndex = parseInt(btn.dataset.sectionIndex);
            scrollToSection(sectionIndex);
        });
    });
}

function scrollToSection(sectionIndex) {
    const sectionHeader = document.querySelector(`.module-header[data-section-index="${sectionIndex}"]`);
    if (sectionHeader) {
        sectionHeader.scrollIntoView({ behavior: 'smooth', block: 'start' });
        if (sectionHeader.classList.contains('collapsed')) {
            sectionHeader.classList.remove('collapsed');
        }
    }
}

// ============================================
// LESSON NAVIGATION
// ============================================
async function navigateToLesson(index) {
    if (index < 0 || index >= state.lessons.length) {
        console.warn('[CourseViewer] Invalid lesson index:', index);
        return;
    }
    
    state.currentLessonIndex = index;
    state.currentLesson = state.lessons[index];
    
    console.log('[CourseViewer] Navigating to lesson:', state.currentLesson.slug);
    
    // Update URL without reload
    const newUrl = `?course=${state.courseId}&lesson=${state.currentLesson.slug}`;
    window.history.pushState({}, '', newUrl);
    
    // Update sidebar active state
    updateSidebarActiveState();
    
    // Update breadcrumb
    updateBreadcrumb();
    
    // Update navigation buttons
    updateNavigationButtons();
    
    // Load lesson content
    await loadLessonContent();
    
    // Scroll content to top
    document.querySelector('.content-scroll')?.scrollTo(0, 0);
}

function updateSidebarActiveState() {
    // Remove active from all
    document.querySelectorAll('.lesson-item').forEach(item => {
        item.classList.remove('active');
        const status = item.querySelector('.lesson-status');
        if (status && !item.classList.contains('completed')) {
            status.classList.remove('current');
            status.innerHTML = `
                <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                    <circle cx="12" cy="12" r="10"/>
                </svg>
            `;
        }
    });
    
    // Add active to current
    const currentItem = document.querySelector(`.lesson-item[data-lesson-index="${state.currentLessonIndex}"]`);
    if (currentItem) {
        currentItem.classList.add('active');
        if (!currentItem.classList.contains('completed')) {
            const status = currentItem.querySelector('.lesson-status');
            if (status) {
                status.classList.add('current');
                status.innerHTML = '<span class="current-dot"></span>';
            }
        }
    }
}

function updateBreadcrumb() {
    document.getElementById('breadcrumbSection').textContent = state.currentLesson.sectionTitle;
    document.getElementById('breadcrumbLesson').textContent = `Lesson ${state.currentLessonIndex + 1} of ${state.lessons.length}`;
}

function updateNavigationButtons() {
    const prevBtn = document.getElementById('prevLesson');
    const nextBtn = document.getElementById('nextLesson');
    const completeBtn = document.getElementById('completeLesson');
    
    // Previous button
    if (state.currentLessonIndex > 0) {
        prevBtn.style.visibility = 'visible';
        document.getElementById('prevLessonTitle').textContent = state.lessons[state.currentLessonIndex - 1].title;
    } else {
        prevBtn.style.visibility = 'hidden';
    }
    
    // Next button
    if (state.currentLessonIndex < state.lessons.length - 1) {
        nextBtn.style.visibility = 'visible';
        document.getElementById('nextLessonTitle').textContent = state.lessons[state.currentLessonIndex + 1].title;
    } else {
        nextBtn.style.visibility = 'hidden';
    }
    
    // Complete button
    if (state.currentLesson.completed) {
        completeBtn.classList.add('completed');
        document.getElementById('completeBtnText').textContent = 'Completed!';
    } else {
        completeBtn.classList.remove('completed');
        document.getElementById('completeBtnText').textContent = 'Mark as Complete';
    }
}

async function loadLessonContent() {
    const contentArea = document.getElementById('lessonContent');
    
    // Show loading
    contentArea.innerHTML = `
        <div class="lesson-loading">
            <div class="loading-spinner"></div>
            <p>Loading lesson content...</p>
        </div>
    `;
    
    try {
        // Use contentFile from lesson data, or fallback to legacy path format
        const contentFile = state.currentLesson.contentFile || `${state.currentLesson.slug}/01-main.html`;
        
        // Fetch content from static files
        const content = await ContentLoader.fetchLessonContent(
            state.courseId,
            contentFile
        );
        
        if (content) {
            contentArea.innerHTML = content;
        } else {
            // Fallback content if file not found
            contentArea.innerHTML = `
                <div class="lesson-content">
                    <h1>${state.currentLesson.title}</h1>
                    <div class="lesson-intro">
                        <p>This lesson content is being prepared. Please check back soon!</p>
                    </div>
                    <div class="callout-box info">
                        <div class="callout-icon">📚</div>
                        <div class="callout-content">
                            <strong>Lesson Duration:</strong> ${state.currentLesson.duration}
                        </div>
                    </div>
                </div>
            `;
        }
        
        // Add quiz preview if this lesson has a quiz
        if (state.currentLesson.hasQuiz) {
            contentArea.innerHTML += `
                <div class="quiz-preview">
                    <div class="quiz-icon">📝</div>
                    <div class="quiz-content">
                        <h3>Test Your Knowledge</h3>
                        <p>Take a quick quiz to reinforce what you've learned!</p>
                    </div>
                    <button class="quiz-btn" id="startQuizBtn">Start Quiz</button>
                </div>
            `;
        }
        
    } catch (error) {
        console.error('[CourseViewer] Error loading content:', error);
        contentArea.innerHTML = `
            <div class="error-content">
                <h2>Error Loading Content</h2>
                <p>Failed to load lesson content. Please try again.</p>
                <button class="btn-retry" onclick="location.reload()">Retry</button>
            </div>
        `;
    }
}

// ============================================
// SIDEBAR FUNCTIONALITY
// ============================================
function initSidebar() {
    const sidebarCollapseBtn = document.getElementById('sidebarCollapseBtn');
    const sidebarExpandBtn = document.getElementById('sidebarExpandBtn');
    const backBtn = document.getElementById('backBtn');
    
    if (sidebarCollapseBtn) {
        sidebarCollapseBtn.addEventListener('click', collapseSidebar);
    }
    
    if (sidebarExpandBtn) {
        sidebarExpandBtn.addEventListener('click', expandSidebar);
    }
    
    if (backBtn) {
        backBtn.addEventListener('click', () => {
            window.location.href = '/html/fragments/learning-hub/learning-hub.html';
        });
    }
    
    // Restore sidebar preference
    const savedState = localStorage.getItem('tradingBuddy_sidebarExpanded');
    if (savedState === 'false') {
        collapseSidebar();
    }
}

function collapseSidebar() {
    document.getElementById('courseSidebar').classList.add('collapsed');
    document.getElementById('courseSidebarMini').classList.add('visible');
    state.sidebarExpanded = false;
    localStorage.setItem('tradingBuddy_sidebarExpanded', 'false');
}

function expandSidebar() {
    document.getElementById('courseSidebar').classList.remove('collapsed');
    document.getElementById('courseSidebarMini').classList.remove('visible');
    state.sidebarExpanded = true;
    localStorage.setItem('tradingBuddy_sidebarExpanded', 'true');
}

// ============================================
// NAVIGATION BUTTONS
// ============================================
function initNavigation() {
    document.getElementById('prevLesson')?.addEventListener('click', () => {
        if (state.currentLessonIndex > 0) {
            navigateToLesson(state.currentLessonIndex - 1);
        }
    });
    
    document.getElementById('nextLesson')?.addEventListener('click', () => {
        if (state.currentLessonIndex < state.lessons.length - 1) {
            navigateToLesson(state.currentLessonIndex + 1);
        }
    });
    
    document.getElementById('completeLesson')?.addEventListener('click', markLessonComplete);
    document.getElementById('retryBtn')?.addEventListener('click', () => location.reload());
}

function markLessonComplete() {
    if (state.currentLesson.completed) return;
    
    // Mark as completed in state
    state.currentLesson.completed = true;
    
    // Update the lesson in the lessons array
    const lessonInSection = state.course.sections
        .flatMap(s => s.lessons)
        .find(l => l.slug === state.currentLesson.slug);
    if (lessonInSection) {
        lessonInSection.completed = true;
    }
    
    // Save progress to localStorage (will be synced to Firebase when available)
    saveProgressToStorage();
    
    // Try to save to Firebase if available
    saveProgressToFirebase();
    
    // Update UI
    const currentItem = document.querySelector(`.lesson-item[data-lesson-index="${state.currentLessonIndex}"]`);
    if (currentItem) {
        currentItem.classList.add('completed');
        currentItem.classList.remove('active');
        const status = currentItem.querySelector('.lesson-status');
        if (status) {
            status.classList.remove('current');
            status.innerHTML = `
                <svg width="14" height="14" viewBox="0 0 24 24" fill="currentColor">
                    <path d="M9 16.17L4.83 12l-1.42 1.41L9 19 21 7l-1.41-1.41z"/>
                </svg>
            `;
        }
    }
    
    // Update complete button
    const completeBtn = document.getElementById('completeLesson');
    completeBtn.classList.add('completed');
    document.getElementById('completeBtnText').textContent = 'Completed!';
    
    // Update progress
    updateProgressDisplay();
    renderSidebarNav(); // Re-render to update section progress
    
    // Auto-advance after a short delay
    if (state.currentLessonIndex < state.lessons.length - 1) {
        setTimeout(() => {
            navigateToLesson(state.currentLessonIndex + 1);
        }, 1000);
    }
    
    console.log('[CourseViewer] Lesson completed:', state.currentLesson.slug);
}

// ============================================
// NOTES FUNCTIONALITY
// ============================================
function initNotes() {
    const notesBtn = document.getElementById('notesBtn');
    const notesCloseBtn = document.getElementById('notesCloseBtn');
    const notesSaveBtn = document.getElementById('notesSaveBtn');
    
    if (notesBtn) {
        notesBtn.addEventListener('click', toggleNotesPanel);
    }
    
    if (notesCloseBtn) {
        notesCloseBtn.addEventListener('click', closeNotesPanel);
    }
    
    if (notesSaveBtn) {
        notesSaveBtn.addEventListener('click', saveNotes);
    }
    
    // Load notes for current lesson
    loadNotes();
}

function toggleNotesPanel() {
    const panel = document.getElementById('notesPanel');
    panel.classList.toggle('visible');
    state.notesPanelVisible = panel.classList.contains('visible');
}

function closeNotesPanel() {
    document.getElementById('notesPanel').classList.remove('visible');
    state.notesPanelVisible = false;
}

function loadNotes() {
    const key = `notes_${state.courseId}_${state.currentLesson?.slug || 'default'}`;
    const savedNotes = localStorage.getItem(key);
    const textarea = document.getElementById('notesTextarea');
    if (textarea && savedNotes) {
        textarea.value = savedNotes;
    }
}

function saveNotes() {
    const key = `notes_${state.courseId}_${state.currentLesson?.slug || 'default'}`;
    const textarea = document.getElementById('notesTextarea');
    if (textarea) {
        localStorage.setItem(key, textarea.value);
        document.getElementById('notesSavedStatus').textContent = 'Saved!';
        setTimeout(() => {
            document.getElementById('notesSavedStatus').textContent = 'Auto-saved';
        }, 2000);
    }
}

// ============================================
// UI HELPERS
// ============================================
function hideLoading() {
    const overlay = document.getElementById('loadingOverlay');
    if (overlay) {
        overlay.style.opacity = '0';
        setTimeout(() => {
            overlay.style.display = 'none';
        }, 300);
    }
}

function showError(message) {
    document.getElementById('loadingOverlay').style.display = 'none';
    const errorOverlay = document.getElementById('errorOverlay');
    document.getElementById('errorMessage').textContent = message;
    errorOverlay.style.display = 'flex';
}

// ============================================
// PROGRESS PERSISTENCE
// ============================================
function saveProgressToStorage() {
    const progressKey = `courseProgress_${state.courseId}`;
    const completedLessons = state.lessons
        .filter(l => l.completed)
        .map(l => l.slug);
    
    const progressData = {
        courseId: state.courseId,
        completedLessons: completedLessons,
        currentLesson: state.currentLesson?.slug,
        lastUpdated: new Date().toISOString(),
        progressPercent: Math.round((completedLessons.length / state.lessons.length) * 100)
    };
    
    localStorage.setItem(progressKey, JSON.stringify(progressData));
    console.log('[CourseViewer] Progress saved to localStorage:', progressData);
}

function loadProgressFromStorage() {
    const progressKey = `courseProgress_${state.courseId}`;
    const saved = localStorage.getItem(progressKey);
    
    if (saved) {
        try {
            const progressData = JSON.parse(saved);
            
            // Mark completed lessons
            progressData.completedLessons.forEach(lessonSlug => {
                const lesson = state.lessons.find(l => l.slug === lessonSlug);
                if (lesson) {
                    lesson.completed = true;
                }
                
                // Also update in sections
                state.course.sections.forEach(section => {
                    const sectionLesson = section.lessons.find(l => l.slug === lessonSlug);
                    if (sectionLesson) {
                        sectionLesson.completed = true;
                    }
                });
            });
            
            console.log('[CourseViewer] Progress loaded from localStorage:', progressData);
            return progressData;
        } catch (e) {
            console.error('[CourseViewer] Error parsing saved progress:', e);
        }
    }
    return null;
}

async function saveProgressToFirebase() {
    // Check if Firebase service is available
    if (typeof window.firestoreService === 'undefined') {
        console.log('[CourseViewer] Firestore not available, progress saved locally only');
        return;
    }
    
    try {
        const completedLessons = state.lessons
            .filter(l => l.completed)
            .map(l => l.slug);
        
        const progressData = {
            courseId: state.courseId,
            completedLessons: completedLessons,
            currentLesson: state.currentLesson?.slug,
            currentLessonIndex: state.currentLessonIndex,
            progressPercent: Math.round((completedLessons.length / state.lessons.length) * 100),
            status: completedLessons.length === state.lessons.length ? 'completed' : 'in-progress'
        };
        
        // Save using the Firestore service (use updateCourseProgress method)
        await window.firestoreService.updateCourseProgress(state.courseId, progressData);
        console.log('[CourseViewer] Progress saved to Firebase:', progressData);
    } catch (error) {
        console.error('[CourseViewer] Error saving progress to Firebase:', error);
    }
}

async function loadProgressFromFirebase() {
    if (typeof window.firestoreService === 'undefined') {
        return null;
    }
    
    try {
        const progressData = await window.firestoreService.getCourseProgress(state.courseId);
        if (progressData && progressData.completedLessons) {
            // Mark completed lessons
            progressData.completedLessons.forEach(lessonSlug => {
                const lesson = state.lessons.find(l => l.slug === lessonSlug);
                if (lesson) {
                    lesson.completed = true;
                }
                
                state.course.sections.forEach(section => {
                    const sectionLesson = section.lessons.find(l => l.slug === lessonSlug);
                    if (sectionLesson) {
                        sectionLesson.completed = true;
                    }
                });
            });
            
            console.log('[CourseViewer] Progress loaded from Firebase:', progressData);
            return progressData;
        }
    } catch (error) {
        console.error('[CourseViewer] Error loading progress from Firebase:', error);
    }
    return null;
}

// Export for use in HTML
export { navigateToLesson, markLessonComplete };
