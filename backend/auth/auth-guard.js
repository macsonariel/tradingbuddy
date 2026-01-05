/**
 * Auth Guard
 * Protects routes/pages that require authentication
 * Supports DEV_MODE to bypass authentication during development
 */

import { DEV_MODE, DEV_USER } from './firebase-config.js';
import authService from './auth-service.js';

/**
 * Check if user is authenticated and redirect if not
 * In DEV_MODE, always allows access with mock user
 * @param {string} redirectUrl - URL to redirect unauthenticated users to
 */
function requireAuth(redirectUrl = '/app/html/landing_page/login.html') {
    // In dev mode, skip authentication check
    if (DEV_MODE) {
        console.log('🔧 Dev Mode: Auth check bypassed');
        return Promise.resolve(true);
    }
    
    // Wait for auth state to be determined
    return new Promise((resolve) => {
        const unsubscribe = authService.onAuthStateChange((user) => {
            unsubscribe();
            
            if (!user) {
                // Store the intended destination for redirect after login
                sessionStorage.setItem('authRedirect', window.location.href);
                
                // Redirect to login
                window.location.href = redirectUrl;
                resolve(false);
            } else {
                resolve(true);
            }
        });
    });
}

/**
 * Redirect authenticated users away from auth pages (login/signup)
 * In DEV_MODE, always redirects to dashboard
 * @param {string} redirectUrl - URL to redirect authenticated users to
 */
function redirectIfAuthenticated(redirectUrl = '/app/html/dashboard/dashboard.html') {
    // In dev mode, redirect to dashboard immediately
    if (DEV_MODE) {
        console.log('🔧 Dev Mode: Redirecting to dashboard');
        window.location.href = redirectUrl;
        return Promise.resolve(true);
    }
    
    return new Promise((resolve) => {
        const unsubscribe = authService.onAuthStateChange((user) => {
            unsubscribe();
            
            if (user) {
                // Check if there's a stored redirect destination
                const intendedDestination = sessionStorage.getItem('authRedirect');
                sessionStorage.removeItem('authRedirect');
                
                window.location.href = intendedDestination || redirectUrl;
                resolve(true);
            } else {
                resolve(false);
            }
        });
    });
}

/**
 * Get redirect URL after successful login
 * @returns {string} URL to redirect to
 */
function getPostLoginRedirect() {
    const stored = sessionStorage.getItem('authRedirect');
    sessionStorage.removeItem('authRedirect');
    return stored || '/app/html/dashboard/dashboard.html';
}

/**
 * Get current user (real or dev mock)
 * @returns {object|null} Current user object
 */
function getCurrentUser() {
    if (DEV_MODE) {
        return DEV_USER;
    }
    return authService.currentUser;
}

export { requireAuth, redirectIfAuthenticated, getPostLoginRedirect, getCurrentUser };
