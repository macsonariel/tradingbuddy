/* ============================================
   PROGRESS SERVICE - TradingBuddy Learning Hub
   Handles course progress tracking with parts-based schema
   ============================================ */

/**
 * Progress Schema:
 * users/{userId}/courseProgress/{courseId}
 * {
 *   courseId: "smc-fundamentals",
 *   status: "in_progress" | "completed" | "not_started",
 *   progressPercent: 35,
 *   startedAt: timestamp,
 *   lastAccessedAt: timestamp,
 *   completedAt: null | timestamp,
 *   currentPosition: {
 *     sectionId: "foundations",
 *     lessonId: "market-structure",
 *     partId: "bos"
 *   },
 *   lessonProgress: {
 *     "what-is-smc": {
 *       status: "completed",
 *       completedParts: ["main"],
 *       completedAt: timestamp
 *     },
 *     "market-structure": {
 *       status: "in_progress",
 *       completedParts: ["basics"],
 *       completedAt: null
 *     }
 *   }
 * }
 */

class ProgressService {
    constructor() {
        this.cache = new Map();
        this.firestoreService = null;
    }

    /**
     * Initialize with Firestore service reference
     */
    init(firestoreService) {
        this.firestoreService = firestoreService;
        console.log('📊 Progress Service initialized');
    }

    /**
     * Get course progress from cache or Firestore
     */
    async getCourseProgress(courseId) {
        // Check cache first
        if (this.cache.has(courseId)) {
            return this.cache.get(courseId);
        }

        // Fetch from Firestore
        if (this.firestoreService) {
            try {
                const progress = await this.firestoreService.getCourseProgress(courseId);
                if (progress) {
                    this.cache.set(courseId, progress);
                    return progress;
                }
            } catch (error) {
                console.error('Error fetching progress:', error);
            }
        }

        // Return default progress structure
        return this.createDefaultProgress(courseId);
    }

    /**
     * Create default progress structure for a course
     */
    createDefaultProgress(courseId) {
        return {
            courseId,
            status: 'not_started',
            progressPercent: 0,
            startedAt: null,
            lastAccessedAt: null,
            completedAt: null,
            currentPosition: null,
            lessonProgress: {}
        };
    }

    /**
     * Start a course (first time opening)
     */
    async startCourse(courseId, firstSection, firstLesson, firstPart) {
        const progress = {
            courseId,
            status: 'in_progress',
            progressPercent: 0,
            startedAt: new Date().toISOString(),
            lastAccessedAt: new Date().toISOString(),
            completedAt: null,
            currentPosition: {
                sectionId: firstSection,
                lessonId: firstLesson,
                partId: firstPart
            },
            lessonProgress: {}
        };

        await this.saveProgress(courseId, progress);
        return progress;
    }

    /**
     * Update current position (when navigating)
     */
    async updateCurrentPosition(courseId, sectionId, lessonId, partId) {
        const progress = await this.getCourseProgress(courseId);
        
        progress.currentPosition = {
            sectionId,
            lessonId,
            partId
        };
        progress.lastAccessedAt = new Date().toISOString();
        
        if (progress.status === 'not_started') {
            progress.status = 'in_progress';
            progress.startedAt = new Date().toISOString();
        }

        await this.saveProgress(courseId, progress);
        return progress;
    }

    /**
     * Mark a part as completed
     */
    async completePart(courseId, lessonId, partId, lessonParts) {
        const progress = await this.getCourseProgress(courseId);
        
        // Initialize lesson progress if needed
        if (!progress.lessonProgress[lessonId]) {
            progress.lessonProgress[lessonId] = {
                status: 'in_progress',
                completedParts: [],
                completedAt: null
            };
        }

        const lessonProg = progress.lessonProgress[lessonId];
        
        // Add part to completed if not already there
        if (!lessonProg.completedParts.includes(partId)) {
            lessonProg.completedParts.push(partId);
        }

        // Check if all parts are completed
        const allPartsCompleted = lessonParts.every(
            part => lessonProg.completedParts.includes(part.id)
        );

        if (allPartsCompleted) {
            lessonProg.status = 'completed';
            lessonProg.completedAt = new Date().toISOString();
        }

        progress.lastAccessedAt = new Date().toISOString();
        
        // Recalculate overall progress
        progress.progressPercent = this.calculateProgressPercent(progress, lessonParts.length);

        await this.saveProgress(courseId, progress);
        return progress;
    }

    /**
     * Mark a lesson as completed (all parts done)
     */
    async completeLesson(courseId, lessonId) {
        const progress = await this.getCourseProgress(courseId);
        
        if (progress.lessonProgress[lessonId]) {
            progress.lessonProgress[lessonId].status = 'completed';
            progress.lessonProgress[lessonId].completedAt = new Date().toISOString();
        }

        progress.lastAccessedAt = new Date().toISOString();

        await this.saveProgress(courseId, progress);
        return progress;
    }

    /**
     * Check if a specific part is completed
     */
    isPartCompleted(progress, lessonId, partId) {
        const lessonProg = progress.lessonProgress?.[lessonId];
        if (!lessonProg) return false;
        return lessonProg.completedParts?.includes(partId) || false;
    }

    /**
     * Check if a lesson is completed
     */
    isLessonCompleted(progress, lessonId) {
        const lessonProg = progress.lessonProgress?.[lessonId];
        return lessonProg?.status === 'completed';
    }

    /**
     * Get next incomplete part in a lesson
     */
    getNextIncompletePart(progress, lessonId, lessonParts) {
        const lessonProg = progress.lessonProgress?.[lessonId];
        const completedParts = lessonProg?.completedParts || [];
        
        for (const part of lessonParts) {
            if (!completedParts.includes(part.id)) {
                return part;
            }
        }
        return null; // All parts completed
    }

    /**
     * Calculate overall progress percentage
     */
    calculateProgressPercent(progress, totalLessons) {
        const lessonProgress = progress.lessonProgress || {};
        const completedLessons = Object.values(lessonProgress)
            .filter(lp => lp.status === 'completed').length;
        
        return Math.round((completedLessons / totalLessons) * 100);
    }

    /**
     * Mark entire course as completed
     */
    async completeCourse(courseId) {
        const progress = await this.getCourseProgress(courseId);
        
        progress.status = 'completed';
        progress.progressPercent = 100;
        progress.completedAt = new Date().toISOString();
        progress.lastAccessedAt = new Date().toISOString();

        await this.saveProgress(courseId, progress);
        return progress;
    }

    /**
     * Save progress to Firestore and cache
     */
    async saveProgress(courseId, progress) {
        this.cache.set(courseId, progress);

        if (this.firestoreService) {
            try {
                await this.firestoreService.updateCourseProgress(courseId, progress);
                console.log(`✅ Progress saved for course ${courseId}`);
            } catch (error) {
                console.error('Error saving progress:', error);
            }
        }

        // Also save to localStorage as backup
        this.saveToLocalStorage(courseId, progress);
    }

    /**
     * Save to localStorage as backup
     */
    saveToLocalStorage(courseId, progress) {
        try {
            const key = `tradingBuddy_courseProgress_${courseId}`;
            localStorage.setItem(key, JSON.stringify(progress));
        } catch (error) {
            console.error('Error saving to localStorage:', error);
        }
    }

    /**
     * Load from localStorage (fallback)
     */
    loadFromLocalStorage(courseId) {
        try {
            const key = `tradingBuddy_courseProgress_${courseId}`;
            const data = localStorage.getItem(key);
            return data ? JSON.parse(data) : null;
        } catch (error) {
            console.error('Error loading from localStorage:', error);
            return null;
        }
    }

    /**
     * Clear cache (useful when logging out)
     */
    clearCache() {
        this.cache.clear();
    }

    /**
     * Get all in-progress courses
     */
    async getInProgressCourses() {
        // This would need to query Firestore for all course progress docs
        // For now, return from cache
        const inProgress = [];
        for (const [courseId, progress] of this.cache) {
            if (progress.status === 'in_progress') {
                inProgress.push({ courseId, ...progress });
            }
        }
        return inProgress;
    }
}

// Export singleton instance
const progressService = new ProgressService();

// Make available globally
if (typeof window !== 'undefined') {
    window.progressService = progressService;
}

export default progressService;
