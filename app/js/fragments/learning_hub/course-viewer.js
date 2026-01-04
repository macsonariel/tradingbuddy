/* ============================================
   COURSE VIEWER - TradingBuddy
   JavaScript Module
   ============================================ */

// State
let sidebarExpanded = true;
let notesPanelVisible = false;
let currentLessonId = 6;
let currentModuleId = 2;
let lessonProgress = {};
let bookmarkedLessons = [];

// Initialize on DOM ready
document.addEventListener('DOMContentLoaded', () => {
    initSidebar();
    initModuleNavigation();
    initLessonNavigation();
    initNotes();
    initBookmarks();
    initProgress();
    loadUserData();
});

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
            // Navigate back to learning hub
            console.log('Navigate back to Learning Hub');
            // window.location.href = 'learning-hub.html';
        });
    }
}

function collapseSidebar() {
    const courseSidebar = document.getElementById('courseSidebar');
    const courseSidebarMini = document.getElementById('courseSidebarMini');
    
    courseSidebar.classList.add('collapsed');
    courseSidebarMini.classList.add('visible');
    sidebarExpanded = false;
    
    // Save preference
    localStorage.setItem('tradingBuddy_sidebarExpanded', 'false');
}

function expandSidebar() {
    const courseSidebar = document.getElementById('courseSidebar');
    const courseSidebarMini = document.getElementById('courseSidebarMini');
    
    courseSidebar.classList.remove('collapsed');
    courseSidebarMini.classList.remove('visible');
    sidebarExpanded = true;
    
    // Save preference
    localStorage.setItem('tradingBuddy_sidebarExpanded', 'true');
}

// ============================================
// MODULE NAVIGATION
// ============================================

function initModuleNavigation() {
    const moduleHeaders = document.querySelectorAll('.module-header');
    
    moduleHeaders.forEach(header => {
        header.addEventListener('click', () => {
            const moduleId = header.dataset.module;
            toggleModule(header, moduleId);
        });
    });
    
    // Mini navigation buttons
    const miniModuleBtns = document.querySelectorAll('.mini-module-btn');
    miniModuleBtns.forEach(btn => {
        btn.addEventListener('click', () => {
            const moduleId = btn.dataset.module;
            expandSidebar();
            scrollToModule(moduleId);
        });
    });
}

function toggleModule(header, moduleId) {
    const isCollapsed = header.classList.contains('collapsed');
    
    if (isCollapsed) {
        header.classList.remove('collapsed');
    } else {
        header.classList.add('collapsed');
    }
}

function scrollToModule(moduleId) {
    const moduleHeader = document.querySelector(`.module-header[data-module="${moduleId}"]`);
    if (moduleHeader) {
        moduleHeader.scrollIntoView({ behavior: 'smooth', block: 'start' });
        
        // Expand the module if collapsed
        if (moduleHeader.classList.contains('collapsed')) {
            moduleHeader.classList.remove('collapsed');
        }
    }
}

// ============================================
// LESSON NAVIGATION
// ============================================

function initLessonNavigation() {
    const lessonItems = document.querySelectorAll('.lesson-item:not(.locked)');
    
    lessonItems.forEach(item => {
        item.addEventListener('click', () => {
            const lessonId = item.dataset.lesson;
            navigateToLesson(lessonId);
        });
    });
    
    // Previous/Next buttons
    const prevBtn = document.getElementById('prevLesson');
    const nextBtn = document.getElementById('nextLesson');
    const completeBtn = document.getElementById('completeLesson');
    
    if (prevBtn) {
        prevBtn.addEventListener('click', goToPreviousLesson);
    }
    
    if (nextBtn) {
        nextBtn.addEventListener('click', goToNextLesson);
    }
    
    if (completeBtn) {
        completeBtn.addEventListener('click', markLessonComplete);
    }
}

function navigateToLesson(lessonId) {
    // Update active state
    document.querySelectorAll('.lesson-item').forEach(item => {
        item.classList.remove('active');
    });
    
    const targetLesson = document.querySelector(`.lesson-item[data-lesson="${lessonId}"]`);
    if (targetLesson) {
        targetLesson.classList.add('active');
        currentLessonId = parseInt(lessonId);
        
        // Update current dot
        document.querySelectorAll('.lesson-status').forEach(status => {
            status.classList.remove('current');
            status.innerHTML = `
                <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                    <circle cx="12" cy="12" r="10"/>
                </svg>
            `;
        });
        
        const activeStatus = targetLesson.querySelector('.lesson-status');
        if (activeStatus && !targetLesson.classList.contains('completed')) {
            activeStatus.classList.add('current');
            activeStatus.innerHTML = '<span class="current-dot"></span>';
        }
        
        // In a real app, this would load the lesson content
        console.log('Navigating to lesson:', lessonId);
        
        // Scroll content to top
        const contentScroll = document.querySelector('.content-scroll');
        if (contentScroll) {
            contentScroll.scrollTop = 0;
        }
    }
}

function goToPreviousLesson() {
    const allLessons = Array.from(document.querySelectorAll('.lesson-item:not(.locked)'));
    const currentIndex = allLessons.findIndex(item => parseInt(item.dataset.lesson) === currentLessonId);
    
    if (currentIndex > 0) {
        const prevLesson = allLessons[currentIndex - 1];
        navigateToLesson(prevLesson.dataset.lesson);
    }
}

function goToNextLesson() {
    const allLessons = Array.from(document.querySelectorAll('.lesson-item:not(.locked)'));
    const currentIndex = allLessons.findIndex(item => parseInt(item.dataset.lesson) === currentLessonId);
    
    if (currentIndex < allLessons.length - 1) {
        const nextLesson = allLessons[currentIndex + 1];
        navigateToLesson(nextLesson.dataset.lesson);
    }
}

function markLessonComplete() {
    const completeBtn = document.getElementById('completeLesson');
    const currentLessonItem = document.querySelector(`.lesson-item[data-lesson="${currentLessonId}"]`);
    
    if (currentLessonItem && !currentLessonItem.classList.contains('completed')) {
        // Mark as completed
        currentLessonItem.classList.add('completed');
        currentLessonItem.classList.remove('active');
        
        // Update status icon
        const status = currentLessonItem.querySelector('.lesson-status');
        if (status) {
            status.classList.remove('current');
            status.innerHTML = `
                <svg width="14" height="14" viewBox="0 0 24 24" fill="currentColor">
                    <path d="M9 16.17L4.83 12l-1.42 1.41L9 19 21 7l-1.41-1.41z"/>
                </svg>
            `;
        }
        
        // Update button state
        completeBtn.classList.add('completed');
        completeBtn.innerHTML = `
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/>
                <polyline points="22 4 12 14.01 9 11.01"/>
            </svg>
            Completed!
        `;
        
        // Save progress
        lessonProgress[currentLessonId] = { completed: true, completedAt: new Date().toISOString() };
        saveUserData();
        
        // Update overall progress
        updateOverallProgress();
        
        // Unlock next lesson if needed
        unlockNextLesson();
        
        // Auto-advance after a short delay
        setTimeout(() => {
            goToNextLesson();
        }, 1000);
    }
}

function unlockNextLesson() {
    const nextLocked = document.querySelector('.lesson-item.locked');
    if (nextLocked) {
        nextLocked.classList.remove('locked');
        const status = nextLocked.querySelector('.lesson-status');
        if (status) {
            status.innerHTML = `
                <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                    <circle cx="12" cy="12" r="10"/>
                </svg>
            `;
        }
    }
}

function updateOverallProgress() {
    const totalLessons = document.querySelectorAll('.lesson-item').length;
    const completedLessons = document.querySelectorAll('.lesson-item.completed').length;
    const progressPercent = Math.round((completedLessons / totalLessons) * 100);
    
    // Update progress circle
    const progressCircle = document.querySelector('.progress-circle-fill');
    if (progressCircle) {
        progressCircle.style.strokeDasharray = `${progressPercent}, 100`;
    }
    
    // Update progress text
    const progressPercentText = document.querySelector('.progress-percent');
    if (progressPercentText) {
        progressPercentText.textContent = `${progressPercent}%`;
    }
    
    const progressText = document.querySelector('.progress-text');
    if (progressText) {
        progressText.textContent = `${completedLessons} of ${totalLessons} lessons completed`;
    }
    
    // Update module progress indicators
    updateModuleProgress();
}

function updateModuleProgress() {
    document.querySelectorAll('.module-group').forEach(group => {
        const moduleHeader = group.querySelector('.module-header');
        const lessons = group.querySelectorAll('.lesson-item');
        const completedLessons = group.querySelectorAll('.lesson-item.completed');
        
        const progressText = moduleHeader.querySelector('.module-progress');
        if (progressText) {
            progressText.textContent = `${completedLessons.length}/${lessons.length}`;
        }
        
        // Show check mark if module complete
        if (completedLessons.length === lessons.length && lessons.length > 0) {
            const checkmark = moduleHeader.querySelector('.module-check');
            const chevron = moduleHeader.querySelector('.module-chevron');
            
            if (checkmark) checkmark.classList.add('completed');
            if (chevron) chevron.style.display = 'none';
        }
    });
    
    // Update mini navigation
    document.querySelectorAll('.mini-module-btn').forEach((btn, index) => {
        const moduleGroup = document.querySelectorAll('.module-group')[index];
        if (moduleGroup) {
            const lessons = moduleGroup.querySelectorAll('.lesson-item');
            const completedLessons = moduleGroup.querySelectorAll('.lesson-item.completed');
            
            btn.classList.remove('completed', 'in-progress');
            
            if (completedLessons.length === lessons.length && lessons.length > 0) {
                btn.classList.add('completed');
            } else if (completedLessons.length > 0) {
                btn.classList.add('in-progress');
            }
        }
    });
}

// ============================================
// NOTES FUNCTIONALITY
// ============================================

function initNotes() {
    const notesBtn = document.getElementById('notesBtn');
    const notesCloseBtn = document.getElementById('notesCloseBtn');
    const notesPanel = document.getElementById('notesPanel');
    const notesTextarea = document.querySelector('.notes-textarea');
    const notesSaveBtn = document.querySelector('.notes-save-btn');
    
    if (notesBtn) {
        notesBtn.addEventListener('click', toggleNotes);
    }
    
    if (notesCloseBtn) {
        notesCloseBtn.addEventListener('click', closeNotes);
    }
    
    if (notesTextarea) {
        // Auto-save on input
        let saveTimeout;
        notesTextarea.addEventListener('input', () => {
            clearTimeout(saveTimeout);
            saveTimeout = setTimeout(() => {
                saveNotes();
            }, 1000);
        });
    }
    
    if (notesSaveBtn) {
        notesSaveBtn.addEventListener('click', saveNotes);
    }
    
    // Load saved notes
    loadNotes();
}

function toggleNotes() {
    const notesPanel = document.getElementById('notesPanel');
    const notesBtn = document.getElementById('notesBtn');
    
    notesPanelVisible = !notesPanelVisible;
    
    if (notesPanelVisible) {
        notesPanel.classList.add('visible');
        notesBtn.classList.add('active');
    } else {
        notesPanel.classList.remove('visible');
        notesBtn.classList.remove('active');
    }
}

function closeNotes() {
    const notesPanel = document.getElementById('notesPanel');
    const notesBtn = document.getElementById('notesBtn');
    
    notesPanel.classList.remove('visible');
    notesBtn.classList.remove('active');
    notesPanelVisible = false;
}

function saveNotes() {
    const notesTextarea = document.querySelector('.notes-textarea');
    const notesSaved = document.querySelector('.notes-saved');
    
    if (notesTextarea) {
        const notes = notesTextarea.value;
        const notesData = JSON.parse(localStorage.getItem('tradingBuddy_lessonNotes') || '{}');
        notesData[currentLessonId] = notes;
        localStorage.setItem('tradingBuddy_lessonNotes', JSON.stringify(notesData));
        
        // Show saved indicator
        if (notesSaved) {
            notesSaved.textContent = 'Saved!';
            setTimeout(() => {
                notesSaved.textContent = 'Auto-saved';
            }, 2000);
        }
    }
}

function loadNotes() {
    const notesTextarea = document.querySelector('.notes-textarea');
    
    if (notesTextarea) {
        const notesData = JSON.parse(localStorage.getItem('tradingBuddy_lessonNotes') || '{}');
        notesTextarea.value = notesData[currentLessonId] || '';
    }
}

// ============================================
// BOOKMARKS FUNCTIONALITY
// ============================================

function initBookmarks() {
    const bookmarkBtn = document.getElementById('bookmarkBtn');
    
    if (bookmarkBtn) {
        bookmarkBtn.addEventListener('click', toggleBookmark);
        updateBookmarkState();
    }
}

function toggleBookmark() {
    const bookmarkBtn = document.getElementById('bookmarkBtn');
    const index = bookmarkedLessons.indexOf(currentLessonId);
    
    if (index > -1) {
        // Remove bookmark
        bookmarkedLessons.splice(index, 1);
        bookmarkBtn.classList.remove('active');
    } else {
        // Add bookmark
        bookmarkedLessons.push(currentLessonId);
        bookmarkBtn.classList.add('active');
    }
    
    saveUserData();
}

function updateBookmarkState() {
    const bookmarkBtn = document.getElementById('bookmarkBtn');
    
    if (bookmarkBtn) {
        if (bookmarkedLessons.includes(currentLessonId)) {
            bookmarkBtn.classList.add('active');
        } else {
            bookmarkBtn.classList.remove('active');
        }
    }
}

// ============================================
// PROGRESS TRACKING
// ============================================

function initProgress() {
    // Initialize progress circle gradient
    const svgs = document.querySelectorAll('.progress-circle svg, .mini-progress-ring svg');
    svgs.forEach(svg => {
        if (!svg.querySelector('defs')) {
            const defs = document.createElementNS('http://www.w3.org/2000/svg', 'defs');
            defs.innerHTML = `
                <linearGradient id="progressGradient" x1="0%" y1="0%" x2="100%" y2="0%">
                    <stop offset="0%" style="stop-color:#2563eb"/>
                    <stop offset="100%" style="stop-color:#7c3aed"/>
                </linearGradient>
            `;
            svg.insertBefore(defs, svg.firstChild);
        }
    });
    
    // Apply gradient to fill paths
    document.querySelectorAll('.progress-circle-fill').forEach(path => {
        path.style.stroke = 'url(#progressGradient)';
    });
}

// ============================================
// DATA PERSISTENCE
// ============================================

function saveUserData() {
    const userData = {
        lessonProgress,
        bookmarkedLessons,
        currentLessonId,
        lastAccessed: new Date().toISOString()
    };
    
    localStorage.setItem('tradingBuddy_courseData', JSON.stringify(userData));
}

function loadUserData() {
    const savedData = localStorage.getItem('tradingBuddy_courseData');
    
    if (savedData) {
        const userData = JSON.parse(savedData);
        lessonProgress = userData.lessonProgress || {};
        bookmarkedLessons = userData.bookmarkedLessons || [];
        
        // Apply saved progress to UI
        Object.keys(lessonProgress).forEach(lessonId => {
            if (lessonProgress[lessonId].completed) {
                const lessonItem = document.querySelector(`.lesson-item[data-lesson="${lessonId}"]`);
                if (lessonItem) {
                    lessonItem.classList.add('completed');
                    const status = lessonItem.querySelector('.lesson-status');
                    if (status) {
                        status.innerHTML = `
                            <svg width="14" height="14" viewBox="0 0 24 24" fill="currentColor">
                                <path d="M9 16.17L4.83 12l-1.42 1.41L9 19 21 7l-1.41-1.41z"/>
                            </svg>
                        `;
                    }
                }
            }
        });
        
        updateOverallProgress();
        updateBookmarkState();
    }
    
    // Load sidebar preference
    const sidebarPref = localStorage.getItem('tradingBuddy_sidebarExpanded');
    if (sidebarPref === 'false') {
        collapseSidebar();
    }
}

// ============================================
// CHART PLACEHOLDER INTERACTIONS
// ============================================

document.querySelectorAll('.chart-control-btn.expand').forEach(btn => {
    btn.addEventListener('click', () => {
        const chartContainer = btn.closest('.chart-container');
        if (chartContainer) {
            chartContainer.classList.toggle('expanded');
            
            // In a real app, this would trigger full-screen chart view
            console.log('Toggle chart expansion');
        }
    });
});

// ============================================
// QUIZ PREVIEW
// ============================================

const quizBtn = document.querySelector('.quiz-btn');
if (quizBtn) {
    quizBtn.addEventListener('click', () => {
        console.log('Start quiz for lesson:', currentLessonId);
        // In a real app, this would open the quiz modal or navigate to quiz page
    });
}

// ============================================
// KEYBOARD SHORTCUTS
// ============================================

document.addEventListener('keydown', (e) => {
    // Don't trigger shortcuts when typing in textarea
    if (e.target.tagName === 'TEXTAREA' || e.target.tagName === 'INPUT') return;
    
    switch (e.key) {
        case 'ArrowLeft':
            if (e.ctrlKey || e.metaKey) {
                goToPreviousLesson();
            }
            break;
        case 'ArrowRight':
            if (e.ctrlKey || e.metaKey) {
                goToNextLesson();
            }
            break;
        case 'b':
            if (e.ctrlKey || e.metaKey) {
                e.preventDefault();
                toggleBookmark();
            }
            break;
        case 'n':
            if (e.ctrlKey || e.metaKey) {
                e.preventDefault();
                toggleNotes();
            }
            break;
        case 'Escape':
            closeNotes();
            break;
    }
});

// ============================================
// SCROLL PROGRESS INDICATOR
// ============================================

const contentScroll = document.querySelector('.content-scroll');
if (contentScroll) {
    contentScroll.addEventListener('scroll', () => {
        const scrollTop = contentScroll.scrollTop;
        const scrollHeight = contentScroll.scrollHeight - contentScroll.clientHeight;
        const scrollPercent = Math.round((scrollTop / scrollHeight) * 100);
        
        // Could update a reading progress indicator here
        // console.log('Reading progress:', scrollPercent + '%');
    });
}

// ============================================
// EXPORT FOR EXTERNAL USE
// ============================================

window.CourseViewer = {
    navigateToLesson,
    markLessonComplete,
    toggleNotes,
    toggleBookmark,
    expandSidebar,
    collapseSidebar
};
