/* ============================================
   CONSTANTS - TradingBuddy Learning Hub
   App-wide constants for the learning platform
   ============================================ */

/**
 * Application Constants
 * Central location for all shared constants
 */
const CONSTANTS = {
    
    // ==========================================
    // CONTENT PATHS
    // ==========================================
    CONTENT_BASE_PATH: '/static/content/lessons',
    
    // ==========================================
    // COURSE CATEGORIES
    // ==========================================
    CATEGORIES: {
        FUNDAMENTALS: 'fundamentals',
        METHODOLOGIES: 'methodologies',
        PSYCHOLOGY: 'psychology',
        RISK: 'risk-management'
    },
    
    // ==========================================
    // DIFFICULTY LEVELS
    // ==========================================
    LEVELS: {
        BEGINNER: 'beginner',
        INTERMEDIATE: 'intermediate',
        ADVANCED: 'advanced'
    },
    
    // ==========================================
    // PROGRESS STATUSES
    // ==========================================
    STATUS: {
        NOT_STARTED: 'not_started',
        IN_PROGRESS: 'in_progress',
        COMPLETED: 'completed'
    },
    
    // ==========================================
    // PART TYPES
    // ==========================================
    PART_TYPES: {
        CONTENT: 'content',
        QUIZ: 'quiz'
    },
    
    // ==========================================
    // QUIZ QUESTION TYPES
    // ==========================================
    QUIZ_TYPES: {
        MULTIPLE_CHOICE: 'multiple-choice',
        TRUE_FALSE: 'true-false',
        MULTI_SELECT: 'multi-select'
    },
    
    // ==========================================
    // UI SETTINGS
    // ==========================================
    AUTO_SAVE_DELAY: 1000,          // ms delay for auto-saving notes
    TOAST_DURATION: 3000,           // ms to show toast notifications
    PRELOAD_ADJACENT: true,         // Whether to preload adjacent lessons
    
    // ==========================================
    // LOCAL STORAGE KEYS
    // ==========================================
    STORAGE_KEYS: {
        SIDEBAR_STATE: 'learning_sidebar_state',
        NOTES_DRAFT: 'learning_notes_draft',
        LAST_POSITION: 'learning_last_position',
        THEME: 'learning_theme'
    },
    
    // ==========================================
    // URL PATTERNS
    // ==========================================
    URL: {
        LEARN_BASE: '/learn',
        COURSE_PATTERN: '/learn/:courseSlug',
        LESSON_PATTERN: '/learn/:courseSlug/:lessonSlug',
        PART_PATTERN: '/learn/:courseSlug/:lessonSlug/:partSlug'
    },
    
    // ==========================================
    // QUIZ SETTINGS
    // ==========================================
    QUIZ: {
        DEFAULT_PASSING_SCORE: 70,
        SHOW_EXPLANATION_DELAY: 500,  // ms delay before showing explanation
        MAX_ATTEMPTS: null            // null = unlimited
    },
    
    // ==========================================
    // ANIMATION DURATIONS
    // ==========================================
    ANIMATION: {
        FAST: 150,
        NORMAL: 300,
        SLOW: 500
    }
};

// Make CONSTANTS immutable
Object.freeze(CONSTANTS);
Object.freeze(CONSTANTS.CATEGORIES);
Object.freeze(CONSTANTS.LEVELS);
Object.freeze(CONSTANTS.STATUS);
Object.freeze(CONSTANTS.PART_TYPES);
Object.freeze(CONSTANTS.QUIZ_TYPES);
Object.freeze(CONSTANTS.STORAGE_KEYS);
Object.freeze(CONSTANTS.URL);
Object.freeze(CONSTANTS.QUIZ);
Object.freeze(CONSTANTS.ANIMATION);

// Export for ES modules
export { CONSTANTS };
export default CONSTANTS;
