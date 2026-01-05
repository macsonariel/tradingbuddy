/**
 * Development Mode Configuration
 * Set DEV_MODE to true to bypass authentication during development
 */

// ==========================================
// 🔧 DEVELOPMENT SETTINGS
// ==========================================
export const DEV_MODE = true;  // Set to false for production

// Mock user for development mode
export const DEV_USER = {
    uid: 'sample_user_123',
    email: 'dev@tradingbuddy.com',
    displayName: 'Dev User',
    photoURL: null,
    emailVerified: true
};

// ==========================================
// 🔥 FIREBASE CONFIGURATION
// ==========================================
// Get these values from Firebase Console:
// Project Settings > General > Your apps > Web app
export const FIREBASE_CONFIG = {
    apiKey: "AIzaSyDGgO_4gKSnm33mmXh3nLFkShVb15TtkC0",
    authDomain: "tradingbuddy-18945.firebaseapp.com",
    projectId: "tradingbuddy-18945",
    storageBucket: "tradingbuddy-18945.firebasestorage.app",
    messagingSenderId: "466316509886",
    appId: "1:466316509886:web:8adbafc1ee97b0bff754ef",
    measurementId: "G-EC4G8CX8YM"
};

// ==========================================
// 📝 HOW TO GET YOUR CONFIG:
// ==========================================
// 1. Go to https://console.firebase.google.com/project/tradingbuddy-18945/settings/general
// 2. Scroll to "Your apps" section
// 3. If no web app exists, click "Add app" > Web (</>)
// 4. Register app as "TradingBuddy Web"
// 5. Copy the apiKey and appId values here
// ==========================================
