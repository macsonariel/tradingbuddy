# Trading Buddy - Learning Hub Project Structure

## Complete File Tree

```
/trading-buddy/
│
├── /app/                                     # Frontend application
│   │
│   ├── /css/
│   │   └── /dashboard/                       # Dashboard styles
│   │       └── ...
│   │
│   ├── /html/
│   │   └── /fragments/
│   │       └── /learning-hub/                # Learning Hub HTML fragments
│   │           └── ...
│   │
│   └── /js/
│       └── /fragments/
│           └── /learning_hub/                # Learning Hub JavaScript
│               ├── learning-hub.js           # Course catalog page logic
│               ├── course-viewer.js          # Lesson viewer logic
│               ├── course-router.js          # URL routing handler
│               ├── progress-service.js       # Progress tracking service
│               └── content-loader.js         # Static HTML content loader
│
├── /backend/
│   │
│   └── /auth/                                # Firebase & Authentication
│       ├── firebase-config.js                # Firebase initialization
│       ├── firestore-service.js              # All Firebase operations
│       ├── auth-service.js                   # Authentication helpers
│       ├── constants.js                      # App-wide constants
│       ├── seed_courses.py                   # Database seeder (Course 1)
│       └── seed_courses_full.py              # Full database seeder (20 courses)
│
├── /static/
│   │
│   ├── /content/
│   │   │
│   │   └── /lessons/
│   │       │
│   │       ├── /introduction-to-trading/     # Course: Introduction to Trading
│   │       │   ├── /lessons/
│   │       │   │   ├── /chapter_1/           # What is Trading (4 lessons)
│   │       │   │   ├── /chapter_2/           # Understanding Crypto Markets (5 lessons)
│   │       │   │   ├── /chapter_3/           # Trading Mindset (4 lessons)
│   │       │   │   ├── /chapter_4/           # Risk Management (5 lessons)
│   │       │   │   └── /chapter_5/           # Getting Started (5 lessons)
│   │       │   ├── /quizzes/                 # Section quizzes
│   │       │   ├── /sections/                # Section overview pages
│   │       │   ├── /components/              # Interactive calculators
│   │       │   ├── /assets/                  # Images, videos, downloads
│   │       │   └── /styles/                  # Course-specific CSS
│   │       │   │   └── 01-main.html
│   │       │   └── /course-summary/
│   │       │       └── 01-main.html
│   │       │
│   │       ├── /candlestick-charts/          # Course: Candlestick Charts
│   │       │   └── ...
│   │       │
│   │       └── /smc-fundamentals/            # Course: Smart Money Concepts
│   │           └── ...
│   │
│   └── /images/
│       ├── /courses/                         # Course thumbnails
│       ├── /icons/                           # UI icons
│       └── /ui/                              # UI elements
│
└── /pages/
│   ├── learn.html                            # Course catalog page
│   ├── course.html                           # Course overview page
│   └── lesson.html                           # Lesson viewer page
│
└── /backend/                                 # Python/FastAPI (existing)
    └── ...
```

---

## Firebase Database Schema

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                           FIRESTORE COLLECTIONS                             │
└─────────────────────────────────────────────────────────────────────────────┘

📦 courses
├── {courseId}
│   ├── id: string
│   ├── slug: string                    # URL-friendly identifier
│   ├── title: string
│   ├── description: string
│   ├── shortDescription: string        # For cards
│   ├── category: string                # "fundamentals" | "methodologies" | "psychology"
│   ├── level: string                   # "beginner" | "intermediate" | "advanced"
│   ├── duration: number                # Total minutes
│   ├── lessonCount: number
│   ├── partCount: number               # Total completable parts
│   ├── image: string                   # Thumbnail URL
│   ├── featured: boolean
│   ├── isPublished: boolean
│   ├── sortOrder: number
│   ├── objectives: string[]            # Learning objectives
│   ├── prerequisites: string[]         # Course IDs
│   ├── createdAt: timestamp
│   └── updatedAt: timestamp

📦 courseLessons
├── {courseId}
│   ├── courseId: string
│   ├── courseSlug: string
│   ├── totalLessons: number
│   ├── totalParts: number
│   ├── totalDuration: number
│   └── sections: [
│         {
│           id: string,
│           title: string,
│           description: string,
│           order: number,
│           lessons: [
│             {
│               id: string,
│               slug: string,
│               title: string,
│               description: string,
│               order: number,
│               duration: number,           # Total for all parts
│               partCount: number,
│               parts: [
│                 {
│                   id: string,
│                   slug: string,
│                   title: string,
│                   order: number,
│                   type: "content" | "quiz",
│                   duration: number,
│                   contentFile: string,    # Path relative to course folder
│                   quizId: string | null   # If type is "quiz"
│                 }
│               ]
│             }
│           ]
│         }
│       ]

📦 quizzes
├── {quizId}
│   ├── id: string
│   ├── courseId: string
│   ├── lessonId: string
│   ├── title: string
│   ├── description: string
│   ├── passingScore: number            # Percentage (0-100)
│   ├── timeLimit: number | null        # Minutes, null = no limit
│   ├── allowRetakes: boolean
│   └── questions: [
│         {
│           id: string,
│           type: "multiple-choice" | "true-false" | "multi-select",
│           question: string,
│           options: [
│             { id: string, text: string }
│           ],
│           correctAnswer: string | string[] | boolean,
│           explanation: string,
│           points: number
│         }
│       ]

📦 learningPaths
├── {pathId}
│   ├── id: string
│   ├── slug: string
│   ├── title: string
│   ├── description: string
│   ├── icon: string
│   ├── level: string
│   ├── duration: string
│   ├── courseIds: string[]
│   ├── isPublished: boolean
│   └── sortOrder: number

📦 users
└── {userId}
    │
    ├── 📁 learningProgress/
    │   └── progress (document)
    │       ├── experienceLevel: string
    │       ├── totalCoursesStarted: number
    │       ├── totalCoursesCompleted: number
    │       ├── totalPartsCompleted: number
    │       ├── totalTimeSpent: number      # Minutes
    │       └── lastActiveAt: timestamp
    │
    ├── 📁 courseProgress/
    │   └── {courseId} (document)
    │       ├── courseId: string
    │       ├── status: "not_started" | "in_progress" | "completed"
    │       ├── progressPercent: number
    │       ├── startedAt: timestamp
    │       ├── lastAccessedAt: timestamp
    │       ├── completedAt: timestamp | null
    │       ├── timeSpent: number           # Minutes
    │       ├── currentPosition: {
    │       │     sectionId: string,
    │       │     lessonId: string,
    │       │     partId: string
    │       │   }
    │       └── lessonProgress: {
    │             [lessonId]: {
    │               status: "not_started" | "in_progress" | "completed",
    │               completedParts: string[],
    │               completedAt: timestamp | null
    │             }
    │           }
    │
    ├── 📁 quizAttempts/
    │   └── {visibleId} (document)          # Format: {quizId}_{attemptNumber}
    │       ├── quizId: string
    │       ├── courseId: string
    │       ├── lessonId: string
    │       ├── attemptNumber: number
    │       ├── score: number
    │       ├── maxScore: number
    │       ├── percentage: number
    │       ├── passed: boolean
    │       ├── answers: { [questionId]: answer }
    │       ├── timeSpent: number           # Seconds
    │       └── completedAt: timestamp
    │
    ├── 📁 lessonNotes/
    │   └── {lessonId} (document)
    │       ├── lessonId: string
    │       ├── courseId: string
    │       ├── content: string
    │       └── updatedAt: timestamp
    │
    └── 📁 bookmarks/
        └── data (document)
            ├── courses: string[]
            └── lessons: string[]
```

---

## File Contents

### /static/js/config/firebase-config.js

```javascript
// Firebase configuration and initialization

const firebaseConfig = {
  apiKey: "your-api-key",
  authDomain: "your-project.firebaseapp.com",
  projectId: "your-project-id",
  storageBucket: "your-project.appspot.com",
  messagingSenderId: "123456789",
  appId: "your-app-id"
};

// Initialize Firebase
firebase.initializeApp(firebaseConfig);

// Initialize Firestore
const db = firebase.firestore();

// Development mode flag
const DEV_MODE = true;
const DEV_USER_ID = 'sample_user_123';

export { db, DEV_MODE, DEV_USER_ID };
```

---

### /static/js/config/constants.js

```javascript
// Application constants

export const CONSTANTS = {
  // Content paths
  CONTENT_BASE_PATH: '/static/content/lessons',
  
  // Course categories
  CATEGORIES: {
    FUNDAMENTALS: 'fundamentals',
    METHODOLOGIES: 'methodologies',
    PSYCHOLOGY: 'psychology',
    RISK: 'risk-management'
  },
  
  // Difficulty levels
  LEVELS: {
    BEGINNER: 'beginner',
    INTERMEDIATE: 'intermediate',
    ADVANCED: 'advanced'
  },
  
  // Progress statuses
  STATUS: {
    NOT_STARTED: 'not_started',
    IN_PROGRESS: 'in_progress',
    COMPLETED: 'completed'
  },
  
  // Part types
  PART_TYPES: {
    CONTENT: 'content',
    QUIZ: 'quiz'
  },
  
  // Quiz question types
  QUIZ_TYPES: {
    MULTIPLE_CHOICE: 'multiple-choice',
    TRUE_FALSE: 'true-false',
    MULTI_SELECT: 'multi-select'
  },
  
  // UI settings
  AUTO_SAVE_DELAY: 1000,          // ms delay for auto-saving notes
  TOAST_DURATION: 3000,           // ms to show toast notifications
  
  // Local storage keys
  STORAGE_KEYS: {
    SIDEBAR_STATE: 'learning_sidebar_state',
    NOTES_DRAFT: 'learning_notes_draft'
  }
};
```

---

### /static/js/services/firestore-service.js

```javascript
// Firebase Firestore operations for Learning Hub

import { db, DEV_MODE, DEV_USER_ID } from '../config/firebase-config.js';
import { CONSTANTS } from '../config/constants.js';

const FirestoreService = (function() {
  
  // ════════════════════════════════════════════════════════════════════════════
  // HELPER: Get current user ID
  // ════════════════════════════════════════════════════════════════════════════
  
  function getCurrentUserId() {
    if (DEV_MODE) return DEV_USER_ID;
    return firebase.auth().currentUser?.uid || null;
  }
  
  // ════════════════════════════════════════════════════════════════════════════
  // COURSES
  // ════════════════════════════════════════════════════════════════════════════
  
  async function getCourses(filters = {}) {
    let query = db.collection('courses').where('isPublished', '==', true);
    
    if (filters.category) {
      query = query.where('category', '==', filters.category);
    }
    if (filters.level) {
      query = query.where('level', '==', filters.level);
    }
    
    query = query.orderBy('sortOrder', 'asc');
    
    const snapshot = await query.get();
    return snapshot.docs.map(doc => ({ id: doc.id, ...doc.data() }));
  }
  
  async function getCourse(courseId) {
    const doc = await db.collection('courses').doc(String(courseId)).get();
    if (!doc.exists) return null;
    return { id: doc.id, ...doc.data() };
  }
  
  async function getCourseBySlug(slug) {
    const snapshot = await db.collection('courses')
      .where('slug', '==', slug)
      .where('isPublished', '==', true)
      .limit(1)
      .get();
    
    if (snapshot.empty) return null;
    const doc = snapshot.docs[0];
    return { id: doc.id, ...doc.data() };
  }
  
  // ════════════════════════════════════════════════════════════════════════════
  // COURSE LESSONS (Structure)
  // ════════════════════════════════════════════════════════════════════════════
  
  async function getCourseLessons(courseId) {
    const doc = await db.collection('courseLessons').doc(String(courseId)).get();
    if (!doc.exists) return null;
    return doc.data();
  }
  
  // ════════════════════════════════════════════════════════════════════════════
  // LEARNING PATHS
  // ════════════════════════════════════════════════════════════════════════════
  
  async function getLearningPaths() {
    const snapshot = await db.collection('learningPaths')
      .where('isPublished', '==', true)
      .orderBy('sortOrder', 'asc')
      .get();
    
    return snapshot.docs.map(doc => ({ id: doc.id, ...doc.data() }));
  }
  
  async function getLearningPath(pathId) {
    const doc = await db.collection('learningPaths').doc(String(pathId)).get();
    if (!doc.exists) return null;
    return { id: doc.id, ...doc.data() };
  }
  
  // ════════════════════════════════════════════════════════════════════════════
  // USER PROGRESS - Reading
  // ════════════════════════════════════════════════════════════════════════════
  
  async function getLearningProgress() {
    const userId = getCurrentUserId();
    if (!userId) return null;
    
    const doc = await db.collection('users').doc(userId)
      .collection('learningProgress').doc('progress').get();
    
    if (!doc.exists) return getDefaultLearningProgress();
    return doc.data();
  }
  
  async function getCourseProgress(courseId) {
    const userId = getCurrentUserId();
    if (!userId) return null;
    
    const doc = await db.collection('users').doc(userId)
      .collection('courseProgress').doc(String(courseId)).get();
    
    if (!doc.exists) return null;
    return doc.data();
  }
  
  async function getAllCourseProgress() {
    const userId = getCurrentUserId();
    if (!userId) return {};
    
    const snapshot = await db.collection('users').doc(userId)
      .collection('courseProgress').get();
    
    const progress = {};
    snapshot.forEach(doc => {
      progress[doc.id] = doc.data();
    });
    return progress;
  }
  
  function getDefaultLearningProgress() {
    return {
      experienceLevel: null,
      totalCoursesStarted: 0,
      totalCoursesCompleted: 0,
      totalPartsCompleted: 0,
      totalTimeSpent: 0,
      lastActiveAt: null
    };
  }
  
  // ════════════════════════════════════════════════════════════════════════════
  // USER PROGRESS - Writing
  // ════════════════════════════════════════════════════════════════════════════
  
  async function startCourse(courseId, firstLessonId, firstPartId, sectionId) {
    const userId = getCurrentUserId();
    if (!userId) return null;
    
    const batch = db.batch();
    const now = firebase.firestore.FieldValue.serverTimestamp();
    
    // Course progress document
    const courseProgressRef = db.collection('users').doc(userId)
      .collection('courseProgress').doc(String(courseId));
    
    batch.set(courseProgressRef, {
      courseId: String(courseId),
      status: CONSTANTS.STATUS.IN_PROGRESS,
      progressPercent: 0,
      startedAt: now,
      lastAccessedAt: now,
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
    const learningProgressRef = db.collection('users').doc(userId)
      .collection('learningProgress').doc('progress');
    
    batch.set(learningProgressRef, {
      totalCoursesStarted: firebase.firestore.FieldValue.increment(1),
      lastActiveAt: now
    }, { merge: true });
    
    await batch.commit();
    
    return { success: true };
  }
  
  async function markPartComplete(courseId, lessonId, partId, courseLessons) {
    const userId = getCurrentUserId();
    if (!userId) return null;
    
    const batch = db.batch();
    const now = firebase.firestore.FieldValue.serverTimestamp();
    
    const courseProgressRef = db.collection('users').doc(userId)
      .collection('courseProgress').doc(String(courseId));
    
    // Get current progress
    const progressDoc = await courseProgressRef.get();
    const currentProgress = progressDoc.exists ? progressDoc.data() : null;
    
    if (!currentProgress) {
      throw new Error('Course not started');
    }
    
    // Update lesson progress
    const lessonProgress = currentProgress.lessonProgress || {};
    const currentLessonProgress = lessonProgress[lessonId] || {
      status: CONSTANTS.STATUS.IN_PROGRESS,
      completedParts: [],
      completedAt: null
    };
    
    // Add part to completed if not already there
    if (!currentLessonProgress.completedParts.includes(partId)) {
      currentLessonProgress.completedParts.push(partId);
    }
    
    // Check if all parts in lesson are complete
    const lesson = findLesson(courseLessons, lessonId);
    const contentParts = lesson.parts.filter(p => p.type === CONSTANTS.PART_TYPES.CONTENT);
    const allPartsComplete = contentParts.every(
      p => currentLessonProgress.completedParts.includes(p.id)
    );
    
    if (allPartsComplete) {
      currentLessonProgress.status = CONSTANTS.STATUS.COMPLETED;
      currentLessonProgress.completedAt = new Date();
    }
    
    lessonProgress[lessonId] = currentLessonProgress;
    
    // Calculate new overall progress
    const newProgressPercent = calculateProgressPercent(courseLessons, lessonProgress);
    
    // Determine next position
    const nextPosition = getNextPosition(courseLessons, lessonId, partId);
    
    // Check if course is complete
    const isCourseComplete = newProgressPercent >= 100;
    
    batch.update(courseProgressRef, {
      progressPercent: newProgressPercent,
      status: isCourseComplete ? CONSTANTS.STATUS.COMPLETED : CONSTANTS.STATUS.IN_PROGRESS,
      completedAt: isCourseComplete ? now : null,
      lastAccessedAt: now,
      currentPosition: nextPosition || currentProgress.currentPosition,
      lessonProgress: lessonProgress
    });
    
    // Update global stats
    const learningProgressRef = db.collection('users').doc(userId)
      .collection('learningProgress').doc('progress');
    
    const globalUpdates = {
      totalPartsCompleted: firebase.firestore.FieldValue.increment(1),
      lastActiveAt: now
    };
    
    if (isCourseComplete) {
      globalUpdates.totalCoursesCompleted = firebase.firestore.FieldValue.increment(1);
    }
    
    batch.set(learningProgressRef, globalUpdates, { merge: true });
    
    await batch.commit();
    
    return {
      progressPercent: newProgressPercent,
      lessonProgress: currentLessonProgress,
      isLessonComplete: allPartsComplete,
      isCourseComplete: isCourseComplete,
      nextPosition: nextPosition
    };
  }
  
  async function updateCurrentPosition(courseId, sectionId, lessonId, partId) {
    const userId = getCurrentUserId();
    if (!userId) return;
    
    await db.collection('users').doc(userId)
      .collection('courseProgress').doc(String(courseId))
      .update({
        currentPosition: { sectionId, lessonId, partId },
        lastAccessedAt: firebase.firestore.FieldValue.serverTimestamp()
      });
  }
  
  // ════════════════════════════════════════════════════════════════════════════
  // QUIZZES
  // ════════════════════════════════════════════════════════════════════════════
  
  async function getQuiz(quizId) {
    const doc = await db.collection('quizzes').doc(quizId).get();
    if (!doc.exists) return null;
    return { id: doc.id, ...doc.data() };
  }
  
  async function getQuizAttempts(quizId) {
    const userId = getCurrentUserId();
    if (!userId) return [];
    
    const snapshot = await db.collection('users').doc(userId)
      .collection('quizAttempts')
      .where('quizId', '==', quizId)
      .orderBy('attemptNumber', 'desc')
      .get();
    
    return snapshot.docs.map(doc => doc.data());
  }
  
  async function saveQuizAttempt(quizId, courseId, lessonId, score, maxScore, answers, timeSpent) {
    const userId = getCurrentUserId();
    if (!userId) return null;
    
    // Get previous attempts count
    const attempts = await getQuizAttempts(quizId);
    const attemptNumber = attempts.length + 1;
    
    // Get quiz to check passing score
    const quiz = await getQuiz(quizId);
    const percentage = Math.round((score / maxScore) * 100);
    const passed = percentage >= (quiz?.passingScore || 70);
    
    const attemptId = `${quizId}_${attemptNumber}`;
    
    await db.collection('users').doc(userId)
      .collection('quizAttempts').doc(attemptId)
      .set({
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
        completedAt: firebase.firestore.FieldValue.serverTimestamp()
      });
    
    return { attemptId, percentage, passed };
  }
  
  // ════════════════════════════════════════════════════════════════════════════
  // NOTES
  // ════════════════════════════════════════════════════════════════════════════
  
  async function getNote(lessonId) {
    const userId = getCurrentUserId();
    if (!userId) return '';
    
    const doc = await db.collection('users').doc(userId)
      .collection('lessonNotes').doc(lessonId).get();
    
    return doc.exists ? doc.data().content : '';
  }
  
  async function saveNote(lessonId, courseId, content) {
    const userId = getCurrentUserId();
    if (!userId) return;
    
    const noteRef = db.collection('users').doc(userId)
      .collection('lessonNotes').doc(lessonId);
    
    if (content.trim() === '') {
      // Delete note if empty
      await noteRef.delete();
    } else {
      await noteRef.set({
        lessonId,
        courseId,
        content,
        updatedAt: firebase.firestore.FieldValue.serverTimestamp()
      });
    }
  }
  
  async function getAllNotes(courseId = null) {
    const userId = getCurrentUserId();
    if (!userId) return {};
    
    let query = db.collection('users').doc(userId).collection('lessonNotes');
    
    if (courseId) {
      query = query.where('courseId', '==', String(courseId));
    }
    
    const snapshot = await query.get();
    
    const notes = {};
    snapshot.forEach(doc => {
      notes[doc.id] = doc.data();
    });
    return notes;
  }
  
  // ════════════════════════════════════════════════════════════════════════════
  // BOOKMARKS
  // ════════════════════════════════════════════════════════════════════════════
  
  async function getBookmarks() {
    const userId = getCurrentUserId();
    if (!userId) return { courses: [], lessons: [] };
    
    const doc = await db.collection('users').doc(userId)
      .collection('bookmarks').doc('data').get();
    
    if (!doc.exists) return { courses: [], lessons: [] };
    return doc.data();
  }
  
  async function toggleCourseBookmark(courseId) {
    const userId = getCurrentUserId();
    if (!userId) return null;
    
    const bookmarksRef = db.collection('users').doc(userId)
      .collection('bookmarks').doc('data');
    
    const doc = await bookmarksRef.get();
    const currentBookmarks = doc.exists ? doc.data().courses || [] : [];
    
    const isBookmarked = currentBookmarks.includes(courseId);
    
    await bookmarksRef.set({
      courses: isBookmarked
        ? firebase.firestore.FieldValue.arrayRemove(courseId)
        : firebase.firestore.FieldValue.arrayUnion(courseId)
    }, { merge: true });
    
    return !isBookmarked;
  }
  
  async function toggleLessonBookmark(lessonId) {
    const userId = getCurrentUserId();
    if (!userId) return null;
    
    const bookmarksRef = db.collection('users').doc(userId)
      .collection('bookmarks').doc('data');
    
    const doc = await bookmarksRef.get();
    const currentBookmarks = doc.exists ? doc.data().lessons || [] : [];
    
    const isBookmarked = currentBookmarks.includes(lessonId);
    
    await bookmarksRef.set({
      lessons: isBookmarked
        ? firebase.firestore.FieldValue.arrayRemove(lessonId)
        : firebase.firestore.FieldValue.arrayUnion(lessonId)
    }, { merge: true });
    
    return !isBookmarked;
  }
  
  // ════════════════════════════════════════════════════════════════════════════
  // HELPER FUNCTIONS
  // ════════════════════════════════════════════════════════════════════════════
  
  function findLesson(courseLessons, lessonId) {
    for (const section of courseLessons.sections) {
      const lesson = section.lessons.find(l => l.id === lessonId);
      if (lesson) return lesson;
    }
    return null;
  }
  
  function calculateProgressPercent(courseLessons, lessonProgress) {
    let totalParts = 0;
    let completedParts = 0;
    
    for (const section of courseLessons.sections) {
      for (const lesson of section.lessons) {
        const contentParts = lesson.parts.filter(p => p.type === CONSTANTS.PART_TYPES.CONTENT);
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
  
  function getNextPosition(courseLessons, currentLessonId, currentPartId) {
    const allItems = [];
    
    // Flatten structure
    for (const section of courseLessons.sections) {
      for (const lesson of section.lessons) {
        for (const part of lesson.parts) {
          if (part.type === CONSTANTS.PART_TYPES.CONTENT) {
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
  
  // ════════════════════════════════════════════════════════════════════════════
  // PUBLIC API
  // ════════════════════════════════════════════════════════════════════════════
  
  return {
    // Courses
    getCourses,
    getCourse,
    getCourseBySlug,
    getCourseLessons,
    
    // Learning paths
    getLearningPaths,
    getLearningPath,
    
    // Progress - reading
    getLearningProgress,
    getCourseProgress,
    getAllCourseProgress,
    
    // Progress - writing
    startCourse,
    markPartComplete,
    updateCurrentPosition,
    
    // Quizzes
    getQuiz,
    getQuizAttempts,
    saveQuizAttempt,
    
    // Notes
    getNote,
    saveNote,
    getAllNotes,
    
    // Bookmarks
    getBookmarks,
    toggleCourseBookmark,
    toggleLessonBookmark,
    
    // Helpers
    getCurrentUserId
  };
  
})();

export { FirestoreService };
```

---

### /static/js/services/content-loader.js

```javascript
// Static content loading service

import { CONSTANTS } from '../config/constants.js';

const ContentLoader = (function() {
  
  const cache = new Map();
  
  /**
   * Fetch lesson part HTML content
   * @param {string} courseSlug - Course slug (folder name)
   * @param {string} lessonSlug - Lesson slug (subfolder name)
   * @param {string} contentFile - File name (e.g., "01-basics.html")
   * @returns {Promise<string>} HTML content
   */
  async function fetchLessonContent(courseSlug, lessonSlug, contentFile) {
    const path = `${CONSTANTS.CONTENT_BASE_PATH}/${courseSlug}/${lessonSlug}/${contentFile}`;
    
    // Check cache
    if (cache.has(path)) {
      return cache.get(path);
    }
    
    try {
      const response = await fetch(path);
      
      if (!response.ok) {
        throw new Error(`Failed to load content: ${response.status}`);
      }
      
      const html = await response.text();
      
      // Cache the content
      cache.set(path, html);
      
      return html;
      
    } catch (error) {
      console.error(`Error loading lesson content: ${path}`, error);
      throw error;
    }
  }
  
  /**
   * Preload multiple lesson contents (for faster navigation)
   * @param {Array} parts - Array of { courseSlug, lessonSlug, contentFile }
   */
  async function preloadLessonContents(parts) {
    const promises = parts.map(part => 
      fetchLessonContent(part.courseSlug, part.lessonSlug, part.contentFile)
        .catch(err => console.warn('Preload failed:', err))
    );
    await Promise.all(promises);
  }
  
  /**
   * Clear content cache
   */
  function clearCache() {
    cache.clear();
  }
  
  /**
   * Check if content is cached
   * @param {string} courseSlug
   * @param {string} lessonSlug
   * @param {string} contentFile
   * @returns {boolean}
   */
  function isCached(courseSlug, lessonSlug, contentFile) {
    const path = `${CONSTANTS.CONTENT_BASE_PATH}/${courseSlug}/${lessonSlug}/${contentFile}`;
    return cache.has(path);
  }
  
  return {
    fetchLessonContent,
    preloadLessonContents,
    clearCache,
    isCached
  };
  
})();

export { ContentLoader };
```

---

### /static/js/services/auth-service.js

```javascript
// Authentication service

import { DEV_MODE, DEV_USER_ID } from '../config/firebase-config.js';

const AuthService = (function() {
  
  let currentUser = null;
  let authStateListeners = [];
  
  /**
   * Initialize auth state listener
   */
  function init() {
    if (DEV_MODE) {
      // Simulate logged-in user in dev mode
      currentUser = { uid: DEV_USER_ID, email: 'dev@test.com' };
      notifyListeners(currentUser);
      return;
    }
    
    firebase.auth().onAuthStateChanged(user => {
      currentUser = user;
      notifyListeners(user);
    });
  }
  
  /**
   * Get current user
   * @returns {Object|null}
   */
  function getUser() {
    if (DEV_MODE) {
      return { uid: DEV_USER_ID, email: 'dev@test.com' };
    }
    return currentUser;
  }
  
  /**
   * Get current user ID
   * @returns {string|null}
   */
  function getUserId() {
    if (DEV_MODE) return DEV_USER_ID;
    return currentUser?.uid || null;
  }
  
  /**
   * Check if user is logged in
   * @returns {boolean}
   */
  function isLoggedIn() {
    if (DEV_MODE) return true;
    return !!currentUser;
  }
  
  /**
   * Subscribe to auth state changes
   * @param {Function} callback
   * @returns {Function} Unsubscribe function
   */
  function onAuthStateChange(callback) {
    authStateListeners.push(callback);
    
    // Call immediately with current state
    callback(currentUser);
    
    // Return unsubscribe function
    return () => {
      authStateListeners = authStateListeners.filter(cb => cb !== callback);
    };
  }
  
  function notifyListeners(user) {
    authStateListeners.forEach(cb => cb(user));
  }
  
  /**
   * Sign out
   */
  async function signOut() {
    if (DEV_MODE) {
      currentUser = null;
      notifyListeners(null);
      return;
    }
    
    await firebase.auth().signOut();
  }
  
  return {
    init,
    getUser,
    getUserId,
    isLoggedIn,
    onAuthStateChange,
    signOut
  };
  
})();

export { AuthService };
```

---

### /static/js/utils/progress-calculator.js

```javascript
// Progress calculation utilities

import { CONSTANTS } from '../config/constants.js';

const ProgressCalculator = (function() {
  
  /**
   * Calculate overall course progress percentage
   * @param {Object} courseLessons - Course lessons structure from Firebase
   * @param {Object} lessonProgress - User's lesson progress from Firebase
   * @returns {number} Progress percentage (0-100)
   */
  function calculateCourseProgress(courseLessons, lessonProgress = {}) {
    if (!courseLessons?.sections) return 0;
    
    let totalParts = 0;
    let completedParts = 0;
    
    for (const section of courseLessons.sections) {
      for (const lesson of section.lessons) {
        const contentParts = lesson.parts.filter(
          p => p.type === CONSTANTS.PART_TYPES.CONTENT
        );
        totalParts += contentParts.length;
        
        const progress = lessonProgress[lesson.id];
        if (progress?.completedParts) {
          // Only count parts that actually exist in the lesson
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
   * Calculate lesson progress percentage
   * @param {Object} lesson - Lesson object with parts
   * @param {Array} completedParts - Array of completed part IDs
   * @returns {number} Progress percentage (0-100)
   */
  function calculateLessonProgress(lesson, completedParts = []) {
    if (!lesson?.parts) return 0;
    
    const contentParts = lesson.parts.filter(
      p => p.type === CONSTANTS.PART_TYPES.CONTENT
    );
    
    if (contentParts.length === 0) return 0;
    
    const completed = completedParts.filter(
      partId => contentParts.some(p => p.id === partId)
    ).length;
    
    return Math.round((completed / contentParts.length) * 100);
  }
  
  /**
   * Calculate section progress
   * @param {Object} section - Section object with lessons
   * @param {Object} lessonProgress - User's lesson progress
   * @returns {number} Progress percentage (0-100)
   */
  function calculateSectionProgress(section, lessonProgress = {}) {
    if (!section?.lessons) return 0;
    
    let totalParts = 0;
    let completedParts = 0;
    
    for (const lesson of section.lessons) {
      const contentParts = lesson.parts.filter(
        p => p.type === CONSTANTS.PART_TYPES.CONTENT
      );
      totalParts += contentParts.length;
      
      const progress = lessonProgress[lesson.id];
      if (progress?.completedParts) {
        completedParts += progress.completedParts.filter(
          partId => contentParts.some(p => p.id === partId)
        ).length;
      }
    }
    
    if (totalParts === 0) return 0;
    return Math.round((completedParts / totalParts) * 100);
  }
  
  /**
   * Get completion stats for a course
   * @param {Object} courseLessons - Course lessons structure
   * @param {Object} lessonProgress - User's lesson progress
   * @returns {Object} Stats object
   */
  function getCourseStats(courseLessons, lessonProgress = {}) {
    if (!courseLessons?.sections) {
      return {
        totalSections: 0,
        completedSections: 0,
        totalLessons: 0,
        completedLessons: 0,
        totalParts: 0,
        completedParts: 0,
        totalDuration: 0,
        remainingDuration: 0
      };
    }
    
    let totalSections = courseLessons.sections.length;
    let completedSections = 0;
    let totalLessons = 0;
    let completedLessons = 0;
    let totalParts = 0;
    let completedParts = 0;
    let totalDuration = 0;
    let completedDuration = 0;
    
    for (const section of courseLessons.sections) {
      let sectionComplete = true;
      
      for (const lesson of section.lessons) {
        totalLessons++;
        
        const contentParts = lesson.parts.filter(
          p => p.type === CONSTANTS.PART_TYPES.CONTENT
        );
        
        totalParts += contentParts.length;
        totalDuration += lesson.duration || 0;
        
        const progress = lessonProgress[lesson.id];
        const lessonCompletedParts = progress?.completedParts || [];
        
        let lessonComplete = true;
        
        for (const part of contentParts) {
          if (lessonCompletedParts.includes(part.id)) {
            completedParts++;
            completedDuration += part.duration || 0;
          } else {
            lessonComplete = false;
            sectionComplete = false;
          }
        }
        
        if (lessonComplete) {
          completedLessons++;
        }
      }
      
      if (sectionComplete) {
        completedSections++;
      }
    }
    
    return {
      totalSections,
      completedSections,
      totalLessons,
      completedLessons,
      totalParts,
      completedParts,
      totalDuration,
      remainingDuration: totalDuration - completedDuration,
      progressPercent: totalParts > 0 
        ? Math.round((completedParts / totalParts) * 100) 
        : 0
    };
  }
  
  /**
   * Check if a part is complete
   * @param {string} lessonId
   * @param {string} partId
   * @param {Object} lessonProgress
   * @returns {boolean}
   */
  function isPartComplete(lessonId, partId, lessonProgress = {}) {
    const progress = lessonProgress[lessonId];
    return progress?.completedParts?.includes(partId) || false;
  }
  
  /**
   * Check if a lesson is complete
   * @param {Object} lesson
   * @param {Object} lessonProgress
   * @returns {boolean}
   */
  function isLessonComplete(lesson, lessonProgress = {}) {
    const progress = lessonProgress[lesson.id];
    if (!progress?.completedParts) return false;
    
    const contentParts = lesson.parts.filter(
      p => p.type === CONSTANTS.PART_TYPES.CONTENT
    );
    
    return contentParts.every(
      part => progress.completedParts.includes(part.id)
    );
  }
  
  /**
   * Check if a section is complete
   * @param {Object} section
   * @param {Object} lessonProgress
   * @returns {boolean}
   */
  function isSectionComplete(section, lessonProgress = {}) {
    return section.lessons.every(
      lesson => isLessonComplete(lesson, lessonProgress)
    );
  }
  
  return {
    calculateCourseProgress,
    calculateLessonProgress,
    calculateSectionProgress,
    getCourseStats,
    isPartComplete,
    isLessonComplete,
    isSectionComplete
  };
  
})();

export { ProgressCalculator };
```

---

### /static/js/utils/url-helpers.js

```javascript
// URL parsing and building utilities

const UrlHelpers = (function() {
  
  /**
   * Parse learning hub URL
   * @param {string} pathname - URL pathname
   * @returns {Object} Parsed URL parts
   * 
   * Examples:
   * /learn → { page: 'catalog' }
   * /learn/smc-fundamentals → { page: 'course', courseSlug: 'smc-fundamentals' }
   * /learn/smc-fundamentals/market-structure → { page: 'lesson', courseSlug: '...', lessonSlug: '...' }
   * /learn/smc-fundamentals/market-structure/bos → { page: 'part', courseSlug: '...', lessonSlug: '...', partSlug: '...' }
   */
  function parseLearnUrl(pathname = window.location.pathname) {
    const parts = pathname.split('/').filter(Boolean);
    
    // Remove 'learn' prefix
    if (parts[0] === 'learn') {
      parts.shift();
    }
    
    if (parts.length === 0) {
      return { page: 'catalog' };
    }
    
    if (parts.length === 1) {
      return {
        page: 'course',
        courseSlug: parts[0]
      };
    }
    
    if (parts.length === 2) {
      return {
        page: 'lesson',
        courseSlug: parts[0],
        lessonSlug: parts[1]
      };
    }
    
    return {
      page: 'part',
      courseSlug: parts[0],
      lessonSlug: parts[1],
      partSlug: parts[2]
    };
  }
  
  /**
   * Build URL for course catalog
   * @param {Object} filters - Optional filters
   * @returns {string}
   */
  function buildCatalogUrl(filters = {}) {
    let url = '/learn';
    const params = new URLSearchParams();
    
    if (filters.category) params.set('category', filters.category);
    if (filters.level) params.set('level', filters.level);
    if (filters.search) params.set('q', filters.search);
    
    const queryString = params.toString();
    return queryString ? `${url}?${queryString}` : url;
  }
  
  /**
   * Build URL for course overview
   * @param {string} courseSlug
   * @returns {string}
   */
  function buildCourseUrl(courseSlug) {
    return `/learn/${courseSlug}`;
  }
  
  /**
   * Build URL for lesson (first part or overview)
   * @param {string} courseSlug
   * @param {string} lessonSlug
   * @returns {string}
   */
  function buildLessonUrl(courseSlug, lessonSlug) {
    return `/learn/${courseSlug}/${lessonSlug}`;
  }
  
  /**
   * Build URL for specific part
   * @param {string} courseSlug
   * @param {string} lessonSlug
   * @param {string} partSlug
   * @returns {string}
   */
  function buildPartUrl(courseSlug, lessonSlug, partSlug) {
    return `/learn/${courseSlug}/${lessonSlug}/${partSlug}`;
  }
  
  /**
   * Get query parameters
   * @returns {Object}
   */
  function getQueryParams() {
    const params = new URLSearchParams(window.location.search);
    return Object.fromEntries(params.entries());
  }
  
  /**
   * Update URL without page reload
   * @param {string} url
   * @param {Object} state - History state object
   */
  function pushState(url, state = {}) {
    history.pushState(state, '', url);
  }
  
  /**
   * Replace current URL without adding to history
   * @param {string} url
   * @param {Object} state
   */
  function replaceState(url, state = {}) {
    history.replaceState(state, '', url);
  }
  
  return {
    parseLearnUrl,
    buildCatalogUrl,
    buildCourseUrl,
    buildLessonUrl,
    buildPartUrl,
    getQueryParams,
    pushState,
    replaceState
  };
  
})();

export { UrlHelpers };
```

---

### /static/js/utils/formatters.js

```javascript
// Formatting utilities

const Formatters = (function() {
  
  /**
   * Format duration in minutes to human readable string
   * @param {number} minutes
   * @returns {string}
   */
  function formatDuration(minutes) {
    if (!minutes || minutes <= 0) return '0 min';
    
    if (minutes < 60) {
      return `${minutes} min`;
    }
    
    const hours = Math.floor(minutes / 60);
    const mins = minutes % 60;
    
    if (mins === 0) {
      return `${hours} hr`;
    }
    
    return `${hours} hr ${mins} min`;
  }
  
  /**
   * Format duration for short display
   * @param {number} minutes
   * @returns {string}
   */
  function formatDurationShort(minutes) {
    if (!minutes || minutes <= 0) return '0m';
    
    if (minutes < 60) {
      return `${minutes}m`;
    }
    
    const hours = Math.floor(minutes / 60);
    const mins = minutes % 60;
    
    if (mins === 0) {
      return `${hours}h`;
    }
    
    return `${hours}h ${mins}m`;
  }
  
  /**
   * Format date to relative time
   * @param {Date|Object} date - Date object or Firestore timestamp
   * @returns {string}
   */
  function formatRelativeTime(date) {
    if (!date) return '';
    
    // Handle Firestore timestamp
    if (date.toDate) {
      date = date.toDate();
    }
    
    const now = new Date();
    const diff = now - date;
    const seconds = Math.floor(diff / 1000);
    const minutes = Math.floor(seconds / 60);
    const hours = Math.floor(minutes / 60);
    const days = Math.floor(hours / 24);
    
    if (seconds < 60) {
      return 'Just now';
    }
    if (minutes < 60) {
      return `${minutes}m ago`;
    }
    if (hours < 24) {
      return `${hours}h ago`;
    }
    if (days < 7) {
      return `${days}d ago`;
    }
    
    return date.toLocaleDateString();
  }
  
  /**
   * Format date to readable string
   * @param {Date|Object} date
   * @returns {string}
   */
  function formatDate(date) {
    if (!date) return '';
    
    if (date.toDate) {
      date = date.toDate();
    }
    
    return date.toLocaleDateString('en-US', {
      year: 'numeric',
      month: 'short',
      day: 'numeric'
    });
  }
  
  /**
   * Format progress percentage
   * @param {number} percent
   * @returns {string}
   */
  function formatProgress(percent) {
    return `${Math.round(percent)}%`;
  }
  
  /**
   * Format lesson count
   * @param {number} count
   * @returns {string}
   */
  function formatLessonCount(count) {
    if (count === 1) return '1 lesson';
    return `${count} lessons`;
  }
  
  /**
   * Format part count
   * @param {number} count
   * @returns {string}
   */
  function formatPartCount(count) {
    if (count === 1) return '1 part';
    return `${count} parts`;
  }
  
  /**
   * Truncate text with ellipsis
   * @param {string} text
   * @param {number} maxLength
   * @returns {string}
   */
  function truncate(text, maxLength = 100) {
    if (!text || text.length <= maxLength) return text;
    return text.substring(0, maxLength).trim() + '...';
  }
  
  /**
   * Convert slug to title case
   * @param {string} slug
   * @returns {string}
   */
  function slugToTitle(slug) {
    return slug
      .split('-')
      .map(word => word.charAt(0).toUpperCase() + word.slice(1))
      .join(' ');
  }
  
  return {
    formatDuration,
    formatDurationShort,
    formatRelativeTime,
    formatDate,
    formatProgress,
    formatLessonCount,
    formatPartCount,
    truncate,
    slugToTitle
  };
  
})();

export { Formatters };
```

---

### /static/js/utils/dom-helpers.js

```javascript
// DOM utility functions

const DomHelpers = (function() {
  
  /**
   * Select single element
   * @param {string} selector
   * @param {Element} parent
   * @returns {Element|null}
   */
  function $(selector, parent = document) {
    return parent.querySelector(selector);
  }
  
  /**
   * Select multiple elements
   * @param {string} selector
   * @param {Element} parent
   * @returns {Element[]}
   */
  function $$(selector, parent = document) {
    return Array.from(parent.querySelectorAll(selector));
  }
  
  /**
   * Create element with attributes and children
   * @param {string} tag
   * @param {Object} attrs
   * @param {Array|string} children
   * @returns {Element}
   */
  function createElement(tag, attrs = {}, children = []) {
    const el = document.createElement(tag);
    
    for (const [key, value] of Object.entries(attrs)) {
      if (key === 'className') {
        el.className = value;
      } else if (key === 'dataset') {
        Object.assign(el.dataset, value);
      } else if (key.startsWith('on')) {
        el.addEventListener(key.slice(2).toLowerCase(), value);
      } else {
        el.setAttribute(key, value);
      }
    }
    
    if (typeof children === 'string') {
      el.innerHTML = children;
    } else if (Array.isArray(children)) {
      children.forEach(child => {
        if (typeof child === 'string') {
          el.appendChild(document.createTextNode(child));
        } else if (child instanceof Element) {
          el.appendChild(child);
        }
      });
    }
    
    return el;
  }
  
  /**
   * Show element
   * @param {Element|string} el
   */
  function show(el) {
    if (typeof el === 'string') el = $(el);
    if (el) el.classList.remove('hidden');
  }
  
  /**
   * Hide element
   * @param {Element|string} el
   */
  function hide(el) {
    if (typeof el === 'string') el = $(el);
    if (el) el.classList.add('hidden');
  }
  
  /**
   * Toggle element visibility
   * @param {Element|string} el
   * @param {boolean} force
   */
  function toggle(el, force) {
    if (typeof el === 'string') el = $(el);
    if (el) el.classList.toggle('hidden', force !== undefined ? !force : undefined);
  }
  
  /**
   * Add loading state to element
   * @param {Element|string} el
   * @param {boolean} isLoading
   */
  function setLoading(el, isLoading) {
    if (typeof el === 'string') el = $(el);
    if (!el) return;
    
    if (isLoading) {
      el.classList.add('loading');
      el.setAttribute('aria-busy', 'true');
    } else {
      el.classList.remove('loading');
      el.setAttribute('aria-busy', 'false');
    }
  }
  
  /**
   * Debounce function
   * @param {Function} fn
   * @param {number} delay
   * @returns {Function}
   */
  function debounce(fn, delay) {
    let timeoutId;
    return function(...args) {
      clearTimeout(timeoutId);
      timeoutId = setTimeout(() => fn.apply(this, args), delay);
    };
  }
  
  /**
   * Throttle function
   * @param {Function} fn
   * @param {number} limit
   * @returns {Function}
   */
  function throttle(fn, limit) {
    let inThrottle;
    return function(...args) {
      if (!inThrottle) {
        fn.apply(this, args);
        inThrottle = true;
        setTimeout(() => inThrottle = false, limit);
      }
    };
  }
  
  /**
   * Scroll element into view smoothly
   * @param {Element|string} el
   * @param {Object} options
   */
  function scrollIntoView(el, options = {}) {
    if (typeof el === 'string') el = $(el);
    if (!el) return;
    
    el.scrollIntoView({
      behavior: 'smooth',
      block: 'start',
      ...options
    });
  }
  
  return {
    $,
    $$,
    createElement,
    show,
    hide,
    toggle,
    setLoading,
    debounce,
    throttle,
    scrollIntoView
  };
  
})();

export { DomHelpers };
```

---

### /static/js/modules/lesson-viewer.js

```javascript
// Lesson viewer page module

import { FirestoreService } from '../services/firestore-service.js';
import { ContentLoader } from '../services/content-loader.js';
import { AuthService } from '../services/auth-service.js';
import { ProgressCalculator } from '../utils/progress-calculator.js';
import { UrlHelpers } from '../utils/url-helpers.js';
import { Formatters } from '../utils/formatters.js';
import { DomHelpers } from '../utils/dom-helpers.js';
import { CONSTANTS } from '../config/constants.js';

const LessonViewer = (function() {
  
  // State
  let currentCourse = null;
  let courseLessons = null;
  let courseProgress = null;
  let currentSection = null;
  let currentLesson = null;
  let currentPart = null;
  let currentContent = null;
  
  const { $, $$, show, hide, setLoading, debounce } = DomHelpers;
  
  // ════════════════════════════════════════════════════════════════════════════
  // INITIALIZATION
  // ════════════════════════════════════════════════════════════════════════════
  
  async function init() {
    const urlParams = UrlHelpers.parseLearnUrl();
    
    if (!urlParams.courseSlug || !urlParams.lessonSlug) {
      window.location.href = '/learn';
      return;
    }
    
    setLoading('#lesson-page', true);
    
    try {
      // Load course data
      currentCourse = await FirestoreService.getCourseBySlug(urlParams.courseSlug);
      
      if (!currentCourse) {
        showError('Course not found');
        return;
      }
      
      // Load lesson structure
      courseLessons = await FirestoreService.getCourseLessons(currentCourse.id);
      
      if (!courseLessons) {
        showError('Course content not available');
        return;
      }
      
      // Load user progress
      courseProgress = await FirestoreService.getCourseProgress(currentCourse.id);
      
      // Find current lesson and part
      findCurrentPosition(urlParams.lessonSlug, urlParams.partSlug);
      
      if (!currentLesson) {
        showError('Lesson not found');
        return;
      }
      
      // If no part specified, determine which part to show
      if (!currentPart) {
        currentPart = determineCurrentPart();
      }
      
      // Load content
      await loadPartContent();
      
      // Render page
      renderPage();
      
      // Update user's current position
      updateCurrentPosition();
      
      // Setup event listeners
      setupEventListeners();
      
      // Preload adjacent content
      preloadAdjacentContent();
      
    } catch (error) {
      console.error('Failed to initialize lesson viewer:', error);
      showError('Failed to load lesson');
    } finally {
      setLoading('#lesson-page', false);
    }
  }
  
  function findCurrentPosition(lessonSlug, partSlug) {
    for (const section of courseLessons.sections) {
      const lesson = section.lessons.find(l => l.slug === lessonSlug);
      if (lesson) {
        currentSection = section;
        currentLesson = lesson;
        
        if (partSlug) {
          currentPart = lesson.parts.find(p => p.slug === partSlug);
        }
        break;
      }
    }
  }
  
  function determineCurrentPart() {
    // If user has progress, find first incomplete part
    if (courseProgress?.lessonProgress?.[currentLesson.id]) {
      const completedParts = courseProgress.lessonProgress[currentLesson.id].completedParts || [];
      
      for (const part of currentLesson.parts) {
        if (part.type === CONSTANTS.PART_TYPES.CONTENT && !completedParts.includes(part.id)) {
          return part;
        }
      }
    }
    
    // Default to first content part
    return currentLesson.parts.find(p => p.type === CONSTANTS.PART_TYPES.CONTENT);
  }
  
  // ════════════════════════════════════════════════════════════════════════════
  // CONTENT LOADING
  // ════════════════════════════════════════════════════════════════════════════
  
  async function loadPartContent() {
    if (currentPart.type === CONSTANTS.PART_TYPES.QUIZ) {
      // Quiz will be handled separately
      currentContent = null;
      return;
    }
    
    currentContent = await ContentLoader.fetchLessonContent(
      currentCourse.slug,
      currentLesson.slug,
      currentPart.contentFile
    );
  }
  
  async function preloadAdjacentContent() {
    const { prev, next } = getAdjacentParts();
    const toPreload = [];
    
    if (prev && prev.type === CONSTANTS.PART_TYPES.CONTENT) {
      toPreload.push({
        courseSlug: currentCourse.slug,
        lessonSlug: prev.lessonSlug,
        contentFile: prev.contentFile
      });
    }
    
    if (next && next.type === CONSTANTS.PART_TYPES.CONTENT) {
      toPreload.push({
        courseSlug: currentCourse.slug,
        lessonSlug: next.lessonSlug,
        contentFile: next.contentFile
      });
    }
    
    if (toPreload.length > 0) {
      ContentLoader.preloadLessonContents(toPreload);
    }
  }
  
  // ════════════════════════════════════════════════════════════════════════════
  // RENDERING
  // ════════════════════════════════════════════════════════════════════════════
  
  function renderPage() {
    renderBreadcrumb();
    renderHeader();
    renderSidebar();
    renderContent();
    renderNavigation();
    renderNotesPanel();
    initInteractiveElements();
  }
  
  function renderBreadcrumb() {
    const breadcrumb = $('#breadcrumb');
    if (!breadcrumb) return;
    
    breadcrumb.innerHTML = `
      <a href="/learn">Learn</a>
      <span class="separator">/</span>
      <a href="${UrlHelpers.buildCourseUrl(currentCourse.slug)}">${currentCourse.title}</a>
      <span class="separator">/</span>
      <span>${currentLesson.title}</span>
    `;
  }
  
  function renderHeader() {
    const header = $('#lesson-header');
    if (!header) return;
    
    const isComplete = ProgressCalculator.isPartComplete(
      currentLesson.id, 
      currentPart.id, 
      courseProgress?.lessonProgress || {}
    );
    
    header.innerHTML = `
      <div class="lesson-meta-top">
        <span class="section-label">${currentSection.title}</span>
        ${currentLesson.parts.length > 1 ? `
          <span class="part-indicator">Part ${currentPart.order} of ${currentLesson.parts.filter(p => p.type === 'content').length}</span>
        ` : ''}
      </div>
      <h1>${currentPart.title}</h1>
      <div class="lesson-meta">
        <span class="duration">
          <i class="icon-clock"></i>
          ${Formatters.formatDurationShort(currentPart.duration)}
        </span>
        ${isComplete ? `
          <span class="completed-badge">
            <i class="icon-check"></i> Completed
          </span>
        ` : ''}
      </div>
    `;
  }
  
  function renderSidebar() {
    const sidebar = $('#lesson-sidebar');
    if (!sidebar) return;
    
    const lessonProgress = courseProgress?.lessonProgress || {};
    const stats = ProgressCalculator.getCourseStats(courseLessons, lessonProgress);
    
    let html = `
      <div class="sidebar-header">
        <a href="${UrlHelpers.buildCourseUrl(currentCourse.slug)}" class="back-link">
          <i class="icon-arrow-left"></i>
          <span>Back to Course</span>
        </a>
        <div class="sidebar-progress">
          <div class="progress-bar-mini">
            <div class="progress-fill" style="width: ${stats.progressPercent}%"></div>
          </div>
          <span class="progress-text">${stats.progressPercent}% complete</span>
        </div>
      </div>
      <div class="sidebar-content">
    `;
    
    for (const section of courseLessons.sections) {
      const isSectionComplete = ProgressCalculator.isSectionComplete(section, lessonProgress);
      const isCurrentSection = section.id === currentSection.id;
      
      html += `
        <div class="sidebar-section ${isCurrentSection ? 'active' : ''}" data-section-id="${section.id}">
          <button class="section-header" aria-expanded="${isCurrentSection}">
            <span class="section-status ${isSectionComplete ? 'complete' : ''}">
              ${isSectionComplete ? '<i class="icon-check"></i>' : ''}
            </span>
            <span class="section-title">${section.title}</span>
            <i class="icon-chevron-down"></i>
          </button>
          <div class="section-lessons ${isCurrentSection ? 'expanded' : ''}">
      `;
      
      for (const lesson of section.lessons) {
        const isLessonComplete = ProgressCalculator.isLessonComplete(lesson, lessonProgress);
        const isCurrentLesson = lesson.id === currentLesson.id;
        const lessonCompletedParts = lessonProgress[lesson.id]?.completedParts || [];
        
        html += `
          <div class="sidebar-lesson ${isCurrentLesson ? 'active' : ''} ${isLessonComplete ? 'complete' : ''}">
            <div class="lesson-header">
              <span class="lesson-status">
                ${isLessonComplete 
                  ? '<i class="icon-check-circle"></i>' 
                  : `<span class="lesson-progress-ring" data-progress="${ProgressCalculator.calculateLessonProgress(lesson, lessonCompletedParts)}"></span>`
                }
              </span>
              <span class="lesson-title">${lesson.title}</span>
            </div>
        `;
        
        // Show parts if current lesson or has multiple parts
        if (isCurrentLesson || lesson.parts.length > 1) {
          html += `<ul class="part-list ${isCurrentLesson ? 'expanded' : ''}">`;
          
          for (const part of lesson.parts) {
            if (part.type !== CONSTANTS.PART_TYPES.CONTENT) continue;
            
            const isPartComplete = lessonCompletedParts.includes(part.id);
            const isCurrentPart = isCurrentLesson && part.id === currentPart.id;
            const partUrl = UrlHelpers.buildPartUrl(currentCourse.slug, lesson.slug, part.slug);
            
            html += `
              <li class="part-item ${isCurrentPart ? 'active' : ''} ${isPartComplete ? 'complete' : ''}">
                <a href="${partUrl}">
                  <span class="part-status">
                    ${isPartComplete ? '<i class="icon-check"></i>' : '<span class="bullet"></span>'}
                  </span>
                  <span class="part-title">${part.title}</span>
                  <span class="part-duration">${part.duration}m</span>
                </a>
              </li>
            `;
          }
          
          html += `</ul>`;
        }
        
        html += `</div>`;
      }
      
      html += `
          </div>
        </div>
      `;
    }
    
    html += `</div>`;
    
    sidebar.innerHTML = html;
  }
  
  function renderContent() {
    const contentArea = $('#lesson-content');
    if (!contentArea) return;
    
    if (currentPart.type === CONSTANTS.PART_TYPES.QUIZ) {
      // Render quiz interface
      renderQuiz(contentArea);
    } else {
      // Render lesson content
      contentArea.innerHTML = `
        <article class="lesson-article">
          ${currentContent}
        </article>
      `;
    }
  }
  
  function renderNavigation() {
    const nav = $('#lesson-nav');
    if (!nav) return;
    
    const { prev, next } = getAdjacentParts();
    const isComplete = ProgressCalculator.isPartComplete(
      currentLesson.id,
      currentPart.id,
      courseProgress?.lessonProgress || {}
    );
    
    let html = '<div class="lesson-nav">';
    
    // Previous button
    if (prev) {
      const prevUrl = UrlHelpers.buildPartUrl(currentCourse.slug, prev.lessonSlug, prev.slug);
      html += `
        <a href="${prevUrl}" class="nav-btn nav-prev">
          <i class="icon-arrow-left"></i>
          <div class="nav-text">
            <span class="nav-label">Previous</span>
            <span class="nav-title">${prev.title}</span>
          </div>
        </a>
      `;
    } else {
      html += `<div class="nav-spacer"></div>`;
    }
    
    // Complete button
    html += `
      <button 
        class="btn ${isComplete ? 'btn-secondary' : 'btn-primary'} complete-btn"
        data-action="complete"
        ${isComplete ? 'disabled' : ''}>
        ${isComplete ? '<i class="icon-check"></i> Completed' : 'Mark Complete'}
      </button>
    `;
    
    // Next button
    if (next) {
      const nextUrl = UrlHelpers.buildPartUrl(currentCourse.slug, next.lessonSlug, next.slug);
      html += `
        <a href="${nextUrl}" class="nav-btn nav-next">
          <div class="nav-text">
            <span class="nav-label">Next</span>
            <span class="nav-title">${next.title}</span>
          </div>
          <i class="icon-arrow-right"></i>
        </a>
      `;
    } else {
      // Course complete
      html += `
        <a href="${UrlHelpers.buildCourseUrl(currentCourse.slug)}" class="nav-btn nav-finish">
          <div class="nav-text">
            <span class="nav-label">Finish</span>
            <span class="nav-title">Back to Course</span>
          </div>
          <i class="icon-check-circle"></i>
        </a>
      `;
    }
    
    html += '</div>';
    
    nav.innerHTML = html;
  }
  
  async function renderNotesPanel() {
    const panel = $('#notes-panel');
    if (!panel) return;
    
    const note = await FirestoreService.getNote(currentLesson.id);
    
    panel.innerHTML = `
      <div class="notes-header">
        <h3>My Notes</h3>
        <span class="save-status" id="save-status"></span>
      </div>
      <textarea 
        id="lesson-notes" 
        placeholder="Add your notes for this lesson..."
        aria-label="Lesson notes"
      >${note}</textarea>
    `;
  }
  
  function renderQuiz(container) {
    // Quiz rendering handled by quiz-handler.js
    container.innerHTML = `
      <div id="quiz-container" data-quiz-id="${currentPart.quizId}"></div>
    `;
    
    // Initialize quiz handler
    if (window.QuizHandler) {
      window.QuizHandler.init(currentPart.quizId, container.querySelector('#quiz-container'));
    }
  }
  
  function initInteractiveElements() {
    // Initialize chart examples
    $$('.chart-example').forEach(el => {
      if (window.ChartExample) {
        window.ChartExample.init(el);
      }
    });
    
    // Initialize accordions
    $$('.accordion-trigger').forEach(el => {
      el.addEventListener('click', handleAccordionClick);
    });
  }
  
  // ════════════════════════════════════════════════════════════════════════════
  // NAVIGATION HELPERS
  // ════════════════════════════════════════════════════════════════════════════
  
  function getAdjacentParts() {
    const allParts = [];
    
    // Flatten all content parts with their lesson info
    for (const section of courseLessons.sections) {
      for (const lesson of section.lessons) {
        for (const part of lesson.parts) {
          if (part.type === CONSTANTS.PART_TYPES.CONTENT) {
            allParts.push({
              ...part,
              lessonId: lesson.id,
              lessonSlug: lesson.slug,
              lessonTitle: lesson.title,
              sectionId: section.id
            });
          }
        }
      }
    }
    
    const currentIndex = allParts.findIndex(
      p => p.lessonId === currentLesson.id && p.id === currentPart.id
    );
    
    return {
      prev: currentIndex > 0 ? allParts[currentIndex - 1] : null,
      next: currentIndex < allParts.length - 1 ? allParts[currentIndex + 1] : null
    };
  }
  
  // ════════════════════════════════════════════════════════════════════════════
  // EVENT HANDLERS
  // ════════════════════════════════════════════════════════════════════════════
  
  function setupEventListeners() {
    // Complete button
    $('#lesson-nav')?.addEventListener('click', async (e) => {
      const btn = e.target.closest('[data-action="complete"]');
      if (btn && !btn.disabled) {
        await handleMarkComplete(btn);
      }
    });
    
    // Sidebar section toggles
    $('#lesson-sidebar')?.addEventListener('click', (e) => {
      const sectionHeader = e.target.closest('.section-header');
      if (sectionHeader) {
        handleSectionToggle(sectionHeader);
      }
    });
    
    // Notes auto-save
    const notesTextarea = $('#lesson-notes');
    if (notesTextarea) {
      notesTextarea.addEventListener('input', debounce(handleNoteSave, CONSTANTS.AUTO_SAVE_DELAY));
    }
    
    // Keyboard navigation
    document.addEventListener('keydown', handleKeyboardNav);
  }
  
  async function handleMarkComplete(btn) {
    btn.disabled = true;
    btn.innerHTML = '<i class="icon-spinner"></i> Saving...';
    
    try {
      const result = await FirestoreService.markPartComplete(
        currentCourse.id,
        currentLesson.id,
        currentPart.id,
        courseLessons
      );
      
      // Update local state
      courseProgress = {
        ...courseProgress,
        progressPercent: result.progressPercent,
        lessonProgress: {
          ...courseProgress?.lessonProgress,
          [currentLesson.id]: result.lessonProgress
        }
      };
      
      // Update UI
      renderSidebar();
      renderNavigation();
      renderHeader();
      
      // Show toast
      if (window.Toast) {
        window.Toast.success('Progress saved!');
      }
      
      // Auto-navigate to next
      const { next } = getAdjacentParts();
      if (next) {
        setTimeout(() => {
          window.location.href = UrlHelpers.buildPartUrl(
            currentCourse.slug,
            next.lessonSlug,
            next.slug
          );
        }, 500);
      }
      
    } catch (error) {
      console.error('Failed to mark complete:', error);
      btn.disabled = false;
      btn.innerHTML = 'Mark Complete';
      
      if (window.Toast) {
        window.Toast.error('Failed to save progress');
      }
    }
  }
  
  function handleSectionToggle(header) {
    const section = header.closest('.sidebar-section');
    const content = section.querySelector('.section-lessons');
    const isExpanded = header.getAttribute('aria-expanded') === 'true';
    
    header.setAttribute('aria-expanded', !isExpanded);
    content.classList.toggle('expanded', !isExpanded);
  }
  
  async function handleNoteSave(e) {
    const content = e.target.value;
    const statusEl = $('#save-status');
    
    statusEl.textContent = 'Saving...';
    
    try {
      await FirestoreService.saveNote(currentLesson.id, currentCourse.id, content);
      statusEl.textContent = 'Saved';
      setTimeout(() => { statusEl.textContent = ''; }, 2000);
    } catch (error) {
      console.error('Failed to save note:', error);
      statusEl.textContent = 'Failed to save';
    }
  }
  
  function handleKeyboardNav(e) {
    // Left arrow: previous
    if (e.key === 'ArrowLeft' && e.altKey) {
      const { prev } = getAdjacentParts();
      if (prev) {
        window.location.href = UrlHelpers.buildPartUrl(currentCourse.slug, prev.lessonSlug, prev.slug);
      }
    }
    
    // Right arrow: next
    if (e.key === 'ArrowRight' && e.altKey) {
      const { next } = getAdjacentParts();
      if (next) {
        window.location.href = UrlHelpers.buildPartUrl(currentCourse.slug, next.lessonSlug, next.slug);
      }
    }
  }
  
  function handleAccordionClick(e) {
    const trigger = e.currentTarget;
    const content = trigger.nextElementSibling;
    const isExpanded = trigger.getAttribute('aria-expanded') === 'true';
    
    trigger.setAttribute('aria-expanded', !isExpanded);
    content.classList.toggle('expanded', !isExpanded);
  }
  
  async function updateCurrentPosition() {
    if (!AuthService.isLoggedIn()) return;
    
    await FirestoreService.updateCurrentPosition(
      currentCourse.id,
      currentSection.id,
      currentLesson.id,
      currentPart.id
    );
  }
  
  function showError(message) {
    const contentArea = $('#lesson-content');
    if (contentArea) {
      contentArea.innerHTML = `
        <div class="error-state">
          <i class="icon-alert-circle"></i>
          <h2>Error</h2>
          <p>${message}</p>
          <a href="/learn" class="btn btn-primary">Back to Courses</a>
        </div>
      `;
    }
  }
  
  // ════════════════════════════════════════════════════════════════════════════
  // PUBLIC API
  // ════════════════════════════════════════════════════════════════════════════
  
  return {
    init,
    
    // Expose for debugging
    get state() {
      return {
        course: currentCourse,
        courseLessons,
        courseProgress,
        section: currentSection,
        lesson: currentLesson,
        part: currentPart
      };
    }
  };
  
})();

// Initialize on page load
document.addEventListener('DOMContentLoaded', () => {
  LessonViewer.init();
});

export { LessonViewer };
```

---

### /static/js/components/toast.js

```javascript
// Toast notification component

const Toast = (function() {
  
  let container = null;
  
  function init() {
    if (container) return;
    
    container = document.createElement('div');
    container.id = 'toast-container';
    container.setAttribute('aria-live', 'polite');
    document.body.appendChild(container);
  }
  
  function show(message, type = 'info', duration = 3000) {
    init();
    
    const toast = document.createElement('div');
    toast.className = `toast toast-${type}`;
    
    const icons = {
      success: 'check-circle',
      error: 'alert-circle',
      warning: 'alert-triangle',
      info: 'info'
    };
    
    toast.innerHTML = `
      <i class="icon-${icons[type] || 'info'}"></i>
      <span class="toast-message">${message}</span>
      <button class="toast-close" aria-label="Close">
        <i class="icon-x"></i>
      </button>
    `;
    
    // Close button handler
    toast.querySelector('.toast-close').addEventListener('click', () => {
      dismiss(toast);
    });
    
    container.appendChild(toast);
    
    // Trigger animation
    requestAnimationFrame(() => {
      toast.classList.add('show');
    });
    
    // Auto dismiss
    if (duration > 0) {
      setTimeout(() => dismiss(toast), duration);
    }
    
    return toast;
  }
  
  function dismiss(toast) {
    toast.classList.remove('show');
    toast.addEventListener('transitionend', () => {
      toast.remove();
    });
  }
  
  function success(message, duration) {
    return show(message, 'success', duration);
  }
  
  function error(message, duration) {
    return show(message, 'error', duration);
  }
  
  function warning(message, duration) {
    return show(message, 'warning', duration);
  }
  
  function info(message, duration) {
    return show(message, 'info', duration);
  }
  
  return {
    show,
    success,
    error,
    warning,
    info
  };
  
})();

// Make globally available
window.Toast = Toast;

export { Toast };
```

---

## Page Templates

### /pages/lesson.html

```html
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Lesson - Trading Buddy</title>
  
  <link rel="stylesheet" href="/static/css/main.css">
  <link rel="stylesheet" href="/static/css/pages/lesson-viewer.css">
</head>
<body>
  
  <!-- Header -->
  <header class="app-header">
    <!-- Your existing header -->
  </header>
  
  <!-- Main Layout -->
  <div id="lesson-page" class="lesson-page">
    
    <!-- Sidebar -->
    <aside id="lesson-sidebar" class="lesson-sidebar">
      <!-- Rendered by JS -->
    </aside>
    
    <!-- Main Content -->
    <main class="lesson-main">
      
      <!-- Breadcrumb -->
      <nav id="breadcrumb" class="breadcrumb" aria-label="Breadcrumb">
        <!-- Rendered by JS -->
      </nav>
      
      <!-- Lesson Header -->
      <header id="lesson-header" class="lesson-header">
        <!-- Rendered by JS -->
      </header>
      
      <!-- Lesson Content -->
      <div id="lesson-content" class="lesson-content">
        <!-- Rendered by JS -->
      </div>
      
      <!-- Navigation -->
      <nav id="lesson-nav" class="lesson-nav-container">
        <!-- Rendered by JS -->
      </nav>
      
    </main>
    
    <!-- Notes Panel -->
    <aside id="notes-panel" class="notes-panel">
      <!-- Rendered by JS -->
    </aside>
    
  </div>
  
  <!-- Scripts -->
  <script src="https://www.gstatic.com/firebasejs/9.x.x/firebase-app-compat.js"></script>
  <script src="https://www.gstatic.com/firebasejs/9.x.x/firebase-firestore-compat.js"></script>
  <script src="https://www.gstatic.com/firebasejs/9.x.x/firebase-auth-compat.js"></script>
  
  <script type="module" src="/static/js/modules/lesson-viewer.js"></script>
  <script type="module" src="/static/js/components/toast.js"></script>
  
</body>
</html>
```

---

## Summary: What Goes Where

| File | Purpose |
|------|---------|
| `config/firebase-config.js` | Firebase initialization, dev mode settings |
| `config/constants.js` | App-wide constants, enums |
| `services/firestore-service.js` | ALL Firebase read/write operations |
| `services/content-loader.js` | Fetch static HTML content files |
| `services/auth-service.js` | Authentication state management |
| `utils/progress-calculator.js` | Progress percentage calculations |
| `utils/url-helpers.js` | URL parsing and building |
| `utils/formatters.js` | Date, time, text formatting |
| `utils/dom-helpers.js` | DOM manipulation utilities |
| `modules/learning-hub.js` | Course catalog page logic |
| `modules/course-overview.js` | Single course page logic |
| `modules/lesson-viewer.js` | Lesson/part viewer logic |
| `modules/quiz-handler.js` | Quiz functionality |
| `components/*.js` | Reusable UI components |

---

## Data Flow Summary

```
┌─────────────┐     ┌──────────────┐     ┌─────────────────┐
│   Page JS   │────▶│   Services   │────▶│ Firebase/Static │
│  (modules)  │◀────│              │◀────│                 │
└─────────────┘     └──────────────┘     └─────────────────┘
       │
       ▼
┌─────────────┐
│    Utils    │
│ (helpers)   │
└─────────────┘
       │
       ▼
┌─────────────┐
│ Components  │
│   (UI)      │
└─────────────┘
```
