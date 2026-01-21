/**
 * Lesson Store - Firebase integration for saving/loading lesson charts
 * Uses the existing Firebase config from the main app
 */

import { db, DEV_MODE, DEV_USER } from '/backend/auth/firebase-config.js';
import {
    doc,
    getDoc,
    getDocs,
    setDoc,
    updateDoc,
    deleteDoc,
    collection,
    query,
    orderBy,
    serverTimestamp
} from 'https://www.gstatic.com/firebasejs/10.7.1/firebase-firestore.js';

const COLLECTION_NAME = 'lessonCharts';

/**
 * Check if Firestore is available
 */
function isFirestoreAvailable() {
    if (!db) {
        console.warn('⚠️ Firestore not initialized');
        return false;
    }
    return true;
}

/**
 * Get the current user ID
 */
function getCurrentUserId() {
    if (DEV_MODE) {
        return DEV_USER?.uid || 'dev_user';
    }
    return window.authService?.currentUser?.uid || 'anonymous';
}

/**
 * Generate a unique lesson ID
 */
function generateLessonId() {
    return `lesson_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;
}

/**
 * Save a lesson chart to Firestore
 * @param {Object} lessonData - The lesson chart data
 * @returns {Promise<{success: boolean, id?: string, error?: string}>}
 */
export async function saveLessonChart(lessonData) {
    if (!isFirestoreAvailable()) {
        return { success: false, error: 'Firestore not available' };
    }

    try {
        const lessonId = lessonData.id || generateLessonId();
        const uid = getCurrentUserId();

        const docData = {
            ...lessonData,
            id: lessonId,
            userId: uid,
            createdAt: lessonData.createdAt || serverTimestamp(),
            updatedAt: serverTimestamp()
        };

        await setDoc(doc(db, COLLECTION_NAME, lessonId), docData);

        console.log(`✅ Saved lesson chart: ${lessonId}`);
        return { success: true, id: lessonId };
    } catch (error) {
        console.error('Error saving lesson chart:', error);
        return { success: false, error: error.message };
    }
}

/**
 * Load a lesson chart by ID
 * @param {string} lessonId - The lesson ID
 * @returns {Promise<Object|null>}
 */
export async function loadLessonChart(lessonId) {
    if (!isFirestoreAvailable()) return null;

    try {
        const lessonDoc = await getDoc(doc(db, COLLECTION_NAME, lessonId));

        if (lessonDoc.exists()) {
            console.log(`📥 Loaded lesson chart: ${lessonId}`);
            return { id: lessonDoc.id, ...lessonDoc.data() };
        }

        return null;
    } catch (error) {
        console.error('Error loading lesson chart:', error);
        return null;
    }
}

/**
 * List all lesson charts
 * @param {boolean} userOnly - If true, only show current user's charts
 * @returns {Promise<Array>}
 */
export async function listLessonCharts(userOnly = false) {
    if (!isFirestoreAvailable()) return [];

    try {
        const chartsRef = collection(db, COLLECTION_NAME);
        const snapshot = await getDocs(chartsRef);

        let charts = snapshot.docs.map(doc => ({
            id: doc.id,
            ...doc.data()
        }));

        // Filter by user if requested
        if (userOnly) {
            const uid = getCurrentUserId();
            charts = charts.filter(chart => chart.userId === uid);
        }

        // Sort by updatedAt descending
        charts.sort((a, b) => {
            const aTime = a.updatedAt?.toMillis?.() || a.updatedAt || 0;
            const bTime = b.updatedAt?.toMillis?.() || b.updatedAt || 0;
            return bTime - aTime;
        });

        console.log(`📋 Listed ${charts.length} lesson charts`);
        return charts;
    } catch (error) {
        console.error('Error listing lesson charts:', error);
        return [];
    }
}

/**
 * Delete a lesson chart
 * @param {string} lessonId - The lesson ID to delete
 * @returns {Promise<{success: boolean, error?: string}>}
 */
export async function deleteLessonChart(lessonId) {
    if (!isFirestoreAvailable()) {
        return { success: false, error: 'Firestore not available' };
    }

    try {
        await deleteDoc(doc(db, COLLECTION_NAME, lessonId));
        console.log(`🗑️ Deleted lesson chart: ${lessonId}`);
        return { success: true };
    } catch (error) {
        console.error('Error deleting lesson chart:', error);
        return { success: false, error: error.message };
    }
}

/**
 * Update an existing lesson chart
 * @param {string} lessonId - The lesson ID
 * @param {Object} updates - Fields to update
 * @returns {Promise<{success: boolean, error?: string}>}
 */
export async function updateLessonChart(lessonId, updates) {
    if (!isFirestoreAvailable()) {
        return { success: false, error: 'Firestore not available' };
    }

    try {
        await updateDoc(doc(db, COLLECTION_NAME, lessonId), {
            ...updates,
            updatedAt: serverTimestamp()
        });

        console.log(`📝 Updated lesson chart: ${lessonId}`);
        return { success: true };
    } catch (error) {
        console.error('Error updating lesson chart:', error);
        return { success: false, error: error.message };
    }
}

// Expose to global scope for non-module scripts
window.LessonStore = {
    save: saveLessonChart,
    load: loadLessonChart,
    list: listLessonCharts,
    delete: deleteLessonChart,
    update: updateLessonChart
};

console.log('📚 Lesson Store module loaded');
