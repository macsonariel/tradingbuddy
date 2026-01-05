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
 * Update course progress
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
                courseId: Number(courseId),
                status: 'in_progress',
                progressPercent: 0,
                lessonsCompleted: [],
                startedAt: serverTimestamp(),
                lastAccessedAt: serverTimestamp(),
                ...progressData
            });
        }
        return { success: true };
    } catch (error) {
        console.error('Error updating course progress:', error);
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
    // Learning
    getCourses,
    getCourse,
    getLearningPaths,
    getLearningProgress,
    getCourseProgress,
    updateCourseProgress,
    // Watchlist
    getWatchlist,
    addToWatchlist,
    removeFromWatchlist,
    // Analyses
    getSavedAnalyses,
    saveAnalysis
};

export default firestoreService;
