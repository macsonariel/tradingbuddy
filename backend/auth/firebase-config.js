/**
 * Firebase Configuration
 * Initializes Firebase SDK with project configuration
 */

import { DEV_MODE, DEV_USER, FIREBASE_CONFIG } from './config.js';

// Firebase SDK imports (using CDN modules)
import { initializeApp } from 'https://www.gstatic.com/firebasejs/10.7.1/firebase-app.js';
import { getAuth, GoogleAuthProvider } from 'https://www.gstatic.com/firebasejs/10.7.1/firebase-auth.js';
import { getFirestore } from 'https://www.gstatic.com/firebasejs/10.7.1/firebase-firestore.js';

let app = null;
let auth = null;
let db = null;
let googleProvider = null;

// Check if we have valid config
const hasValidConfig = FIREBASE_CONFIG.apiKey && 
                       FIREBASE_CONFIG.apiKey !== "YOUR_API_KEY" &&
                       FIREBASE_CONFIG.appId &&
                       FIREBASE_CONFIG.appId !== "YOUR_APP_ID";

if (DEV_MODE) {
    console.log('🔧 Development Mode: Auth bypassed');
    console.log('👤 Using dev user:', DEV_USER.email);
}

if (hasValidConfig) {
    try {
        // Initialize Firebase
        app = initializeApp(FIREBASE_CONFIG);
        auth = getAuth(app);
        db = getFirestore(app);
        googleProvider = new GoogleAuthProvider();
        
        // Configure Google provider
        googleProvider.setCustomParameters({
            prompt: 'select_account'
        });
        
        console.log('✅ Firebase initialized successfully');
    } catch (error) {
        console.error('❌ Firebase initialization error:', error);
    }
} else if (!DEV_MODE) {
    console.warn('⚠️ Firebase config incomplete. Add your config in backend/auth/config.js');
}

export { app, auth, db, googleProvider, DEV_MODE, DEV_USER };
