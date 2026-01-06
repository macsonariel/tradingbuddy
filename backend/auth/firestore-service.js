/**
 * Firestore Data Service
 * Handles all Firestore database operations for TradingBuddy
 * Works in DEV_MODE with real Firestore data using the sample user
 */

import { db, DEV_MODE, DEV_USER } from './firebase-config.js';
import { 
    doc, 
    getDoc, 
    getDocs,
    setDoc, 
    updateDoc,
    deleteDoc,
    collection,
    query,
    where,
    orderBy,
    limit,
    serverTimestamp 
} from 'https://www.gstatic.com/firebasejs/10.7.1/firebase-firestore.js';

/**
 * Check if Firestore is available
 */
function isFirestoreAvailable() {
    if (!db) {
        console.warn('⚠️ Firestore not initialized. Add Firebase config in backend/auth/config.js');
        return false;
    }
    return true;
}

/**
 * Get the current user ID (real or dev)
 */
function getCurrentUserId() {
    if (DEV_MODE) {
        return DEV_USER.uid;
    }
    // Import auth service dynamically to avoid circular dependency
    return window.authService?.currentUser?.uid || null;
}

// ==========================================
// USER DATA
// ==========================================

/**
 * Get user profile data
 */
export async function getUserProfile(uid = getCurrentUserId()) {
    if (!uid || !isFirestoreAvailable()) return null;
    
    try {
        const userDoc = await getDoc(doc(db, 'users', uid));
        return userDoc.exists() ? userDoc.data() : null;
    } catch (error) {
        console.error('Error fetching user profile:', error);
        return null;
    }
}

/**
 * Update user profile
 */
export async function updateUserProfile(data, uid = getCurrentUserId()) {
    if (!uid || !isFirestoreAvailable()) return { success: false, error: 'Firestore not available' };
    
    try {
        await updateDoc(doc(db, 'users', uid), {
            ...data,
            lastActiveAt: serverTimestamp()
        });
        return { success: true };
    } catch (error) {
        console.error('Error updating user profile:', error);
        return { success: false, error: error.message };
    }
}

// ==========================================
// USER SETTINGS
// ==========================================

/**
 * Get user settings/preferences
 */
export async function getUserSettings(uid = getCurrentUserId()) {
    if (!uid || !isFirestoreAvailable()) return null;
    
    try {
        const settingsDoc = await getDoc(doc(db, 'users', uid, 'settings', 'preferences'));
        return settingsDoc.exists() ? settingsDoc.data() : null;
    } catch (error) {
        console.error('Error fetching user settings:', error);
        return null;
    }
}

/**
 * Update user settings
 */
export async function updateUserSettings(settings, uid = getCurrentUserId()) {
    if (!uid) return { success: false, error: 'Not authenticated' };
    
    try {
        await updateDoc(doc(db, 'users', uid, 'settings', 'preferences'), {
            ...settings,
            updatedAt: serverTimestamp()
        });
        return { success: true };
    } catch (error) {
        console.error('Error updating settings:', error);
        return { success: false, error: error.message };
    }
}

// ==========================================
// TRADING JOURNAL
// ==========================================

/**
 * Get all trades for user
 */
export async function getTrades(uid = getCurrentUserId(), options = {}) {
    if (!uid) return [];
    
    try {
        const tradesRef = collection(db, 'users', uid, 'trades');
        let q = query(tradesRef, orderBy('entryTime', 'desc'));
        
        if (options.limit) {
            q = query(q, limit(options.limit));
        }
        
        const snapshot = await getDocs(q);
        return snapshot.docs.map(doc => ({ id: doc.id, ...doc.data() }));
    } catch (error) {
        console.error('Error fetching trades:', error);
        return [];
    }
}

/**
 * Get single trade
 */
export async function getTrade(tradeId, uid = getCurrentUserId()) {
    if (!uid) return null;
    
    try {
        const tradeDoc = await getDoc(doc(db, 'users', uid, 'trades', tradeId));
        return tradeDoc.exists() ? { id: tradeDoc.id, ...tradeDoc.data() } : null;
    } catch (error) {
        console.error('Error fetching trade:', error);
        return null;
    }
}

/**
 * Add new trade
 */
export async function addTrade(tradeData, uid = getCurrentUserId()) {
    if (!uid) return { success: false, error: 'Not authenticated' };
    
    try {
        const tradeId = `trade_${Date.now()}`;
        await setDoc(doc(db, 'users', uid, 'trades', tradeId), {
            tradeId,
            ...tradeData,
            createdAt: serverTimestamp(),
            updatedAt: serverTimestamp()
        });
        return { success: true, tradeId };
    } catch (error) {
        console.error('Error adding trade:', error);
        return { success: false, error: error.message };
    }
}

/**
 * Update trade
 */
export async function updateTrade(tradeId, tradeData, uid = getCurrentUserId()) {
    if (!uid) return { success: false, error: 'Not authenticated' };
    
    try {
        await updateDoc(doc(db, 'users', uid, 'trades', tradeId), {
            ...tradeData,
            updatedAt: serverTimestamp()
        });
        return { success: true };
    } catch (error) {
        console.error('Error updating trade:', error);
        return { success: false, error: error.message };
    }
}

/**
 * Delete trade
 */
export async function deleteTrade(tradeId, uid = getCurrentUserId()) {
    if (!uid) return { success: false, error: 'Not authenticated' };
    
    try {
        await deleteDoc(doc(db, 'users', uid, 'trades', tradeId));
        return { success: true };
    } catch (error) {
        console.error('Error deleting trade:', error);
        return { success: false, error: error.message };
    }
}

/**
 * Get journal stats
 */
export async function getJournalStats(uid = getCurrentUserId()) {
    if (!uid) return null;
    
    try {
        const statsDoc = await getDoc(doc(db, 'users', uid, 'journalStats', 'stats'));
        return statsDoc.exists() ? statsDoc.data() : null;
    } catch (error) {
        console.error('Error fetching journal stats:', error);
        return null;
    }
}

// ==========================================
// LEARNING HUB
// ==========================================

/**
 * Get all courses
 */
export async function getCourses() {
    if (!isFirestoreAvailable()) return [];
    
    try {
        const coursesRef = collection(db, 'courses');
        // Simple query - filter and sort client-side to avoid index requirements
        const snapshot = await getDocs(coursesRef);
        const courses = snapshot.docs
            .map(doc => ({ id: doc.id, ...doc.data() }))
            .filter(course => course.isPublished !== false)
            .sort((a, b) => (a.sortOrder || 0) - (b.sortOrder || 0));
        return courses;
    } catch (error) {
        console.error('Error fetching courses:', error);
        return [];
    }
}

/**
 * Get all learning paths
 */
export async function getLearningPaths() {
    if (!isFirestoreAvailable()) return [];
    
    try {
        const pathsRef = collection(db, 'learningPaths');
        // Simple query - filter and sort client-side to avoid index requirements
        const snapshot = await getDocs(pathsRef);
        const paths = snapshot.docs
            .map(doc => ({ id: doc.id, ...doc.data() }))
            .filter(path => path.isPublished !== false)
            .sort((a, b) => (a.sortOrder || 0) - (b.sortOrder || 0));
        return paths;
    } catch (error) {
        console.error('Error fetching learning paths:', error);
        return [];
    }
}

/**
 * Get single course
 */
export async function getCourse(courseId) {
    try {
        const courseDoc = await getDoc(doc(db, 'courses', String(courseId)));
        return courseDoc.exists() ? { id: courseDoc.id, ...courseDoc.data() } : null;
    } catch (error) {
        console.error('Error fetching course:', error);
        return null;
    }
}

/**
 * Get course by slug
 */
export async function getCourseBySlug(slug) {
    if (!isFirestoreAvailable()) return null;
    
    try {
        const coursesRef = collection(db, 'courses');
        const snapshot = await getDocs(coursesRef);
        const course = snapshot.docs
            .map(doc => ({ id: doc.id, ...doc.data() }))
            .find(c => c.slug === slug);
        return course || null;
    } catch (error) {
        console.error('Error fetching course by slug:', error);
        return null;
    }
}

/**
 * Get course lessons (sections > lessons > parts structure)
 */
export async function getCourseLessons(courseId) {
    if (!isFirestoreAvailable()) return null;
    
    try {
        const lessonsRef = collection(db, 'courseLessons');
        const snapshot = await getDocs(lessonsRef);
        const courseLessons = snapshot.docs
            .map(doc => ({ id: doc.id, ...doc.data() }))
            .find(cl => cl.courseId === String(courseId));
        return courseLessons || null;
    } catch (error) {
        console.error('Error fetching course lessons:', error);
        return null;
    }
}

/**
 * Get quiz by ID
 */
export async function getQuiz(quizId) {
    if (!isFirestoreAvailable()) return null;
    
    try {
        const quizDoc = await getDoc(doc(db, 'quizzes', quizId));
        return quizDoc.exists() ? { id: quizDoc.id, ...quizDoc.data() } : null;
    } catch (error) {
        console.error('Error fetching quiz:', error);
        return null;
    }
}

/**
 * Get user's learning progress
 */
export async function getLearningProgress(uid = getCurrentUserId()) {
    if (!uid) return null;
    
    try {
        const progressDoc = await getDoc(doc(db, 'users', uid, 'learningProgress', 'progress'));
        return progressDoc.exists() ? progressDoc.data() : null;
    } catch (error) {
        console.error('Error fetching learning progress:', error);
        return null;
    }
}

/**
 * Get user's progress for a specific course
 */
export async function getCourseProgress(courseId, uid = getCurrentUserId()) {
    if (!uid) return null;
    
    try {
        const progressDoc = await getDoc(doc(db, 'users', uid, 'courseProgress', String(courseId)));
        return progressDoc.exists() ? progressDoc.data() : null;
    } catch (error) {
        console.error('Error fetching course progress:', error);
        return null;
    }
}

/**
 * Update course progress (legacy - use startCourse/markPartComplete instead)
 */
export async function updateCourseProgress(courseId, progressData, uid = getCurrentUserId()) {
    if (!uid) return { success: false, error: 'Not authenticated' };
    
    try {
        const progressRef = doc(db, 'users', uid, 'courseProgress', String(courseId));
        const existing = await getDoc(progressRef);
        
        if (existing.exists()) {
            await updateDoc(progressRef, {
                ...progressData,
                lastAccessedAt: serverTimestamp()
            });
        } else {
            await setDoc(progressRef, {
                courseId: String(courseId),
                status: 'in_progress',
                progressPercent: 0,
                startedAt: serverTimestamp(),
                lastAccessedAt: serverTimestamp(),
                currentPosition: null,
                lessonProgress: {},
                ...progressData
            });
        }
        return { success: true };
    } catch (error) {
        console.error('Error updating course progress:', error);
        return { success: false, error: error.message };
    }
}

/**
 * Start a course (first time opening)
 * Creates initial progress document with first lesson position
 */
export async function startCourse(courseId, firstLessonId, firstPartId, sectionId, uid = getCurrentUserId()) {
    if (!uid) return { success: false, error: 'Not authenticated' };
    
    try {
        const progressRef = doc(db, 'users', uid, 'courseProgress', String(courseId));
        const learningProgressRef = doc(db, 'users', uid, 'learningProgress', 'progress');
        
        // Create course progress
        await setDoc(progressRef, {
            courseId: String(courseId),
            status: 'in_progress',
            progressPercent: 0,
            startedAt: serverTimestamp(),
            lastAccessedAt: serverTimestamp(),
            completedAt: null,
            timeSpent: 0,
            currentPosition: {
                sectionId: sectionId,
                lessonId: firstLessonId,
                partId: firstPartId
            },
            lessonProgress: {}
        });
        
        // Update global learning progress
        const learningDoc = await getDoc(learningProgressRef);
        if (learningDoc.exists()) {
            await updateDoc(learningProgressRef, {
                totalCoursesStarted: (learningDoc.data().totalCoursesStarted || 0) + 1,
                lastActiveAt: serverTimestamp()
            });
        } else {
            await setDoc(learningProgressRef, {
                experienceLevel: null,
                totalCoursesStarted: 1,
                totalCoursesCompleted: 0,
                totalPartsCompleted: 0,
                totalTimeSpent: 0,
                lastActiveAt: serverTimestamp()
            });
        }
        
        return { success: true };
    } catch (error) {
        console.error('Error starting course:', error);
        return { success: false, error: error.message };
    }
}

/**
 * Update current position in a course
 */
export async function updateCurrentPosition(courseId, sectionId, lessonId, partId, uid = getCurrentUserId()) {
    if (!uid) return { success: false, error: 'Not authenticated' };
    
    try {
        const progressRef = doc(db, 'users', uid, 'courseProgress', String(courseId));
        
        await updateDoc(progressRef, {
            currentPosition: { sectionId, lessonId, partId },
            lastAccessedAt: serverTimestamp()
        });
        
        return { success: true };
    } catch (error) {
        console.error('Error updating current position:', error);
        return { success: false, error: error.message };
    }
}

/**
 * Mark a part as complete and calculate progress
 * @param {string} courseId 
 * @param {string} lessonId 
 * @param {string} partId 
 * @param {Object} courseLessons - The course lessons structure for calculating progress
 */
export async function markPartComplete(courseId, lessonId, partId, courseLessons, uid = getCurrentUserId()) {
    if (!uid) return { success: false, error: 'Not authenticated' };
    
    try {
        const progressRef = doc(db, 'users', uid, 'courseProgress', String(courseId));
        const learningProgressRef = doc(db, 'users', uid, 'learningProgress', 'progress');
        
        // Get current progress
        const progressDoc = await getDoc(progressRef);
        if (!progressDoc.exists()) {
            return { success: false, error: 'Course not started' };
        }
        
        const currentProgress = progressDoc.data();
        const lessonProgress = currentProgress.lessonProgress || {};
        
        // Initialize lesson progress if needed
        if (!lessonProgress[lessonId]) {
            lessonProgress[lessonId] = {
                status: 'in_progress',
                completedParts: [],
                completedAt: null
            };
        }
        
        // Add part to completed if not already there
        if (!lessonProgress[lessonId].completedParts.includes(partId)) {
            lessonProgress[lessonId].completedParts.push(partId);
        }
        
        // Check if all content parts in lesson are complete
        const lesson = findLesson(courseLessons, lessonId);
        if (lesson) {
            const contentParts = lesson.parts.filter(p => p.type === 'content');
            const allPartsComplete = contentParts.every(
                p => lessonProgress[lessonId].completedParts.includes(p.id)
            );
            
            if (allPartsComplete) {
                lessonProgress[lessonId].status = 'completed';
                lessonProgress[lessonId].completedAt = new Date().toISOString();
            }
        }
        
        // Calculate new overall progress
        const newProgressPercent = calculateProgressPercent(courseLessons, lessonProgress);
        const isCourseComplete = newProgressPercent >= 100;
        
        // Get next position
        const nextPosition = getNextPosition(courseLessons, lessonId, partId);
        
        // Update course progress
        await updateDoc(progressRef, {
            progressPercent: newProgressPercent,
            status: isCourseComplete ? 'completed' : 'in_progress',
            completedAt: isCourseComplete ? serverTimestamp() : null,
            lastAccessedAt: serverTimestamp(),
            currentPosition: nextPosition || currentProgress.currentPosition,
            lessonProgress: lessonProgress
        });
        
        // Update global learning progress
        const learningDoc = await getDoc(learningProgressRef);
        const updates = {
            totalPartsCompleted: (learningDoc.data()?.totalPartsCompleted || 0) + 1,
            lastActiveAt: serverTimestamp()
        };
        
        if (isCourseComplete) {
            updates.totalCoursesCompleted = (learningDoc.data()?.totalCoursesCompleted || 0) + 1;
        }
        
        await updateDoc(learningProgressRef, updates);
        
        return {
            success: true,
            progressPercent: newProgressPercent,
            lessonProgress: lessonProgress[lessonId],
            isLessonComplete: lessonProgress[lessonId].status === 'completed',
            isCourseComplete: isCourseComplete,
            nextPosition: nextPosition
        };
    } catch (error) {
        console.error('Error marking part complete:', error);
        return { success: false, error: error.message };
    }
}

// ==========================================
// HELPER FUNCTIONS FOR PROGRESS
// ==========================================

/**
 * Find a lesson within course lessons structure
 */
function findLesson(courseLessons, lessonId) {
    if (!courseLessons?.sections) return null;
    for (const section of courseLessons.sections) {
        const lesson = section.lessons.find(l => l.id === lessonId);
        if (lesson) return lesson;
    }
    return null;
}

/**
 * Calculate overall course progress percentage
 */
function calculateProgressPercent(courseLessons, lessonProgress) {
    if (!courseLessons?.sections) return 0;
    
    let totalParts = 0;
    let completedParts = 0;
    
    for (const section of courseLessons.sections) {
        for (const lesson of section.lessons) {
            const contentParts = lesson.parts.filter(p => p.type === 'content');
            totalParts += contentParts.length;
            
            const progress = lessonProgress[lesson.id];
            if (progress?.completedParts) {
                completedParts += progress.completedParts.filter(
                    partId => contentParts.some(p => p.id === partId)
                ).length;
            }
        }
    }
    
    if (totalParts === 0) return 0;
    return Math.round((completedParts / totalParts) * 100);
}

/**
 * Get next position after completing a part
 */
function getNextPosition(courseLessons, currentLessonId, currentPartId) {
    if (!courseLessons?.sections) return null;
    
    const allItems = [];
    
    // Flatten structure
    for (const section of courseLessons.sections) {
        for (const lesson of section.lessons) {
            for (const part of lesson.parts) {
                if (part.type === 'content') {
                    allItems.push({
                        sectionId: section.id,
                        lessonId: lesson.id,
                        partId: part.id
                    });
                }
            }
        }
    }
    
    // Find current index
    const currentIndex = allItems.findIndex(
        item => item.lessonId === currentLessonId && item.partId === currentPartId
    );
    
    // Return next item or null if at end
    if (currentIndex >= 0 && currentIndex < allItems.length - 1) {
        return allItems[currentIndex + 1];
    }
    return null;
}

// ==========================================
// LESSON NOTES
// ==========================================

/**
 * Get note for a specific lesson
 */
export async function getNote(lessonId, uid = getCurrentUserId()) {
    if (!uid) return '';
    
    try {
        const noteDoc = await getDoc(doc(db, 'users', uid, 'lessonNotes', lessonId));
        return noteDoc.exists() ? noteDoc.data().content : '';
    } catch (error) {
        console.error('Error fetching note:', error);
        return '';
    }
}

/**
 * Save note for a lesson
 */
export async function saveNote(lessonId, courseId, content, uid = getCurrentUserId()) {
    if (!uid) return { success: false, error: 'Not authenticated' };
    
    try {
        const noteRef = doc(db, 'users', uid, 'lessonNotes', lessonId);
        
        if (content.trim() === '') {
            // Delete note if empty
            await deleteDoc(noteRef);
        } else {
            await setDoc(noteRef, {
                lessonId,
                courseId,
                content,
                updatedAt: serverTimestamp()
            });
        }
        return { success: true };
    } catch (error) {
        console.error('Error saving note:', error);
        return { success: false, error: error.message };
    }
}

/**
 * Get all notes, optionally filtered by course
 */
export async function getAllNotes(courseId = null, uid = getCurrentUserId()) {
    if (!uid) return {};
    
    try {
        const notesRef = collection(db, 'users', uid, 'lessonNotes');
        let q = notesRef;
        
        if (courseId) {
            q = query(notesRef, where('courseId', '==', String(courseId)));
        }
        
        const snapshot = await getDocs(q);
        
        const notes = {};
        snapshot.forEach(doc => {
            notes[doc.id] = doc.data();
        });
        return notes;
    } catch (error) {
        console.error('Error fetching all notes:', error);
        return {};
    }
}

// ==========================================
// BOOKMARKS
// ==========================================

/**
 * Get user's bookmarks
 */
export async function getBookmarks(uid = getCurrentUserId()) {
    if (!uid) return { courses: [], lessons: [] };
    
    try {
        const bookmarksDoc = await getDoc(doc(db, 'users', uid, 'bookmarks', 'data'));
        if (!bookmarksDoc.exists()) return { courses: [], lessons: [] };
        return bookmarksDoc.data();
    } catch (error) {
        console.error('Error fetching bookmarks:', error);
        return { courses: [], lessons: [] };
    }
}

/**
 * Toggle course bookmark
 */
export async function toggleCourseBookmark(courseId, uid = getCurrentUserId()) {
    if (!uid) return { success: false, error: 'Not authenticated' };
    
    try {
        const bookmarksRef = doc(db, 'users', uid, 'bookmarks', 'data');
        const bookmarksDoc = await getDoc(bookmarksRef);
        const currentBookmarks = bookmarksDoc.exists() ? bookmarksDoc.data().courses || [] : [];
        
        const isBookmarked = currentBookmarks.includes(courseId);
        const newBookmarks = isBookmarked
            ? currentBookmarks.filter(id => id !== courseId)
            : [...currentBookmarks, courseId];
        
        await setDoc(bookmarksRef, { courses: newBookmarks }, { merge: true });
        
        return { success: true, isBookmarked: !isBookmarked };
    } catch (error) {
        console.error('Error toggling course bookmark:', error);
        return { success: false, error: error.message };
    }
}

/**
 * Toggle lesson bookmark
 */
export async function toggleLessonBookmark(lessonId, uid = getCurrentUserId()) {
    if (!uid) return { success: false, error: 'Not authenticated' };
    
    try {
        const bookmarksRef = doc(db, 'users', uid, 'bookmarks', 'data');
        const bookmarksDoc = await getDoc(bookmarksRef);
        const currentBookmarks = bookmarksDoc.exists() ? bookmarksDoc.data().lessons || [] : [];
        
        const isBookmarked = currentBookmarks.includes(lessonId);
        const newBookmarks = isBookmarked
            ? currentBookmarks.filter(id => id !== lessonId)
            : [...currentBookmarks, lessonId];
        
        await setDoc(bookmarksRef, { lessons: newBookmarks }, { merge: true });
        
        return { success: true, isBookmarked: !isBookmarked };
    } catch (error) {
        console.error('Error toggling lesson bookmark:', error);
        return { success: false, error: error.message };
    }
}

// ==========================================
// QUIZ ATTEMPTS
// ==========================================

/**
 * Get quiz attempts for a specific quiz
 */
export async function getQuizAttempts(quizId, uid = getCurrentUserId()) {
    if (!uid) return [];
    
    try {
        const attemptsRef = collection(db, 'users', uid, 'quizAttempts');
        const q = query(
            attemptsRef,
            where('quizId', '==', quizId),
            orderBy('attemptNumber', 'desc')
        );
        const snapshot = await getDocs(q);
        return snapshot.docs.map(doc => doc.data());
    } catch (error) {
        console.error('Error fetching quiz attempts:', error);
        return [];
    }
}

/**
 * Save a quiz attempt
 */
export async function saveQuizAttempt(quizId, courseId, lessonId, score, maxScore, answers, timeSpent, uid = getCurrentUserId()) {
    if (!uid) return { success: false, error: 'Not authenticated' };
    
    try {
        // Get previous attempts count
        const attempts = await getQuizAttempts(quizId, uid);
        const attemptNumber = attempts.length + 1;
        
        // Get quiz to check passing score
        const quiz = await getQuiz(quizId);
        const percentage = Math.round((score / maxScore) * 100);
        const passed = percentage >= (quiz?.passingScore || 70);
        
        const attemptId = `${quizId}_${attemptNumber}`;
        
        await setDoc(doc(db, 'users', uid, 'quizAttempts', attemptId), {
            quizId,
            courseId,
            lessonId,
            attemptNumber,
            score,
            maxScore,
            percentage,
            passed,
            answers,
            timeSpent,
            completedAt: serverTimestamp()
        });
        
        return { success: true, attemptId, percentage, passed };
    } catch (error) {
        console.error('Error saving quiz attempt:', error);
        return { success: false, error: error.message };
    }
}

// ==========================================
// WATCHLIST
// ==========================================

/**
 * Get user's watchlist
 */
export async function getWatchlist(uid = getCurrentUserId()) {
    if (!uid) return [];
    
    try {
        const watchlistRef = collection(db, 'users', uid, 'watchlist');
        const snapshot = await getDocs(query(watchlistRef, orderBy('sortOrder', 'asc')));
        return snapshot.docs.map(doc => ({ id: doc.id, ...doc.data() }));
    } catch (error) {
        console.error('Error fetching watchlist:', error);
        return [];
    }
}

/**
 * Add symbol to watchlist
 */
export async function addToWatchlist(symbol, data = {}, uid = getCurrentUserId()) {
    if (!uid) return { success: false, error: 'Not authenticated' };
    
    try {
        await setDoc(doc(db, 'users', uid, 'watchlist', symbol), {
            symbol,
            ...data,
            addedAt: serverTimestamp()
        });
        return { success: true };
    } catch (error) {
        console.error('Error adding to watchlist:', error);
        return { success: false, error: error.message };
    }
}

/**
 * Remove from watchlist
 */
export async function removeFromWatchlist(symbol, uid = getCurrentUserId()) {
    if (!uid) return { success: false, error: 'Not authenticated' };
    
    try {
        await deleteDoc(doc(db, 'users', uid, 'watchlist', symbol));
        return { success: true };
    } catch (error) {
        console.error('Error removing from watchlist:', error);
        return { success: false, error: error.message };
    }
}

// ==========================================
// SAVED ANALYSES
// ==========================================

/**
 * Get saved analyses
 */
export async function getSavedAnalyses(uid = getCurrentUserId()) {
    if (!uid) return [];
    
    try {
        const analysesRef = collection(db, 'users', uid, 'savedAnalyses');
        const snapshot = await getDocs(query(analysesRef, orderBy('createdAt', 'desc')));
        return snapshot.docs.map(doc => ({ id: doc.id, ...doc.data() }));
    } catch (error) {
        console.error('Error fetching saved analyses:', error);
        return [];
    }
}

/**
 * Save analysis
 */
export async function saveAnalysis(analysisData, uid = getCurrentUserId()) {
    if (!uid) return { success: false, error: 'Not authenticated' };
    
    try {
        const analysisId = `analysis_${Date.now()}`;
        await setDoc(doc(db, 'users', uid, 'savedAnalyses', analysisId), {
            analysisId,
            ...analysisData,
            createdAt: serverTimestamp(),
            updatedAt: serverTimestamp()
        });
        return { success: true, analysisId };
    } catch (error) {
        console.error('Error saving analysis:', error);
        return { success: false, error: error.message };
    }
}

// Export everything as a service object too
const firestoreService = {
    // User
    getUserProfile,
    updateUserProfile,
    getUserSettings,
    updateUserSettings,
    // Trades
    getTrades,
    getTrade,
    addTrade,
    updateTrade,
    deleteTrade,
    getJournalStats,
    // Learning - Courses
    getCourses,
    getCourse,
    getCourseBySlug,
    getCourseLessons,
    getQuiz,
    getLearningPaths,
    // Learning - Progress
    getLearningProgress,
    getCourseProgress,
    updateCourseProgress,
    startCourse,
    updateCurrentPosition,
    markPartComplete,
    // Learning - Notes
    getNote,
    saveNote,
    getAllNotes,
    // Learning - Bookmarks
    getBookmarks,
    toggleCourseBookmark,
    toggleLessonBookmark,
    // Learning - Quizzes
    getQuizAttempts,
    saveQuizAttempt,
    // Watchlist
    getWatchlist,
    addToWatchlist,
    removeFromWatchlist,
    // Analyses
    getSavedAnalyses,
    saveAnalysis
};

export default firestoreService;
