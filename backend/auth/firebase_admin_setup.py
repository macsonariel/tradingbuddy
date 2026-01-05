"""
Firebase Admin SDK Setup for TradingBuddy
Creates Firestore collections and initial documents with proper schema structure.

SETUP INSTRUCTIONS:
1. Go to Firebase Console > Project Settings > Service Accounts
2. Click "Generate new private key" 
3. Save the JSON file as 'serviceAccountKey.json' in the backend/auth folder
4. Run this script: python firebase_admin_setup.py
"""

import firebase_admin
from firebase_admin import credentials, firestore
from datetime import datetime, timedelta
import os

# Path to service account key
SERVICE_ACCOUNT_PATH = os.path.join(os.path.dirname(__file__), 'serviceAccountKey.json')


def initialize_firebase():
    """Initialize Firebase Admin SDK"""
    if not os.path.exists(SERVICE_ACCOUNT_PATH):
        print("❌ ERROR: serviceAccountKey.json not found!")
        print("\n📝 To get your service account key:")
        print("   1. Go to Firebase Console: https://console.firebase.google.com/")
        print("   2. Select your project 'tradingbuddy'")
        print("   3. Go to Project Settings (gear icon)")
        print("   4. Click 'Service accounts' tab")
        print("   5. Click 'Generate new private key'")
        print("   6. Save the file as 'serviceAccountKey.json' in backend/auth/")
        return None
    
    try:
        cred = credentials.Certificate(SERVICE_ACCOUNT_PATH)
        firebase_admin.initialize_app(cred)
        print("✅ Firebase Admin SDK initialized successfully")
        # Use standard Firestore database
        return firestore.client()
    except Exception as e:
        print(f"❌ Firebase initialization error: {e}")
        return None


def create_sample_user(db, user_id="sample_user_123"):
    """Create a sample user document with full schema"""
    
    user_ref = db.collection('users').document(user_id)
    
    # Main user document
    user_data = {
        'uid': user_id,
        'email': 'john.doe@example.com',
        'displayName': 'John Doe',
        'photoURL': '',
        'firstName': 'John',
        'lastName': 'Doe',
        'username': '@johndoe_trades',
        'location': 'New York, USA',
        'timezone': 'America/New_York',
        'accountType': 'pro',  # free | pro | premium
        'emailVerified': True,
        'phoneVerified': True,
        'phone': '+1234567890',
        'twoFactorEnabled': False,
        'createdAt': firestore.SERVER_TIMESTAMP,
        'lastLoginAt': firestore.SERVER_TIMESTAMP,
        'lastActiveAt': firestore.SERVER_TIMESTAMP,
    }
    
    user_ref.set(user_data)
    print(f"✅ Created user document: users/{user_id}")
    
    return user_ref


def create_user_settings(db, user_id):
    """Create user settings/preferences document"""
    
    settings_ref = db.collection('users').document(user_id).collection('settings').document('preferences')
    
    settings_data = {
        # Trading Preferences
        'primaryMarket': 'forex',  # forex | stocks | crypto | indices
        'defaultSymbol': 'XAUUSD',
        'defaultTimeframe': '1h',  # 1m | 5m | 15m | 1h | 4h | 1d
        'riskPerTrade': 1.0,  # Percentage
        
        # Chart Analysis Preferences
        'autoDetectSwings': True,
        'showChochBos': True,
        'showLiquidityZones': True,
        'showOrderBlocks': False,
        'showFVG': True,
        'showSupplyDemand': True,
        
        # Notification Preferences
        'priceAlerts': True,
        'structureBreaks': True,
        'riskWarnings': True,
        'dailyReminder': False,
        'emailNotifications': True,
        'pushNotifications': True,
        
        # Appearance
        'theme': 'dark',  # light | dark | system
        'compactMode': False,
        'showTooltips': True,
        
        'updatedAt': firestore.SERVER_TIMESTAMP,
    }
    
    settings_ref.set(settings_data)
    print(f"✅ Created settings document: users/{user_id}/settings/preferences")


def create_user_sessions(db, user_id):
    """Create sample session documents"""
    
    sessions_ref = db.collection('users').document(user_id).collection('sessions')
    
    # Current session
    session_data = {
        'sessionId': 'sess_abc123',
        'deviceType': 'desktop',
        'browser': 'Chrome',
        'os': 'Windows',
        'ipAddress': '192.168.1.1',
        'location': 'New York, USA',
        'userAgent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
        'isCurrent': True,
        'createdAt': firestore.SERVER_TIMESTAMP,
        'lastActiveAt': firestore.SERVER_TIMESTAMP,
        'expiresAt': datetime.now() + timedelta(days=30),
    }
    
    sessions_ref.document('sess_abc123').set(session_data)
    print(f"✅ Created session document: users/{user_id}/sessions/sess_abc123")


def create_user_billing(db, user_id):
    """Create billing subscription and payment documents"""
    
    # Subscription document
    billing_ref = db.collection('users').document(user_id).collection('billing').document('subscription')
    
    subscription_data = {
        'plan': 'pro',  # free | pro | premium
        'status': 'active',  # active | cancelled | past_due | trialing
        'priceMonthly': 29.00,
        'currency': 'USD',
        'currentPeriodStart': datetime.now(),
        'currentPeriodEnd': datetime.now() + timedelta(days=30),
        'cancelAtPeriodEnd': False,
        'trialEnd': None,
        'stripeCustomerId': None,
        'stripeSubscriptionId': None,
    }
    
    billing_ref.set(subscription_data)
    print(f"✅ Created billing subscription: users/{user_id}/billing/subscription")
    
    # Payment history
    payments_ref = db.collection('users').document(user_id).collection('billing').document('subscription').collection('payments')
    
    payment_data = {
        'paymentId': 'pay_123abc',
        'amount': 29.00,
        'currency': 'USD',
        'status': 'succeeded',  # succeeded | pending | failed | refunded
        'description': 'Pro Plan - Monthly',
        'paymentMethod': {
            'type': 'card',
            'brand': 'mastercard',
            'last4': '4582',
            'expMonth': 8,
            'expYear': 2026,
        },
        'invoiceUrl': None,
        'receiptUrl': None,
        'createdAt': firestore.SERVER_TIMESTAMP,
    }
    
    payments_ref.document('pay_123abc').set(payment_data)
    print(f"✅ Created payment document: users/{user_id}/billing/subscription/payments/pay_123abc")


def create_user_payment_methods(db, user_id):
    """Create saved payment methods"""
    
    methods_ref = db.collection('users').document(user_id).collection('paymentMethods')
    
    method_data = {
        'methodId': 'pm_123xyz',
        'type': 'card',  # card | paypal | bank
        'isDefault': True,
        'card': {
            'brand': 'mastercard',
            'last4': '4582',
            'expMonth': 8,
            'expYear': 2026,
        },
        'billingAddress': {
            'line1': '123 Trading St',
            'city': 'New York',
            'state': 'NY',
            'postalCode': '10001',
            'country': 'US',
        },
        'createdAt': firestore.SERVER_TIMESTAMP,
    }
    
    methods_ref.document('pm_123xyz').set(method_data)
    print(f"✅ Created payment method: users/{user_id}/paymentMethods/pm_123xyz")


def create_user_trades(db, user_id):
    """Create sample trade journal entries"""
    
    trades_ref = db.collection('users').document(user_id).collection('trades')
    
    trades = [
        {
            'tradeId': 'trade_001',
            'symbol': 'BTCUSDT',
            'direction': 'long',
            'entryPrice': 42150.00,
            'exitPrice': 43650.00,
            'stopLoss': 41500.00,
            'takeProfit': 44000.00,
            'positionSize': 0.5,
            'leverage': 10,
            'entryTime': datetime(2025, 12, 1, 10, 30),
            'exitTime': datetime(2025, 12, 1, 11, 30),
            'duration': '1h',
            'status': 'closed',
            'outcome': 'win',
            'pnlAmount': 750.00,
            'pnlPercent': 3.5,
            'riskRewardRatio': 2.3,
            'strategy': 'breakout',
            'tags': ['breakout', 'swing', 'london-session'],
            'setup': 'Break above resistance with high volume',
            'notes': 'Clean breakout trade. Entered on retest of broken level.',
            'emotions': 'confident',
            'chartSnapshotUrl': None,
            'timeframe': '1h',
            'marketCondition': 'trending',
            'createdAt': firestore.SERVER_TIMESTAMP,
            'updatedAt': firestore.SERVER_TIMESTAMP,
        },
        {
            'tradeId': 'trade_002',
            'symbol': 'ETHUSDT',
            'direction': 'short',
            'entryPrice': 2250.00,
            'exitPrice': 2277.00,
            'stopLoss': 2280.00,
            'takeProfit': 2180.00,
            'positionSize': 2.0,
            'leverage': 5,
            'entryTime': datetime(2025, 11, 20, 14, 0),
            'exitTime': datetime(2025, 11, 20, 18, 0),
            'duration': '4h',
            'status': 'closed',
            'outcome': 'loss',
            'pnlAmount': -54.00,
            'pnlPercent': -1.2,
            'riskRewardRatio': 0,
            'strategy': 'reject',
            'tags': ['rejection', 'supply-zone'],
            'setup': 'Rejection at supply zone',
            'notes': 'Stopped out. Should have waited for confirmation.',
            'emotions': 'fearful',
            'chartSnapshotUrl': None,
            'timeframe': '4h',
            'marketCondition': 'ranging',
            'createdAt': firestore.SERVER_TIMESTAMP,
            'updatedAt': firestore.SERVER_TIMESTAMP,
        },
        {
            'tradeId': 'trade_003',
            'symbol': 'SOLUSDT',
            'direction': 'long',
            'entryPrice': 98.50,
            'exitPrice': 106.50,
            'stopLoss': 95.00,
            'takeProfit': 110.00,
            'positionSize': 50.0,
            'leverage': 3,
            'entryTime': datetime(2025, 10, 8, 9, 15),
            'exitTime': datetime(2025, 10, 8, 9, 30),
            'duration': '15m',
            'status': 'closed',
            'outcome': 'win',
            'pnlAmount': 400.00,
            'pnlPercent': 8.1,
            'riskRewardRatio': 2.3,
            'strategy': 'momentum',
            'tags': ['momentum', 'scalp'],
            'setup': 'Strong momentum candle with volume spike',
            'notes': 'Quick scalp. Momentum was strong.',
            'emotions': 'confident',
            'chartSnapshotUrl': None,
            'timeframe': '15m',
            'marketCondition': 'trending',
            'createdAt': firestore.SERVER_TIMESTAMP,
            'updatedAt': firestore.SERVER_TIMESTAMP,
        },
    ]
    
    for trade in trades:
        trades_ref.document(trade['tradeId']).set(trade)
        print(f"✅ Created trade: users/{user_id}/trades/{trade['tradeId']}")


def create_user_journal_stats(db, user_id):
    """Create aggregated journal statistics"""
    
    stats_ref = db.collection('users').document(user_id).collection('journalStats').document('stats')
    
    stats_data = {
        'totalTrades': 47,
        'winningTrades': 32,
        'losingTrades': 14,
        'breakevenTrades': 1,
        'winRate': 68.0,
        'totalPnlPercent': 24.3,
        'totalPnlAmount': 4850.00,
        'averageWin': 5.2,
        'averageLoss': -2.1,
        'profitFactor': 2.48,
        'largestWin': 12.4,
        'largestLoss': -4.5,
        'averageRR': 2.1,
        'currentStreak': 3,  # Positive = wins, negative = losses
        'bestStreak': 7,
        'worstStreak': -4,
        'tradingDays': 23,
        'averageTradesPerDay': 2.0,
        'lastUpdated': firestore.SERVER_TIMESTAMP,
    }
    
    stats_ref.set(stats_data)
    print(f"✅ Created journal stats: users/{user_id}/journalStats/stats")


def create_user_learning_progress(db, user_id):
    """Create learning hub progress document"""
    
    progress_ref = db.collection('users').document(user_id).collection('learningProgress').document('progress')
    
    progress_data = {
        'experienceLevel': 'intermediate',  # beginner | intermediate | advanced
        'totalXP': 2450,
        'totalCoursesCompleted': 5,
        'totalCoursesInProgress': 2,
        'totalLessonsCompleted': 47,
        'totalLearningTimeMinutes': 840,  # 14 hours
        'currentStreak': 5,
        'longestStreak': 12,
        'lastLearningDate': firestore.SERVER_TIMESTAMP,
        'achievements': ['first_course', 'week_streak', 'smc_beginner'],
        'lastUpdated': firestore.SERVER_TIMESTAMP,
    }
    
    progress_ref.set(progress_data)
    print(f"✅ Created learning progress: users/{user_id}/learningProgress/progress")


def create_user_course_progress(db, user_id):
    """Create course progress documents"""
    
    course_progress_ref = db.collection('users').document(user_id).collection('courseProgress')
    
    courses = [
        {
            'courseId': 4,  # SMC Fundamentals
            'status': 'in_progress',
            'progressPercent': 35,
            'lessonsCompleted': [1, 2, 3, 4, 5],
            'currentLessonId': 6,
            'startedAt': datetime(2025, 11, 15),
            'completedAt': None,
            'lastAccessedAt': firestore.SERVER_TIMESTAMP,
            'timeSpentMinutes': 95,
            'quizScores': {'1': 90, '2': 85, '3': 100, '4': 80, '5': 95},
            'notes': {'3': 'Important: Order blocks form at the base of impulsive moves'},
            'bookmarkedLessons': [3, 5],
        },
        {
            'courseId': 1,  # Introduction to Trading
            'status': 'completed',
            'progressPercent': 100,
            'lessonsCompleted': [1, 2, 3, 4, 5, 6, 7, 8],
            'currentLessonId': None,
            'startedAt': datetime(2025, 10, 1),
            'completedAt': datetime(2025, 10, 10),
            'lastAccessedAt': datetime(2025, 10, 10),
            'timeSpentMinutes': 45,
            'quizScores': {'1': 100, '2': 95, '3': 90, '4': 100, '5': 85, '6': 90, '7': 95, '8': 100},
            'notes': {},
            'bookmarkedLessons': [],
        },
    ]
    
    for course in courses:
        course_progress_ref.document(str(course['courseId'])).set(course)
        print(f"✅ Created course progress: users/{user_id}/courseProgress/{course['courseId']}")


def create_user_saved_analyses(db, user_id):
    """Create saved chart analyses"""
    
    analyses_ref = db.collection('users').document(user_id).collection('savedAnalyses')
    
    analysis_data = {
        'analysisId': 'analysis_001',
        'title': 'EURUSD — ICT Intraday Analysis',
        'symbol': 'EURUSD',
        'timeframe': '15m',
        'analysisType': 'ict',  # smc | ict | supply_demand | custom
        'chartSnapshotUrl': None,
        'annotations': [
            {'type': 'order_block', 'x1': 100, 'y1': 1.0850, 'x2': 120, 'y2': 1.0870},
            {'type': 'fvg', 'x1': 130, 'y1': 1.0890, 'x2': 135, 'y2': 1.0920},
        ],
        'concepts': ['order_block', 'fvg', 'liquidity_sweep', 'choch'],
        'bias': 'bullish',
        'notes': 'Looking for long entry at OTE level after liquidity sweep below Asian lows.',
        'tags': ['swing-trade', 'ict', 'london-session'],
        'isPublic': False,
        'createdAt': firestore.SERVER_TIMESTAMP,
        'updatedAt': firestore.SERVER_TIMESTAMP,
    }
    
    analyses_ref.document('analysis_001').set(analysis_data)
    print(f"✅ Created saved analysis: users/{user_id}/savedAnalyses/analysis_001")


def create_user_watchlist(db, user_id):
    """Create watchlist entries"""
    
    watchlist_ref = db.collection('users').document(user_id).collection('watchlist')
    
    symbols = [
        {
            'symbol': 'XAUUSD',
            'displayName': 'Gold',
            'market': 'forex',
            'alerts': [
                {'type': 'price_above', 'value': 2100, 'enabled': True},
                {'type': 'price_below', 'value': 1950, 'enabled': True},
            ],
            'notes': 'Watching for breakout above ATH',
            'sortOrder': 1,
            'addedAt': firestore.SERVER_TIMESTAMP,
        },
        {
            'symbol': 'BTCUSDT',
            'displayName': 'Bitcoin',
            'market': 'crypto',
            'alerts': [
                {'type': 'price_above', 'value': 50000, 'enabled': True},
            ],
            'notes': None,
            'sortOrder': 2,
            'addedAt': firestore.SERVER_TIMESTAMP,
        },
        {
            'symbol': 'EURUSD',
            'displayName': 'Euro/USD',
            'market': 'forex',
            'alerts': [],
            'notes': 'Key levels: 1.0850, 1.1000',
            'sortOrder': 3,
            'addedAt': firestore.SERVER_TIMESTAMP,
        },
    ]
    
    for item in symbols:
        watchlist_ref.document(item['symbol']).set(item)
        print(f"✅ Created watchlist item: users/{user_id}/watchlist/{item['symbol']}")


def create_courses_collection(db):
    """Create the global courses collection"""
    
    courses_ref = db.collection('courses')
    
    courses = [
        {
            'courseId': 1,
            'title': 'Introduction to Trading',
            'description': 'Learn the basics of financial markets, how trading works, and essential terminology every trader should know.',
            'category': 'fundamentals',
            'level': 'beginner',
            'thumbnailUrl': 'https://images.unsplash.com/photo-1611974789855-9c2a0a7236a3?w=400&h=250&fit=crop',
            'durationMinutes': 45,
            'lessonsCount': 8,
            'lessons': [
                {'id': 1, 'title': 'What is Trading?', 'duration': 5, 'type': 'video'},
                {'id': 2, 'title': 'Types of Markets', 'duration': 6, 'type': 'video'},
                {'id': 3, 'title': 'Understanding Price', 'duration': 5, 'type': 'video'},
                {'id': 4, 'title': 'Buy vs Sell', 'duration': 5, 'type': 'video'},
                {'id': 5, 'title': 'Trading Platforms', 'duration': 7, 'type': 'video'},
                {'id': 6, 'title': 'Key Terminology', 'duration': 6, 'type': 'text'},
                {'id': 7, 'title': 'Your First Trade', 'duration': 6, 'type': 'interactive'},
                {'id': 8, 'title': 'Course Quiz', 'duration': 5, 'type': 'quiz'},
            ],
            'tags': ['basics', 'getting-started', 'beginner-friendly'],
            'instructor': 'TradingBuddy Team',
            'rating': 4.8,
            'ratingsCount': 1250,
            'enrolledCount': 5420,
            'isFeatured': True,
            'isPublished': True,
            'createdAt': firestore.SERVER_TIMESTAMP,
            'updatedAt': firestore.SERVER_TIMESTAMP,
        },
        {
            'courseId': 4,
            'title': 'Smart Money Concepts Fundamentals',
            'description': 'Discover how institutional traders move markets and learn to identify their footprints in price action.',
            'category': 'smc',
            'level': 'intermediate',
            'thumbnailUrl': 'https://images.unsplash.com/photo-1551288049-bebda4e38f71?w=400&h=250&fit=crop',
            'durationMinutes': 90,
            'lessonsCount': 15,
            'lessons': [
                {'id': 1, 'title': 'What is Smart Money?', 'duration': 6, 'type': 'video'},
                {'id': 2, 'title': 'Market Structure Basics', 'duration': 8, 'type': 'video'},
                {'id': 3, 'title': 'Order Blocks Explained', 'duration': 10, 'type': 'video'},
                {'id': 4, 'title': 'Finding Order Blocks', 'duration': 8, 'type': 'interactive'},
                {'id': 5, 'title': 'Break of Structure (BOS)', 'duration': 7, 'type': 'video'},
                {'id': 6, 'title': 'Change of Character (CHoCH)', 'duration': 7, 'type': 'video'},
                {'id': 7, 'title': 'Fair Value Gaps', 'duration': 8, 'type': 'video'},
                {'id': 8, 'title': 'Liquidity Concepts', 'duration': 9, 'type': 'video'},
                {'id': 9, 'title': 'Stop Hunts', 'duration': 6, 'type': 'video'},
                {'id': 10, 'title': 'Institutional Candles', 'duration': 5, 'type': 'video'},
                {'id': 11, 'title': 'SMC Trading Strategy', 'duration': 10, 'type': 'video'},
                {'id': 12, 'title': 'Practice: Finding Setups', 'duration': 10, 'type': 'interactive'},
                {'id': 13, 'title': 'Risk Management for SMC', 'duration': 6, 'type': 'video'},
                {'id': 14, 'title': 'Common Mistakes', 'duration': 5, 'type': 'text'},
                {'id': 15, 'title': 'Final Assessment', 'duration': 10, 'type': 'quiz'},
            ],
            'tags': ['smc', 'institutional', 'order-blocks', 'market-structure'],
            'instructor': 'TradingBuddy Team',
            'rating': 4.9,
            'ratingsCount': 890,
            'enrolledCount': 3210,
            'isFeatured': True,
            'isPublished': True,
            'createdAt': firestore.SERVER_TIMESTAMP,
            'updatedAt': firestore.SERVER_TIMESTAMP,
        },
        {
            'courseId': 15,
            'title': 'Risk Management Fundamentals',
            'description': 'The most important skill in trading - learn to protect your capital and trade sustainably.',
            'category': 'risk-management',
            'level': 'beginner',
            'thumbnailUrl': 'https://images.unsplash.com/photo-1554224155-6726b3ff858f?w=400&h=250&fit=crop',
            'durationMinutes': 60,
            'lessonsCount': 10,
            'lessons': [
                {'id': 1, 'title': 'Why Risk Management Matters', 'duration': 5, 'type': 'video'},
                {'id': 2, 'title': 'The 1% Rule', 'duration': 6, 'type': 'video'},
                {'id': 3, 'title': 'Position Sizing Basics', 'duration': 7, 'type': 'video'},
                {'id': 4, 'title': 'Stop Loss Placement', 'duration': 8, 'type': 'video'},
                {'id': 5, 'title': 'Risk/Reward Ratio', 'duration': 6, 'type': 'video'},
                {'id': 6, 'title': 'Calculator Practice', 'duration': 8, 'type': 'interactive'},
                {'id': 7, 'title': 'Emotional Risk', 'duration': 5, 'type': 'video'},
                {'id': 8, 'title': 'Drawdown Management', 'duration': 6, 'type': 'video'},
                {'id': 9, 'title': 'Building a Risk Plan', 'duration': 5, 'type': 'text'},
                {'id': 10, 'title': 'Final Quiz', 'duration': 4, 'type': 'quiz'},
            ],
            'tags': ['risk-management', 'position-sizing', 'capital-protection'],
            'instructor': 'TradingBuddy Team',
            'rating': 4.95,
            'ratingsCount': 2100,
            'enrolledCount': 8900,
            'isFeatured': True,
            'isPublished': True,
            'createdAt': firestore.SERVER_TIMESTAMP,
            'updatedAt': firestore.SERVER_TIMESTAMP,
        },
    ]
    
    for course in courses:
        courses_ref.document(str(course['courseId'])).set(course)
        print(f"✅ Created course: courses/{course['courseId']}")


def main():
    """Main setup function"""
    print("\n" + "=" * 60)
    print("🔥 TradingBuddy Firebase Schema Setup")
    print("=" * 60 + "\n")
    
    # Initialize Firebase
    db = initialize_firebase()
    if not db:
        return
    
    # Sample user ID (you can change this)
    user_id = "sample_user_123"
    
    print(f"\n📦 Creating schema for user: {user_id}\n")
    
    # Create all collections
    create_sample_user(db, user_id)
    create_user_settings(db, user_id)
    create_user_sessions(db, user_id)
    create_user_billing(db, user_id)
    create_user_payment_methods(db, user_id)
    create_user_trades(db, user_id)
    create_user_journal_stats(db, user_id)
    create_user_learning_progress(db, user_id)
    create_user_course_progress(db, user_id)
    create_user_saved_analyses(db, user_id)
    create_user_watchlist(db, user_id)
    
    print("\n📚 Creating global courses collection\n")
    create_courses_collection(db)
    
    print("\n" + "=" * 60)
    print("✅ Schema setup complete!")
    print("=" * 60)
    print("\n📝 Next steps:")
    print("   1. Go to Firebase Console > Firestore Database")
    print("   2. Verify all collections were created")
    print("   3. Set up Security Rules (see prompt for rules)")
    print("   4. Create composite indexes as needed")
    print("\n")


if __name__ == "__main__":
    main()
