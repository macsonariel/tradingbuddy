/* ============================================
   COURSE ROUTER - TradingBuddy Learning Hub
   Handles URL routing for course navigation
   ============================================ */

/**
 * URL Patterns:
 * 
 * Single-part lesson:
 * /learn/smc-fundamentals/what-is-smc
 *        │                  │
 *        course             lesson (shows only part)
 * 
 * Multi-part lesson - overview:
 * /learn/smc-fundamentals/market-structure
 *        │                  │
 *        course             lesson (shows lesson overview OR first part)
 * 
 * Multi-part lesson - specific part:
 * /learn/smc-fundamentals/market-structure/bos
 *        │                  │            │
 *        course             lesson       part
 */

class CourseRouter {
    constructor() {
        this.basePath = '/learn';
        this.currentRoute = null;
        this.onRouteChange = null;
        this.courseLessonsCache = new Map();
    }

    /**
     * Initialize router and listen for URL changes
     */
    init(onRouteChangeCallback) {
        this.onRouteChange = onRouteChangeCallback;
        
        // Listen for popstate (back/forward navigation)
        window.addEventListener('popstate', (event) => {
            this.handleRouteChange();
        });

        // Handle initial route
        this.handleRouteChange();
        
        console.log('🛤️ Course Router initialized');
    }

    /**
     * Parse current URL and extract route info
     */
    parseCurrentRoute() {
        const path = window.location.pathname;
        const hash = window.location.hash;
        
        // Support both pathname and hash-based routing
        const routePath = hash ? hash.substring(1) : path;
        
        // Check if it's a learn route
        if (!routePath.startsWith(this.basePath) && !routePath.startsWith('/learn')) {
            return null;
        }

        // Remove base path and split
        const cleanPath = routePath.replace(this.basePath, '').replace('/learn', '');
        const segments = cleanPath.split('/').filter(s => s);

        if (segments.length === 0) {
            return { type: 'hub' }; // Learning hub main page
        }

        const route = {
            type: 'course',
            courseSlug: segments[0],
            lessonSlug: segments[1] || null,
            partSlug: segments[2] || null
        };

        return route;
    }

    /**
     * Handle route changes
     */
    handleRouteChange() {
        const route = this.parseCurrentRoute();
        this.currentRoute = route;

        if (this.onRouteChange && route) {
            this.onRouteChange(route);
        }
    }

    /**
     * Navigate to a course
     */
    navigateToCourse(courseSlug) {
        this.navigate(`${this.basePath}/${courseSlug}`);
    }

    /**
     * Navigate to a lesson
     */
    navigateToLesson(courseSlug, lessonSlug) {
        this.navigate(`${this.basePath}/${courseSlug}/${lessonSlug}`);
    }

    /**
     * Navigate to a specific part
     */
    navigateToPart(courseSlug, lessonSlug, partSlug) {
        // For single-part lessons with "main" part, don't show part in URL
        if (partSlug === 'main') {
            this.navigate(`${this.basePath}/${courseSlug}/${lessonSlug}`);
        } else {
            this.navigate(`${this.basePath}/${courseSlug}/${lessonSlug}/${partSlug}`);
        }
    }

    /**
     * Core navigation function
     */
    navigate(path) {
        // Use hash-based routing for SPA compatibility
        const useHash = true; // Set to false for history API routing
        
        if (useHash) {
            window.location.hash = path;
        } else {
            window.history.pushState({}, '', path);
        }
        
        this.handleRouteChange();
    }

    /**
     * Go back in history
     */
    goBack() {
        window.history.back();
    }

    /**
     * Navigate to learning hub
     */
    navigateToHub() {
        this.navigate(this.basePath);
    }

    /**
     * Build URL for a course/lesson/part
     */
    buildUrl(courseSlug, lessonSlug = null, partSlug = null) {
        let url = `${this.basePath}/${courseSlug}`;
        
        if (lessonSlug) {
            url += `/${lessonSlug}`;
            
            if (partSlug && partSlug !== 'main') {
                url += `/${partSlug}`;
            }
        }
        
        return url;
    }

    /**
     * Build content file path from route
     */
    buildContentPath(courseSlug, lessonSlug, partSlug, partOrder = 1) {
        // Format: /static/content/lessons/{course}/{lesson}/{##-part}.html
        const paddedOrder = String(partOrder).padStart(2, '0');
        return `/static/content/lessons/${courseSlug}/${lessonSlug}/${paddedOrder}-${partSlug}.html`;
    }

    /**
     * Get current route info
     */
    getCurrentRoute() {
        return this.currentRoute || this.parseCurrentRoute();
    }

    /**
     * Check if currently on a specific course
     */
    isOnCourse(courseSlug) {
        const route = this.getCurrentRoute();
        return route?.courseSlug === courseSlug;
    }

    /**
     * Check if currently on a specific lesson
     */
    isOnLesson(courseSlug, lessonSlug) {
        const route = this.getCurrentRoute();
        return route?.courseSlug === courseSlug && route?.lessonSlug === lessonSlug;
    }

    /**
     * Resolve the actual part to display for a lesson
     * - Single-part lessons: show "main"
     * - Multi-part without part slug: show first part or overview
     * - Multi-part with part slug: show that part
     */
    resolvePartToShow(route, lesson) {
        if (!lesson || !lesson.parts) {
            return null;
        }

        const parts = lesson.parts.filter(p => p.type === 'content'); // Exclude quizzes for now
        
        // If only one part, it's "main"
        if (parts.length === 1) {
            return parts[0];
        }

        // If part slug provided, find it
        if (route.partSlug) {
            const part = parts.find(p => p.slug === route.partSlug);
            if (part) return part;
        }

        // Default to first part
        return parts[0];
    }

    /**
     * Get next part in sequence
     */
    getNextPart(lesson, currentPartSlug) {
        if (!lesson || !lesson.parts) return null;
        
        const parts = lesson.parts.filter(p => p.type === 'content');
        const currentIndex = parts.findIndex(p => p.slug === currentPartSlug);
        
        if (currentIndex >= 0 && currentIndex < parts.length - 1) {
            return parts[currentIndex + 1];
        }
        
        // Check if there's a quiz next
        const quiz = lesson.parts.find(p => p.type === 'quiz');
        if (quiz && currentIndex === parts.length - 1) {
            return quiz;
        }
        
        return null;
    }

    /**
     * Get previous part in sequence
     */
    getPreviousPart(lesson, currentPartSlug) {
        if (!lesson || !lesson.parts) return null;
        
        const parts = lesson.parts.filter(p => p.type === 'content');
        const currentIndex = parts.findIndex(p => p.slug === currentPartSlug);
        
        if (currentIndex > 0) {
            return parts[currentIndex - 1];
        }
        
        return null;
    }
}

// Export singleton instance
const courseRouter = new CourseRouter();

// Make available globally
if (typeof window !== 'undefined') {
    window.courseRouter = courseRouter;
}

export default courseRouter;
