"""
Seed Firestore with Learning Hub Courses, Lessons, Quizzes, and Learning Paths
This script populates the database with course content following the new schema.

Currently only includes Course 1 (Introduction to Trading) for development/testing.
Simplified to 3 lessons for initial testing.
"""

import firebase_admin
from firebase_admin import credentials, firestore
from datetime import datetime

# Initialize Firebase Admin SDK
try:
    app = firebase_admin.get_app()
except ValueError:
    # Use the service account key from Downloads folder
    import os
    service_account_path = os.path.expanduser('~/Downloads/tradingbuddy-18945-firebase-adminsdk-fbsvc-93036c0185.json')
    cred = credentials.Certificate(service_account_path)
    app = firebase_admin.initialize_app(cred)

db = firestore.client()

# ═══════════════════════════════════════════════════════════════════════════════
# COURSES COLLECTION
# ═══════════════════════════════════════════════════════════════════════════════
courses = [
    {
        "id": "1",
        "slug": "intro-to-trading",
        "title": "Introduction to Trading",
        "description": "Learn the basics of financial markets, how trading works, and essential terminology every trader should know.",
        "shortDescription": "Learn trading basics, market types, and essential terminology.",
        "category": "fundamentals",
        "level": "beginner",
        "duration": 15,
        "lessonCount": 3,
        "partCount": 3,  # Total completable content parts (excludes quizzes)
        "image": "https://images.unsplash.com/photo-1611974789855-9c2a0a7236a3?w=400&h=250&fit=crop",
        "featured": True,
        "isPublished": True,
        "sortOrder": 1,
        "objectives": [
            "Understand what trading is and how markets work",
            "Learn different market types (forex, stocks, crypto)",
            "Master essential trading terminology"
        ],
        "prerequisites": [],
        "createdAt": firestore.SERVER_TIMESTAMP
    }
]

# ═══════════════════════════════════════════════════════════════════════════════
# COURSE LESSONS COLLECTION
# Simplified to 3 lessons for testing
# ═══════════════════════════════════════════════════════════════════════════════
course_lessons = [
    {
        "courseId": "1",
        "courseSlug": "intro-to-trading",
        "totalLessons": 3,
        "totalParts": 3,
        "totalDuration": 15,
        "sections": [
            {
                "id": "getting-started",
                "title": "Getting Started",
                "description": "Begin your trading journey with fundamental concepts.",
                "order": 1,
                "lessons": [
                    {
                        "id": "what-is-trading",
                        "slug": "what-is-trading",
                        "title": "What is Trading?",
                        "description": "Understand the basics of buying and selling in financial markets.",
                        "order": 1,
                        "duration": 5,
                        "partCount": 1,
                        "parts": [
                            {
                                "id": "main",
                                "slug": "main",
                                "title": "What is Trading?",
                                "order": 1,
                                "type": "content",
                                "duration": 5,
                                "contentFile": "what-is-trading/01-main.html"
                            }
                        ]
                    },
                    {
                        "id": "market-types",
                        "slug": "market-types",
                        "title": "Types of Markets",
                        "description": "Explore the different financial markets you can trade.",
                        "order": 2,
                        "duration": 5,
                        "partCount": 1,
                        "parts": [
                            {
                                "id": "main",
                                "slug": "main",
                                "title": "Types of Markets",
                                "order": 1,
                                "type": "content",
                                "duration": 5,
                                "contentFile": "market-types/01-main.html"
                            }
                        ]
                    },
                    {
                        "id": "trading-terminology",
                        "slug": "trading-terminology",
                        "title": "Essential Trading Terminology",
                        "description": "Master the language of trading with key terms.",
                        "order": 3,
                        "duration": 5,
                        "partCount": 1,
                        "parts": [
                            {
                                "id": "main",
                                "slug": "main",
                                "title": "Essential Trading Terminology",
                                "order": 1,
                                "type": "content",
                                "duration": 5,
                                "contentFile": "trading-terminology/01-main.html"
                            },
                            {
                                "id": "quiz",
                                "slug": "quiz",
                                "title": "Final Quiz",
                                "order": 2,
                                "type": "quiz",
                                "quizId": "intro-final-quiz"
                            }
                        ]
                    }
                ]
            }
        ]
    }
]

# ═══════════════════════════════════════════════════════════════════════════════
# QUIZZES COLLECTION - Simplified to 1 quiz
# ═══════════════════════════════════════════════════════════════════════════════
quizzes = [
    {
        "id": "intro-final-quiz",
        "courseId": "1",
        "lessonId": "trading-terminology",
        "title": "Introduction to Trading - Final Quiz",
        "description": "Test your understanding of trading fundamentals.",
        "passingScore": 70,
        "timeLimit": None,
        "allowRetakes": True,
        "questions": [
            {
                "id": "q1",
                "type": "multiple-choice",
                "question": "What is trading?",
                "points": 1,
                "options": [
                    {"id": "a", "text": "Saving money in a bank"},
                    {"id": "b", "text": "Buying and selling financial assets for profit"},
                    {"id": "c", "text": "Lending money to others"},
                    {"id": "d", "text": "Collecting rare items"}
                ],
                "correctAnswer": "b",
                "explanation": "Trading involves buying and selling financial assets like stocks, currencies, or commodities with the goal of making a profit."
            },
            {
                "id": "q2",
                "type": "multiple-choice",
                "question": "Which market operates 24 hours a day, 5 days a week?",
                "points": 1,
                "options": [
                    {"id": "a", "text": "Stock Market"},
                    {"id": "b", "text": "Forex Market"},
                    {"id": "c", "text": "Bond Market"},
                    {"id": "d", "text": "Commodity Market"}
                ],
                "correctAnswer": "b",
                "explanation": "The forex market operates 24 hours a day during weekdays, as trading moves across different time zones globally."
            },
            {
                "id": "q3",
                "type": "true-false",
                "question": "A stop-loss order is used to limit potential losses on a trade.",
                "points": 1,
                "correctAnswer": True,
                "explanation": "A stop-loss automatically closes your position at a predetermined price to limit losses."
            }
        ]
    }
]

# ═══════════════════════════════════════════════════════════════════════════════
# LEARNING PATHS COLLECTION
# ═══════════════════════════════════════════════════════════════════════════════
learning_paths = [
    {
        "id": "1",
        "slug": "beginners-journey",
        "title": "Complete Beginner's Journey",
        "description": "Start from zero and build a solid foundation in trading fundamentals.",
        "icon": "🚀",
        "courses": 1,
        "duration": "15 min",
        "level": "beginner",
        "courseIds": ["1"],
        "isPublished": True,
        "sortOrder": 1,
        "createdAt": firestore.SERVER_TIMESTAMP
    }
]


def seed_courses():
    """Add all courses to Firestore"""
    print("📚 Seeding courses...")
    
    batch = db.batch()
    courses_ref = db.collection('courses')
    
    for course in courses:
        doc_ref = courses_ref.document(course['id'])
        batch.set(doc_ref, course)
        print(f"  ✓ Adding course: {course['title']}")
    
    batch.commit()
    print(f"✅ Added {len(courses)} courses to Firestore")


def seed_course_lessons():
    """Add all course lessons to Firestore"""
    print("\n📖 Seeding course lessons...")
    
    batch = db.batch()
    lessons_ref = db.collection('courseLessons')
    
    for lesson_doc in course_lessons:
        doc_ref = lessons_ref.document(lesson_doc['courseId'])
        batch.set(doc_ref, lesson_doc)
        print(f"  ✓ Adding lessons for course: {lesson_doc['courseId']}")
    
    batch.commit()
    print(f"✅ Added {len(course_lessons)} course lesson documents to Firestore")


def seed_quizzes():
    """Add all quizzes to Firestore"""
    print("\n📝 Seeding quizzes...")
    
    batch = db.batch()
    quizzes_ref = db.collection('quizzes')
    
    for quiz in quizzes:
        doc_ref = quizzes_ref.document(quiz['id'])
        batch.set(doc_ref, quiz)
        print(f"  ✓ Adding quiz: {quiz['title']}")
    
    batch.commit()
    print(f"✅ Added {len(quizzes)} quizzes to Firestore")


def seed_learning_paths():
    """Add all learning paths to Firestore"""
    print("\n🛤️  Seeding learning paths...")
    
    batch = db.batch()
    paths_ref = db.collection('learningPaths')
    
    for path in learning_paths:
        doc_ref = paths_ref.document(path['id'])
        batch.set(doc_ref, path)
        print(f"  ✓ Adding path: {path['title']}")
    
    batch.commit()
    print(f"✅ Added {len(learning_paths)} learning paths to Firestore")


def clear_collections():
    """Clear existing data before reseeding"""
    print("\n🗑️  Clearing existing collections...")
    
    collections_to_clear = ['courses', 'courseLessons', 'quizzes', 'learningPaths']
    
    for collection_name in collections_to_clear:
        docs = db.collection(collection_name).get()
        for doc in docs:
            doc.reference.delete()
        print(f"  ✓ Cleared {collection_name}: {len(docs)} documents deleted")


def verify_data():
    """Verify the data was added correctly"""
    print("\n🔍 Verifying data...")
    
    # Check courses
    courses_docs = db.collection('courses').get()
    print(f"  ✓ Courses in database: {len(courses_docs)}")
    
    # Check course lessons
    lessons_docs = db.collection('courseLessons').get()
    print(f"  ✓ Course lessons in database: {len(lessons_docs)}")
    
    # Check quizzes
    quizzes_docs = db.collection('quizzes').get()
    print(f"  ✓ Quizzes in database: {len(quizzes_docs)}")
    
    # Check learning paths
    paths_docs = db.collection('learningPaths').get()
    print(f"  ✓ Learning paths in database: {len(paths_docs)}")
    
    # Sample verification
    print("\n📋 Course 1 Structure:")
    course_1 = db.collection('courses').document('1').get()
    if course_1.exists:
        data = course_1.to_dict()
        print(f"    - slug: {data.get('slug', 'N/A')}")
        print(f"    - title: {data.get('title', 'N/A')}")
        print(f"    - lessonCount: {data.get('lessonCount', 'N/A')}")
    
    lessons_1 = db.collection('courseLessons').document('1').get()
    if lessons_1.exists:
        data = lessons_1.to_dict()
        sections = data.get('sections', [])
        print(f"    - sections: {len(sections)}")
        for section in sections:
            print(f"      • {section['title']}: {len(section['lessons'])} lessons")


if __name__ == "__main__":
    print("=" * 60)
    print("🎓 TradingBuddy Learning Hub - Database Seeder")
    print("   Course 1 Only (Development Mode)")
    print("=" * 60)
    
    # Clear existing data first
    clear_collections()
    
    # Seed all collections
    seed_courses()
    seed_course_lessons()
    seed_quizzes()
    seed_learning_paths()
    
    # Verify
    verify_data()
    
    print("\n" + "=" * 60)
    print("✅ Database seeded successfully!")
    print("=" * 60)
    print("\nCurrent Data:")
    print("  📦 courses        - 1 document (intro-to-trading)")
    print("  📦 courseLessons  - 1 document (3 lessons in 1 section)")
    print("  📦 quizzes        - 1 document")
    print("  📦 learningPaths  - 1 document")
    print("\n  📂 LESSON STRUCTURE:")
    print("      Section 1: Getting Started (3 lessons)")
    print("        • what-is-trading")
    print("        • market-types")
    print("        • trading-terminology + quiz")
    print("\n  🔗 URL PATTERNS:")
    print("      /learn/intro-to-trading/what-is-trading")
    print("      /learn/intro-to-trading/market-types")
    print("      /learn/intro-to-trading/trading-terminology")
    print("=" * 60)
