"""
Seed Firestore with Learning Hub Courses and Learning Paths
This script populates the database with all course content.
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

# All 20 Courses
courses = [
    # Fundamentals - Beginner
    {
        "id": "1",
        "title": "Introduction to Trading",
        "description": "Learn the basics of financial markets, how trading works, and essential terminology every trader should know.",
        "category": "fundamentals",
        "level": "beginner",
        "duration": 45,
        "lessons": 8,
        "image": "https://images.unsplash.com/photo-1611974789855-9c2a0a7236a3?w=400&h=250&fit=crop",
        "featured": True,
        "isPublished": True,
        "sortOrder": 1,
        "createdAt": firestore.SERVER_TIMESTAMP
    },
    {
        "id": "2",
        "title": "Understanding Candlestick Charts",
        "description": "Master the art of reading candlestick patterns and understand what they reveal about market sentiment.",
        "category": "fundamentals",
        "level": "beginner",
        "duration": 60,
        "lessons": 12,
        "image": "https://images.unsplash.com/photo-1642790106117-e829e14a795f?w=400&h=250&fit=crop",
        "featured": True,
        "isPublished": True,
        "sortOrder": 2,
        "createdAt": firestore.SERVER_TIMESTAMP
    },
    {
        "id": "3",
        "title": "Market Structure Basics",
        "description": "Understand how markets move, identify trends, ranges, and learn to read price action effectively.",
        "category": "fundamentals",
        "level": "beginner",
        "duration": 55,
        "lessons": 10,
        "image": "https://images.unsplash.com/photo-1590283603385-17ffb3a7f29f?w=400&h=250&fit=crop",
        "featured": False,
        "isPublished": True,
        "sortOrder": 3,
        "createdAt": firestore.SERVER_TIMESTAMP
    },
    # Smart Money Concepts
    {
        "id": "4",
        "title": "Smart Money Concepts Fundamentals",
        "description": "Discover how institutional traders move markets and learn to identify their footprints in price action.",
        "category": "smc",
        "level": "intermediate",
        "duration": 90,
        "lessons": 15,
        "image": "https://images.unsplash.com/photo-1551288049-bebda4e38f71?w=400&h=250&fit=crop",
        "featured": True,
        "isPublished": True,
        "sortOrder": 4,
        "createdAt": firestore.SERVER_TIMESTAMP
    },
    {
        "id": "5",
        "title": "Order Blocks & Breaker Blocks",
        "description": "Learn to identify and trade order blocks - key institutional supply and demand zones.",
        "category": "smc",
        "level": "intermediate",
        "duration": 75,
        "lessons": 12,
        "image": "https://images.unsplash.com/photo-1460925895917-afdab827c52f?w=400&h=250&fit=crop",
        "featured": False,
        "isPublished": True,
        "sortOrder": 5,
        "createdAt": firestore.SERVER_TIMESTAMP
    },
    {
        "id": "6",
        "title": "Fair Value Gaps (FVG) Trading",
        "description": "Master the concept of imbalance in price and learn to trade fair value gaps effectively.",
        "category": "smc",
        "level": "intermediate",
        "duration": 60,
        "lessons": 10,
        "image": "https://images.unsplash.com/photo-1535320903710-d993d3d77d29?w=400&h=250&fit=crop",
        "featured": False,
        "isPublished": True,
        "sortOrder": 6,
        "createdAt": firestore.SERVER_TIMESTAMP
    },
    {
        "id": "7",
        "title": "Change of Character (CHoCH) & BOS",
        "description": "Understand market structure shifts and learn to identify trend changes before they happen.",
        "category": "smc",
        "level": "advanced",
        "duration": 80,
        "lessons": 14,
        "image": "https://images.unsplash.com/photo-1504868584819-f8e8b4b6d7e3?w=400&h=250&fit=crop",
        "featured": False,
        "isPublished": True,
        "sortOrder": 7,
        "createdAt": firestore.SERVER_TIMESTAMP
    },
    # Supply & Demand
    {
        "id": "8",
        "title": "Supply & Demand Zones Essentials",
        "description": "Learn to identify high-probability supply and demand zones where institutions accumulate and distribute.",
        "category": "supply-demand",
        "level": "beginner",
        "duration": 70,
        "lessons": 11,
        "image": "https://images.unsplash.com/photo-1526304640581-d334cdbbf45e?w=400&h=250&fit=crop",
        "featured": False,
        "isPublished": True,
        "sortOrder": 8,
        "createdAt": firestore.SERVER_TIMESTAMP
    },
    {
        "id": "9",
        "title": "Zone Refinement Techniques",
        "description": "Advanced techniques for refining supply and demand zones to improve entry precision.",
        "category": "supply-demand",
        "level": "intermediate",
        "duration": 65,
        "lessons": 10,
        "image": "https://images.unsplash.com/photo-1559526324-4b87b5e36e44?w=400&h=250&fit=crop",
        "featured": False,
        "isPublished": True,
        "sortOrder": 9,
        "createdAt": firestore.SERVER_TIMESTAMP
    },
    {
        "id": "10",
        "title": "Trading Fresh vs Tested Zones",
        "description": "Learn the difference between fresh and tested zones and how to trade them with different strategies.",
        "category": "supply-demand",
        "level": "advanced",
        "duration": 55,
        "lessons": 9,
        "image": "https://images.unsplash.com/photo-1611162617474-5b21e879e113?w=400&h=250&fit=crop",
        "featured": False,
        "isPublished": True,
        "sortOrder": 10,
        "createdAt": firestore.SERVER_TIMESTAMP
    },
    # ICT Concepts
    {
        "id": "11",
        "title": "ICT Concepts Introduction",
        "description": "Get started with Inner Circle Trader methodology and understand the core principles.",
        "category": "ict",
        "level": "intermediate",
        "duration": 120,
        "lessons": 20,
        "image": "https://images.unsplash.com/photo-1518186285589-2f7649de83e0?w=400&h=250&fit=crop",
        "featured": True,
        "isPublished": True,
        "sortOrder": 11,
        "createdAt": firestore.SERVER_TIMESTAMP
    },
    {
        "id": "12",
        "title": "Liquidity Concepts & Stop Hunts",
        "description": "Understand how smart money hunts liquidity and learn to position yourself on the right side.",
        "category": "ict",
        "level": "intermediate",
        "duration": 85,
        "lessons": 14,
        "image": "https://images.unsplash.com/photo-1642790595397-7047dc98fa72?w=400&h=250&fit=crop",
        "featured": False,
        "isPublished": True,
        "sortOrder": 12,
        "createdAt": firestore.SERVER_TIMESTAMP
    },
    {
        "id": "13",
        "title": "Optimal Trade Entry (OTE)",
        "description": "Master the ICT Optimal Trade Entry technique using Fibonacci and premium/discount arrays.",
        "category": "ict",
        "level": "advanced",
        "duration": 70,
        "lessons": 12,
        "image": "https://images.unsplash.com/photo-1563986768609-322da13575f3?w=400&h=250&fit=crop",
        "featured": False,
        "isPublished": True,
        "sortOrder": 13,
        "createdAt": firestore.SERVER_TIMESTAMP
    },
    {
        "id": "14",
        "title": "ICT Kill Zones & Session Times",
        "description": "Learn the most volatile trading sessions and when smart money is most active.",
        "category": "ict",
        "level": "intermediate",
        "duration": 50,
        "lessons": 8,
        "image": "https://images.unsplash.com/photo-1501167786227-4cba60f6d58f?w=400&h=250&fit=crop",
        "featured": False,
        "isPublished": True,
        "sortOrder": 14,
        "createdAt": firestore.SERVER_TIMESTAMP
    },
    # Risk Management
    {
        "id": "15",
        "title": "Risk Management Fundamentals",
        "description": "The most important skill in trading - learn to protect your capital and trade sustainably.",
        "category": "risk-management",
        "level": "beginner",
        "duration": 60,
        "lessons": 10,
        "image": "https://images.unsplash.com/photo-1554224155-6726b3ff858f?w=400&h=250&fit=crop",
        "featured": True,
        "isPublished": True,
        "sortOrder": 15,
        "createdAt": firestore.SERVER_TIMESTAMP
    },
    {
        "id": "16",
        "title": "Position Sizing Strategies",
        "description": "Learn different position sizing methods and how to calculate appropriate risk per trade.",
        "category": "risk-management",
        "level": "intermediate",
        "duration": 45,
        "lessons": 7,
        "image": "https://images.unsplash.com/photo-1579532537598-459ecdaf39cc?w=400&h=250&fit=crop",
        "featured": False,
        "isPublished": True,
        "sortOrder": 16,
        "createdAt": firestore.SERVER_TIMESTAMP
    },
    {
        "id": "17",
        "title": "Advanced Risk Metrics",
        "description": "Understand drawdown, risk-reward ratios, expectancy, and other key performance metrics.",
        "category": "risk-management",
        "level": "advanced",
        "duration": 55,
        "lessons": 9,
        "image": "https://images.unsplash.com/photo-1551288049-bebda4e38f71?w=400&h=250&fit=crop",
        "featured": False,
        "isPublished": True,
        "sortOrder": 17,
        "createdAt": firestore.SERVER_TIMESTAMP
    },
    # Trading Psychology
    {
        "id": "18",
        "title": "Trading Psychology 101",
        "description": "Master your emotions and develop the mental framework needed for consistent trading.",
        "category": "psychology",
        "level": "beginner",
        "duration": 50,
        "lessons": 8,
        "image": "https://images.unsplash.com/photo-1507003211169-0a1dd7228f2d?w=400&h=250&fit=crop",
        "featured": False,
        "isPublished": True,
        "sortOrder": 18,
        "createdAt": firestore.SERVER_TIMESTAMP
    },
    {
        "id": "19",
        "title": "Overcoming Fear & Greed",
        "description": "Practical techniques to manage the two most destructive emotions in trading.",
        "category": "psychology",
        "level": "intermediate",
        "duration": 65,
        "lessons": 11,
        "image": "https://images.unsplash.com/photo-1494883759339-0b042055a4ee?w=400&h=250&fit=crop",
        "featured": False,
        "isPublished": True,
        "sortOrder": 19,
        "createdAt": firestore.SERVER_TIMESTAMP
    },
    {
        "id": "20",
        "title": "Building a Trading Routine",
        "description": "Create sustainable habits and routines that support long-term trading success.",
        "category": "psychology",
        "level": "beginner",
        "duration": 40,
        "lessons": 6,
        "image": "https://images.unsplash.com/photo-1434030216411-0b793f4b4173?w=400&h=250&fit=crop",
        "featured": False,
        "isPublished": True,
        "sortOrder": 20,
        "createdAt": firestore.SERVER_TIMESTAMP
    }
]

# Learning Paths
learning_paths = [
    {
        "id": "1",
        "title": "Complete Beginner's Journey",
        "description": "Start from zero and build a solid foundation in trading fundamentals, risk management, and psychology.",
        "icon": "🚀",
        "courses": 6,
        "duration": "8 hours",
        "level": "beginner",
        "courseIds": ["1", "2", "3", "8", "15", "18"],
        "isPublished": True,
        "sortOrder": 1,
        "createdAt": firestore.SERVER_TIMESTAMP
    },
    {
        "id": "2",
        "title": "Smart Money Mastery",
        "description": "Deep dive into institutional trading concepts, order flow, and market manipulation patterns.",
        "icon": "🎯",
        "courses": 8,
        "duration": "12 hours",
        "level": "intermediate",
        "courseIds": ["4", "5", "6", "7", "8", "9", "10", "12"],
        "isPublished": True,
        "sortOrder": 2,
        "createdAt": firestore.SERVER_TIMESTAMP
    },
    {
        "id": "3",
        "title": "ICT Trading Strategy",
        "description": "Complete ICT methodology from basics to advanced concepts with real trading examples.",
        "icon": "📊",
        "courses": 10,
        "duration": "15 hours",
        "level": "intermediate",
        "courseIds": ["3", "4", "7", "11", "12", "13", "14", "15", "16", "19"],
        "isPublished": True,
        "sortOrder": 3,
        "createdAt": firestore.SERVER_TIMESTAMP
    },
    {
        "id": "4",
        "title": "Risk & Psychology Master",
        "description": "Focus on the mental game and risk management to become a consistent, disciplined trader.",
        "icon": "🧠",
        "courses": 5,
        "duration": "6 hours",
        "level": "all",
        "courseIds": ["15", "16", "17", "18", "19", "20"],
        "isPublished": True,
        "sortOrder": 4,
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

def verify_data():
    """Verify the data was added correctly"""
    print("\n🔍 Verifying data...")
    
    # Check courses
    courses_docs = db.collection('courses').get()
    print(f"  ✓ Courses in database: {len(courses_docs)}")
    
    # Check learning paths
    paths_docs = db.collection('learningPaths').get()
    print(f"  ✓ Learning paths in database: {len(paths_docs)}")

if __name__ == "__main__":
    print("=" * 50)
    print("🎓 TradingBuddy Learning Hub - Course Seeder")
    print("=" * 50)
    
    seed_courses()
    seed_learning_paths()
    verify_data()
    
    print("\n" + "=" * 50)
    print("✅ All course data seeded successfully!")
    print("=" * 50)
