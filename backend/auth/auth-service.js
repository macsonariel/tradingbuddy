/**
 * Firebase Authentication Service
 * Handles all authentication operations for TradingBuddy
 * Supports DEV_MODE for development without real authentication
 */

import { auth, db, googleProvider, DEV_MODE, DEV_USER } from './firebase-config.js';
import { 
    createUserWithEmailAndPassword,
    signInWithEmailAndPassword,
    signInWithPopup,
    signOut,
    sendPasswordResetEmail,
    updateProfile,
    onAuthStateChanged
} from 'https://www.gstatic.com/firebasejs/10.7.1/firebase-auth.js';
import { 
    doc, 
    setDoc, 
    getDoc, 
    updateDoc,
    serverTimestamp 
} from 'https://www.gstatic.com/firebasejs/10.7.1/firebase-firestore.js';

/**
 * Auth Service Class
 * Provides methods for authentication and user management
 */
class AuthService {
    constructor() {
        this.currentUser = DEV_MODE ? DEV_USER : null;
        this.userData = null;
        this.authStateListeners = [];
        this._initAuthStateListener();
    }

    /**
     * Initialize auth state listener
     * @private
     */
    _initAuthStateListener() {
        // In dev mode, simulate authenticated state
        if (DEV_MODE) {
            console.log('🔧 Dev Mode: Using mock user');
            this.currentUser = DEV_USER;
            // Notify listeners with dev user
            setTimeout(() => {
                this.authStateListeners.forEach(callback => callback(DEV_USER));
            }, 0);
            return;
        }
        
        if (!auth) {
            console.warn('Auth not initialized - Firebase config may be incomplete');
            return;
        }

        onAuthStateChanged(auth, async (user) => {
            this.currentUser = user;
            
            if (user) {
                console.log('👤 User signed in:', user.email);
                // Fetch additional user data from Firestore
                await this._loadUserData(user.uid);
            } else {
                console.log('👤 User signed out');
            }

            // Notify all listeners
            this.authStateListeners.forEach(callback => callback(user));
        });
    }

    /**
     * Load user data from Firestore
     * @private
     */
    async _loadUserData(uid) {
        try {
            const userDoc = await getDoc(doc(db, 'users', uid));
            if (userDoc.exists()) {
                this.userData = userDoc.data();
            }
        } catch (error) {
            console.error('Error loading user data:', error);
        }
    }

    /**
     * Register auth state change listener
     * @param {Function} callback - Called when auth state changes
     * @returns {Function} Unsubscribe function
     */
    onAuthStateChange(callback) {
        this.authStateListeners.push(callback);
        
        // Call immediately with current state
        if (this.currentUser !== undefined) {
            callback(this.currentUser);
        }

        // Return unsubscribe function
        return () => {
            this.authStateListeners = this.authStateListeners.filter(cb => cb !== callback);
        };
    }

    /**
     * Sign up with email and password
     * @param {string} email 
     * @param {string} password 
     * @param {string} displayName 
     * @returns {Promise<{success: boolean, user?: object, error?: string}>}
     */
    async signUp(email, password, displayName) {
        if (!auth) {
            return { success: false, error: 'Firebase not configured. Please set up firebase-config.js' };
        }

        try {
            // Create user account
            const userCredential = await createUserWithEmailAndPassword(auth, email, password);
            const user = userCredential.user;

            // Update display name
            await updateProfile(user, { displayName });

            // Create user document in Firestore
            await this._createUserDocument(user, { displayName });

            console.log('✅ User signed up successfully:', email);
            return { success: true, user };

        } catch (error) {
            console.error('❌ Sign up error:', error);
            return { success: false, error: this._getErrorMessage(error.code) };
        }
    }

    /**
     * Sign in with email and password
     * @param {string} email 
     * @param {string} password 
     * @returns {Promise<{success: boolean, user?: object, error?: string}>}
     */
    async signIn(email, password) {
        if (!auth) {
            return { success: false, error: 'Firebase not configured. Please set up firebase-config.js' };
        }

        try {
            const userCredential = await signInWithEmailAndPassword(auth, email, password);
            
            // Update last login timestamp
            await this._updateLastLogin(userCredential.user.uid);

            console.log('✅ User signed in successfully:', email);
            return { success: true, user: userCredential.user };

        } catch (error) {
            console.error('❌ Sign in error:', error);
            return { success: false, error: this._getErrorMessage(error.code) };
        }
    }

    /**
     * Sign in with Google
     * @returns {Promise<{success: boolean, user?: object, error?: string, isNewUser?: boolean}>}
     */
    async signInWithGoogle() {
        if (!auth || !googleProvider) {
            return { success: false, error: 'Firebase not configured. Please set up firebase-config.js' };
        }

        try {
            const result = await signInWithPopup(auth, googleProvider);
            const user = result.user;
            
            // Check if this is a new user
            const userDoc = await getDoc(doc(db, 'users', user.uid));
            const isNewUser = !userDoc.exists();

            if (isNewUser) {
                // Create user document for new Google users
                await this._createUserDocument(user, {
                    displayName: user.displayName,
                    photoURL: user.photoURL
                });
            } else {
                // Update last login for existing users
                await this._updateLastLogin(user.uid);
            }

            console.log('✅ Google sign in successful:', user.email);
            return { success: true, user, isNewUser };

        } catch (error) {
            console.error('❌ Google sign in error:', error);
            
            // Handle popup closed by user
            if (error.code === 'auth/popup-closed-by-user') {
                return { success: false, error: 'Sign in cancelled' };
            }
            
            return { success: false, error: this._getErrorMessage(error.code) };
        }
    }

    /**
     * Sign out current user
     * @returns {Promise<{success: boolean, error?: string}>}
     */
    async signOut() {
        if (!auth) {
            return { success: false, error: 'Firebase not configured' };
        }

        try {
            await signOut(auth);
            this.currentUser = null;
            this.userData = null;
            console.log('✅ User signed out');
            return { success: true };

        } catch (error) {
            console.error('❌ Sign out error:', error);
            return { success: false, error: error.message };
        }
    }

    /**
     * Send password reset email
     * @param {string} email 
     * @returns {Promise<{success: boolean, error?: string}>}
     */
    async resetPassword(email) {
        if (!auth) {
            return { success: false, error: 'Firebase not configured' };
        }

        try {
            await sendPasswordResetEmail(auth, email);
            console.log('✅ Password reset email sent to:', email);
            return { success: true };

        } catch (error) {
            console.error('❌ Password reset error:', error);
            return { success: false, error: this._getErrorMessage(error.code) };
        }
    }

    /**
     * Get current user
     * @returns {object|null} Current user or null
     */
    getCurrentUser() {
        if (DEV_MODE) return DEV_USER;
        return this.currentUser;
    }

    /**
     * Check if user is authenticated
     * @returns {boolean}
     */
    isAuthenticated() {
        if (DEV_MODE) return true;
        return this.currentUser !== null;
    }

    /**
     * Create user document in Firestore
     * @private
     */
    async _createUserDocument(user, additionalData = {}) {
        if (!db) return;

        try {
            const userRef = doc(db, 'users', user.uid);
            
            await setDoc(userRef, {
                uid: user.uid,
                email: user.email,
                displayName: additionalData.displayName || user.displayName || '',
                photoURL: additionalData.photoURL || user.photoURL || '',
                createdAt: serverTimestamp(),
                lastLoginAt: serverTimestamp(),
                // Default user settings
                settings: {
                    theme: 'dark',
                    defaultTimeframe: '15m',
                    defaultSymbol: 'XAUUSD'
                },
                // Learning hub progress
                learningProgress: {
                    experienceLevel: null,
                    completedCourses: [],
                    currentCourse: null,
                    totalXP: 0
                },
                // Trading journal stats
                journalStats: {
                    totalTrades: 0,
                    winRate: 0,
                    profitFactor: 0
                }
            });

            console.log('✅ User document created');
        } catch (error) {
            console.error('❌ Error creating user document:', error);
        }
    }

    /**
     * Update last login timestamp
     * @private
     */
    async _updateLastLogin(uid) {
        if (!db) return;

        try {
            const userRef = doc(db, 'users', uid);
            await updateDoc(userRef, {
                lastLoginAt: serverTimestamp()
            });
        } catch (error) {
            console.error('Error updating last login:', error);
        }
    }

    /**
     * Get user-friendly error message
     * @private
     */
    _getErrorMessage(errorCode) {
        const errorMessages = {
            'auth/email-already-in-use': 'This email is already registered. Please sign in instead.',
            'auth/invalid-email': 'Please enter a valid email address.',
            'auth/operation-not-allowed': 'This sign-in method is not enabled. Please contact support.',
            'auth/weak-password': 'Password is too weak. Please use at least 6 characters.',
            'auth/user-disabled': 'This account has been disabled. Please contact support.',
            'auth/user-not-found': 'No account found with this email. Please sign up first.',
            'auth/wrong-password': 'Incorrect password. Please try again.',
            'auth/invalid-credential': 'Invalid email or password. Please try again.',
            'auth/too-many-requests': 'Too many failed attempts. Please try again later.',
            'auth/network-request-failed': 'Network error. Please check your connection.',
            'auth/popup-blocked': 'Popup was blocked. Please allow popups for this site.',
            'auth/popup-closed-by-user': 'Sign in was cancelled.',
            'auth/unauthorized-domain': 'This domain is not authorized for sign in.'
        };

        return errorMessages[errorCode] || 'An error occurred. Please try again.';
    }
}

// Create singleton instance
const authService = new AuthService();

// Export for use in other modules
export default authService;
export { AuthService };
