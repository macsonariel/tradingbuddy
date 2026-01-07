/* ============================================
   CONTENT LOADER - TradingBuddy Learning Hub
   Fetches static HTML lesson content
   ============================================ */

/**
 * ContentLoader Service
 * Handles loading static HTML content for lessons
 * 
 * Content is stored at: /static/content/lessons/{courseSlug}/{lessonSlug}/{partFile}
 * Example: /static/content/lessons/introduction-to-trading/lessons/chapter_1/1_1_defining-trading.html
 */

const ContentLoader = (function() {
    
    // Content base path
    const CONTENT_BASE_PATH = '/static/content/lessons';
    
    // Cache for loaded content
    const cache = new Map();
    
    /**
     * Fetch lesson part HTML content
     * @param {string} courseSlug - Course slug (folder name)
     * @param {string} contentFile - Relative path to content file (e.g., "market-types/01-forex.html")
     * @returns {Promise<string>} HTML content
     */
    async function fetchLessonContent(courseSlug, contentFile) {
        const path = `${CONTENT_BASE_PATH}/${courseSlug}/${contentFile}`;
        
        // Check cache first
        if (cache.has(path)) {
            console.log(`📄 Content loaded from cache: ${path}`);
            return cache.get(path);
        }
        
        try {
            const response = await fetch(path);
            
            if (!response.ok) {
                throw new Error(`Failed to load content: ${response.status} ${response.statusText}`);
            }
            
            const html = await response.text();
            
            // Cache the content
            cache.set(path, html);
            
            console.log(`📄 Content loaded: ${path}`);
            return html;
            
        } catch (error) {
            console.error(`Error loading lesson content: ${path}`, error);
            throw error;
        }
    }
    
    /**
     * Fetch content using part object directly
     * @param {string} courseSlug - Course slug
     * @param {Object} part - Part object with contentFile property
     * @returns {Promise<string>} HTML content
     */
    async function fetchPartContent(courseSlug, part) {
        if (!part.contentFile) {
            throw new Error('Part does not have a contentFile');
        }
        return fetchLessonContent(courseSlug, part.contentFile);
    }
    
    /**
     * Preload multiple lesson contents for faster navigation
     * @param {string} courseSlug - Course slug
     * @param {Array<string>} contentFiles - Array of content file paths
     * @returns {Promise<void>}
     */
    async function preloadLessonContents(courseSlug, contentFiles) {
        console.log(`📦 Preloading ${contentFiles.length} content files...`);
        
        const promises = contentFiles.map(contentFile => 
            fetchLessonContent(courseSlug, contentFile)
                .catch(err => console.warn(`Preload failed for ${contentFile}:`, err.message))
        );
        
        await Promise.all(promises);
        console.log('📦 Preload complete');
    }
    
    /**
     * Preload all content for a lesson
     * @param {string} courseSlug - Course slug
     * @param {Object} lesson - Lesson object with parts array
     * @returns {Promise<void>}
     */
    async function preloadLessonParts(courseSlug, lesson) {
        if (!lesson?.parts) return;
        
        const contentParts = lesson.parts.filter(p => p.type === 'content' && p.contentFile);
        const contentFiles = contentParts.map(p => p.contentFile);
        
        await preloadLessonContents(courseSlug, contentFiles);
    }
    
    /**
     * Preload adjacent lessons for smoother navigation
     * @param {string} courseSlug - Course slug
     * @param {Object} courseLessons - Course lessons structure
     * @param {string} currentLessonId - Current lesson ID
     * @returns {Promise<void>}
     */
    async function preloadAdjacentLessons(courseSlug, courseLessons, currentLessonId) {
        if (!courseLessons?.sections) return;
        
        // Flatten all lessons
        const allLessons = [];
        for (const section of courseLessons.sections) {
            allLessons.push(...section.lessons);
        }
        
        // Find current lesson index
        const currentIndex = allLessons.findIndex(l => l.id === currentLessonId);
        if (currentIndex === -1) return;
        
        // Get prev/next lessons
        const lessonsToPreload = [];
        if (currentIndex > 0) {
            lessonsToPreload.push(allLessons[currentIndex - 1]);
        }
        if (currentIndex < allLessons.length - 1) {
            lessonsToPreload.push(allLessons[currentIndex + 1]);
        }
        
        // Preload their content
        for (const lesson of lessonsToPreload) {
            await preloadLessonParts(courseSlug, lesson);
        }
    }
    
    /**
     * Clear content cache
     */
    function clearCache() {
        cache.clear();
        console.log('📄 Content cache cleared');
    }
    
    /**
     * Check if content is cached
     * @param {string} courseSlug
     * @param {string} contentFile
     * @returns {boolean}
     */
    function isCached(courseSlug, contentFile) {
        const path = `${CONTENT_BASE_PATH}/${courseSlug}/${contentFile}`;
        return cache.has(path);
    }
    
    /**
     * Get cache size
     * @returns {number}
     */
    function getCacheSize() {
        return cache.size;
    }
    
    /**
     * Generate placeholder content for missing lessons
     * @param {string} lessonTitle 
     * @param {string} partTitle 
     * @returns {string} HTML placeholder
     */
    function getPlaceholderContent(lessonTitle, partTitle) {
        return `
            <div class="lesson-placeholder">
                <div class="placeholder-icon">📝</div>
                <h2>${partTitle || lessonTitle}</h2>
                <p>This lesson content is coming soon.</p>
                <p class="placeholder-note">
                    Content is being developed for this section. 
                    Check back later for the full lesson.
                </p>
            </div>
        `;
    }
    
    /**
     * Fetch content with fallback to placeholder
     * @param {string} courseSlug 
     * @param {string} contentFile 
     * @param {string} lessonTitle 
     * @param {string} partTitle 
     * @returns {Promise<string>}
     */
    async function fetchWithFallback(courseSlug, contentFile, lessonTitle, partTitle) {
        try {
            return await fetchLessonContent(courseSlug, contentFile);
        } catch (error) {
            console.warn(`Using placeholder for ${contentFile}`);
            return getPlaceholderContent(lessonTitle, partTitle);
        }
    }
    
    // Public API
    return {
        fetchLessonContent,
        fetchPartContent,
        preloadLessonContents,
        preloadLessonParts,
        preloadAdjacentLessons,
        clearCache,
        isCached,
        getCacheSize,
        getPlaceholderContent,
        fetchWithFallback,
        CONTENT_BASE_PATH
    };
    
})();

// ES Module export
export { ContentLoader };
