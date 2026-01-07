"""
Seed Firestore with Learning Hub Courses, Lessons, Quizzes, and Learning Paths
This script populates the database with all course content following the new schema.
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
# COURSES COLLECTION (Updated Schema)
# ═══════════════════════════════════════════════════════════════════════════════
courses = [
    # Fundamentals - Beginner
    {
        "id": "1",
        "slug": "introduction-to-trading",
        "title": "Introduction to Trading",
        "description": "Learn the basics of financial markets, how trading works, and essential terminology every trader should know.",
        "category": "fundamentals",
        "level": "beginner",
        "duration": 45,
        "lessonCount": 8,
        "image": "https://images.unsplash.com/photo-1611974789855-9c2a0a7236a3?w=400&h=250&fit=crop",
        "featured": True,
        "isPublished": True,
        "sortOrder": 1,
        "objectives": [
            "Understand what trading is and how markets work",
            "Learn different market types (forex, stocks, crypto)",
            "Master essential trading terminology",
            "Understand the role of brokers and exchanges"
        ],
        "prerequisites": [],
        "createdAt": firestore.SERVER_TIMESTAMP
    },
    {
        "id": "2",
        "slug": "candlestick-charts",
        "title": "Understanding Candlestick Charts",
        "description": "Master the art of reading candlestick patterns and understand what they reveal about market sentiment.",
        "category": "fundamentals",
        "level": "beginner",
        "duration": 60,
        "lessonCount": 12,
        "image": "https://images.unsplash.com/photo-1642790106117-e829e14a795f?w=400&h=250&fit=crop",
        "featured": True,
        "isPublished": True,
        "sortOrder": 2,
        "objectives": [
            "Read and interpret candlestick anatomy",
            "Identify key reversal patterns",
            "Recognize continuation patterns",
            "Apply patterns in real market conditions"
        ],
        "prerequisites": ["1"],
        "createdAt": firestore.SERVER_TIMESTAMP
    },
    {
        "id": "3",
        "slug": "market-structure-basics",
        "title": "Market Structure Basics",
        "description": "Understand how markets move, identify trends, ranges, and learn to read price action effectively.",
        "category": "fundamentals",
        "level": "beginner",
        "duration": 55,
        "lessonCount": 10,
        "image": "https://images.unsplash.com/photo-1590283603385-17ffb3a7f29f?w=400&h=250&fit=crop",
        "featured": False,
        "isPublished": True,
        "sortOrder": 3,
        "objectives": [
            "Identify uptrends, downtrends, and ranges",
            "Understand swing highs and swing lows",
            "Learn to mark key levels of support and resistance",
            "Recognize trend continuation vs reversal"
        ],
        "prerequisites": ["1", "2"],
        "createdAt": firestore.SERVER_TIMESTAMP
    },
    # Smart Money Concepts
    {
        "id": "4",
        "slug": "smc-fundamentals",
        "title": "Smart Money Concepts Fundamentals",
        "description": "Discover how institutional traders move markets and learn to identify their footprints in price action.",
        "category": "smc",
        "level": "intermediate",
        "duration": 90,
        "lessonCount": 15,
        "image": "https://images.unsplash.com/photo-1551288049-bebda4e38f71?w=400&h=250&fit=crop",
        "featured": True,
        "isPublished": True,
        "sortOrder": 4,
        "objectives": [
            "Understand institutional trading behavior",
            "Identify smart money footprints in charts",
            "Learn the basics of liquidity and manipulation",
            "Recognize accumulation and distribution phases"
        ],
        "prerequisites": ["3"],
        "createdAt": firestore.SERVER_TIMESTAMP
    },
    {
        "id": "5",
        "slug": "order-blocks",
        "title": "Order Blocks & Breaker Blocks",
        "description": "Learn to identify and trade order blocks - key institutional supply and demand zones.",
        "category": "smc",
        "level": "intermediate",
        "duration": 75,
        "lessonCount": 12,
        "image": "https://images.unsplash.com/photo-1460925895917-afdab827c52f?w=400&h=250&fit=crop",
        "featured": False,
        "isPublished": True,
        "sortOrder": 5,
        "objectives": [
            "Identify bullish and bearish order blocks",
            "Understand breaker block formation",
            "Learn to refine order block entries",
            "Trade order block setups with proper risk management"
        ],
        "prerequisites": ["4"],
        "createdAt": firestore.SERVER_TIMESTAMP
    },
    {
        "id": "6",
        "slug": "fair-value-gaps",
        "title": "Fair Value Gaps (FVG) Trading",
        "description": "Master the concept of imbalance in price and learn to trade fair value gaps effectively.",
        "category": "smc",
        "level": "intermediate",
        "duration": 60,
        "lessonCount": 10,
        "image": "https://images.unsplash.com/photo-1535320903710-d993d3d77d29?w=400&h=250&fit=crop",
        "featured": False,
        "isPublished": True,
        "sortOrder": 6,
        "objectives": [
            "Understand what creates fair value gaps",
            "Identify FVGs on multiple timeframes",
            "Learn FVG fill probability",
            "Trade FVG setups effectively"
        ],
        "prerequisites": ["4"],
        "createdAt": firestore.SERVER_TIMESTAMP
    },
    {
        "id": "7",
        "slug": "choch-bos",
        "title": "Change of Character (CHoCH) & BOS",
        "description": "Understand market structure shifts and learn to identify trend changes before they happen.",
        "category": "smc",
        "level": "advanced",
        "duration": 80,
        "lessonCount": 14,
        "image": "https://images.unsplash.com/photo-1504868584819-f8e8b4b6d7e3?w=400&h=250&fit=crop",
        "featured": False,
        "isPublished": True,
        "sortOrder": 7,
        "objectives": [
            "Differentiate between CHoCH and BOS",
            "Identify trend reversals early",
            "Understand internal vs external structure",
            "Combine structure breaks with entry models"
        ],
        "prerequisites": ["4", "5"],
        "createdAt": firestore.SERVER_TIMESTAMP
    },
    # Supply & Demand
    {
        "id": "8",
        "slug": "supply-demand-essentials",
        "title": "Supply & Demand Zones Essentials",
        "description": "Learn to identify high-probability supply and demand zones where institutions accumulate and distribute.",
        "category": "supply-demand",
        "level": "beginner",
        "duration": 70,
        "lessonCount": 11,
        "image": "https://images.unsplash.com/photo-1526304640581-d334cdbbf45e?w=400&h=250&fit=crop",
        "featured": False,
        "isPublished": True,
        "sortOrder": 8,
        "objectives": [
            "Understand supply and demand economics",
            "Draw valid supply and demand zones",
            "Identify zone strength characteristics",
            "Learn basic zone trading rules"
        ],
        "prerequisites": ["3"],
        "createdAt": firestore.SERVER_TIMESTAMP
    },
    {
        "id": "9",
        "slug": "zone-refinement",
        "title": "Zone Refinement Techniques",
        "description": "Advanced techniques for refining supply and demand zones to improve entry precision.",
        "category": "supply-demand",
        "level": "intermediate",
        "duration": 65,
        "lessonCount": 10,
        "image": "https://images.unsplash.com/photo-1559526324-4b87b5e36e44?w=400&h=250&fit=crop",
        "featured": False,
        "isPublished": True,
        "sortOrder": 9,
        "objectives": [
            "Refine zones to smaller timeframes",
            "Identify the origin candle",
            "Use nested zones for better entries",
            "Combine zones with other concepts"
        ],
        "prerequisites": ["8"],
        "createdAt": firestore.SERVER_TIMESTAMP
    },
    {
        "id": "10",
        "slug": "fresh-tested-zones",
        "title": "Trading Fresh vs Tested Zones",
        "description": "Learn the difference between fresh and tested zones and how to trade them with different strategies.",
        "category": "supply-demand",
        "level": "advanced",
        "duration": 55,
        "lessonCount": 9,
        "image": "https://images.unsplash.com/photo-1611162617474-5b21e879e113?w=400&h=250&fit=crop",
        "featured": False,
        "isPublished": True,
        "sortOrder": 10,
        "objectives": [
            "Understand zone freshness concept",
            "Trade fresh zones aggressively",
            "Approach tested zones with caution",
            "Track zone interactions over time"
        ],
        "prerequisites": ["8", "9"],
        "createdAt": firestore.SERVER_TIMESTAMP
    },
    # ICT Concepts
    {
        "id": "11",
        "slug": "ict-introduction",
        "title": "ICT Concepts Introduction",
        "description": "Get started with Inner Circle Trader methodology and understand the core principles.",
        "category": "ict",
        "level": "intermediate",
        "duration": 120,
        "lessonCount": 20,
        "image": "https://images.unsplash.com/photo-1518186285589-2f7649de83e0?w=400&h=250&fit=crop",
        "featured": True,
        "isPublished": True,
        "sortOrder": 11,
        "objectives": [
            "Understand ICT trading philosophy",
            "Learn the core ICT concepts",
            "Recognize market maker models",
            "Apply ICT thinking to charts"
        ],
        "prerequisites": ["3", "4"],
        "createdAt": firestore.SERVER_TIMESTAMP
    },
    {
        "id": "12",
        "slug": "liquidity-concepts",
        "title": "Liquidity Concepts & Stop Hunts",
        "description": "Understand how smart money hunts liquidity and learn to position yourself on the right side.",
        "category": "ict",
        "level": "intermediate",
        "duration": 85,
        "lessonCount": 14,
        "image": "https://images.unsplash.com/photo-1642790595397-7047dc98fa72?w=400&h=250&fit=crop",
        "featured": False,
        "isPublished": True,
        "sortOrder": 12,
        "objectives": [
            "Understand buy-side and sell-side liquidity",
            "Identify liquidity pools on charts",
            "Recognize stop hunt patterns",
            "Trade with smart money, not against it"
        ],
        "prerequisites": ["11"],
        "createdAt": firestore.SERVER_TIMESTAMP
    },
    {
        "id": "13",
        "slug": "optimal-trade-entry",
        "title": "Optimal Trade Entry (OTE)",
        "description": "Master the ICT Optimal Trade Entry technique using Fibonacci and premium/discount arrays.",
        "category": "ict",
        "level": "advanced",
        "duration": 70,
        "lessonCount": 12,
        "image": "https://images.unsplash.com/photo-1563986768609-322da13575f3?w=400&h=250&fit=crop",
        "featured": False,
        "isPublished": True,
        "sortOrder": 13,
        "objectives": [
            "Understand premium and discount pricing",
            "Apply Fibonacci retracement correctly",
            "Identify optimal trade entry zones",
            "Combine OTE with order blocks"
        ],
        "prerequisites": ["11", "12"],
        "createdAt": firestore.SERVER_TIMESTAMP
    },
    {
        "id": "14",
        "slug": "ict-kill-zones",
        "title": "ICT Kill Zones & Session Times",
        "description": "Learn the most volatile trading sessions and when smart money is most active.",
        "category": "ict",
        "level": "intermediate",
        "duration": 50,
        "lessonCount": 8,
        "image": "https://images.unsplash.com/photo-1501167786227-4cba60f6d58f?w=400&h=250&fit=crop",
        "featured": False,
        "isPublished": True,
        "sortOrder": 14,
        "objectives": [
            "Understand trading session times",
            "Identify ICT kill zones",
            "Trade during high-probability windows",
            "Avoid low-volume periods"
        ],
        "prerequisites": ["11"],
        "createdAt": firestore.SERVER_TIMESTAMP
    },
    # Risk Management
    {
        "id": "15",
        "slug": "risk-management-fundamentals",
        "title": "Risk Management Fundamentals",
        "description": "The most important skill in trading - learn to protect your capital and trade sustainably.",
        "category": "risk-management",
        "level": "beginner",
        "duration": 60,
        "lessonCount": 10,
        "image": "https://images.unsplash.com/photo-1554224155-6726b3ff858f?w=400&h=250&fit=crop",
        "featured": True,
        "isPublished": True,
        "sortOrder": 15,
        "objectives": [
            "Understand why risk management is crucial",
            "Calculate risk per trade",
            "Set proper stop losses",
            "Learn the 1% and 2% rules"
        ],
        "prerequisites": [],
        "createdAt": firestore.SERVER_TIMESTAMP
    },
    {
        "id": "16",
        "slug": "position-sizing",
        "title": "Position Sizing Strategies",
        "description": "Learn different position sizing methods and how to calculate appropriate risk per trade.",
        "category": "risk-management",
        "level": "intermediate",
        "duration": 45,
        "lessonCount": 7,
        "image": "https://images.unsplash.com/photo-1579532537598-459ecdaf39cc?w=400&h=250&fit=crop",
        "featured": False,
        "isPublished": True,
        "sortOrder": 16,
        "objectives": [
            "Calculate position size based on risk",
            "Understand fixed fractional sizing",
            "Learn Kelly criterion basics",
            "Adjust sizing based on confidence"
        ],
        "prerequisites": ["15"],
        "createdAt": firestore.SERVER_TIMESTAMP
    },
    {
        "id": "17",
        "slug": "advanced-risk-metrics",
        "title": "Advanced Risk Metrics",
        "description": "Understand drawdown, risk-reward ratios, expectancy, and other key performance metrics.",
        "category": "risk-management",
        "level": "advanced",
        "duration": 55,
        "lessonCount": 9,
        "image": "https://images.unsplash.com/photo-1551288049-bebda4e38f71?w=400&h=250&fit=crop",
        "featured": False,
        "isPublished": True,
        "sortOrder": 17,
        "objectives": [
            "Calculate and track expectancy",
            "Understand maximum drawdown",
            "Analyze risk-reward profiles",
            "Build a trading metrics dashboard"
        ],
        "prerequisites": ["15", "16"],
        "createdAt": firestore.SERVER_TIMESTAMP
    },
    # Trading Psychology
    {
        "id": "18",
        "slug": "trading-psychology-101",
        "title": "Trading Psychology 101",
        "description": "Master your emotions and develop the mental framework needed for consistent trading.",
        "category": "psychology",
        "level": "beginner",
        "duration": 50,
        "lessonCount": 8,
        "image": "https://images.unsplash.com/photo-1507003211169-0a1dd7228f2d?w=400&h=250&fit=crop",
        "featured": False,
        "isPublished": True,
        "sortOrder": 18,
        "objectives": [
            "Understand common trading emotions",
            "Develop emotional awareness",
            "Create a trading mindset",
            "Build mental resilience"
        ],
        "prerequisites": [],
        "createdAt": firestore.SERVER_TIMESTAMP
    },
    {
        "id": "19",
        "slug": "overcoming-fear-greed",
        "title": "Overcoming Fear & Greed",
        "description": "Practical techniques to manage the two most destructive emotions in trading.",
        "category": "psychology",
        "level": "intermediate",
        "duration": 65,
        "lessonCount": 11,
        "image": "https://images.unsplash.com/photo-1494883759339-0b042055a4ee?w=400&h=250&fit=crop",
        "featured": False,
        "isPublished": True,
        "sortOrder": 19,
        "objectives": [
            "Identify fear-based trading decisions",
            "Recognize greed patterns",
            "Implement practical countermeasures",
            "Develop a balanced approach"
        ],
        "prerequisites": ["18"],
        "createdAt": firestore.SERVER_TIMESTAMP
    },
    {
        "id": "20",
        "slug": "trading-routine",
        "title": "Building a Trading Routine",
        "description": "Create sustainable habits and routines that support long-term trading success.",
        "category": "psychology",
        "level": "beginner",
        "duration": 40,
        "lessonCount": 6,
        "image": "https://images.unsplash.com/photo-1434030216411-0b793f4b4173?w=400&h=250&fit=crop",
        "featured": False,
        "isPublished": True,
        "sortOrder": 20,
        "objectives": [
            "Design a pre-market routine",
            "Create a post-market review process",
            "Build consistent daily habits",
            "Maintain work-life balance"
        ],
        "prerequisites": ["18"],
        "createdAt": firestore.SERVER_TIMESTAMP
    }
]

# ═══════════════════════════════════════════════════════════════════════════════
# COURSE LESSONS COLLECTION (NEW SCHEMA WITH PARTS)
# Lessons are now organized into sections > lessons > parts
# Parts can be content or quizzes, allowing multi-part lessons
# ═══════════════════════════════════════════════════════════════════════════════
course_lessons = [
    # ─────────────────────────────────────────────────────────────────────────
    # Course 1: Introduction to Trading
    # ─────────────────────────────────────────────────────────────────────────
    {
        "courseId": "1",
        "totalLessons": 8,
        "totalDuration": 45,
        "sections": [
            {
                "id": "getting-started",
                "title": "Getting Started",
                "order": 1,
                "lessons": [
                    {
                        "id": "what-is-trading",
                        "slug": "what-is-trading",
                        "title": "What is Trading?",
                        "order": 1,
                        "totalDuration": 5,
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
                        "order": 2,
                        "totalDuration": 12,
                        "parts": [
                            {
                                "id": "forex",
                                "slug": "forex",
                                "title": "The Forex Market",
                                "order": 1,
                                "type": "content",
                                "duration": 4,
                                "contentFile": "market-types/01-forex.html"
                            },
                            {
                                "id": "stocks",
                                "slug": "stocks",
                                "title": "Stock Markets",
                                "order": 2,
                                "type": "content",
                                "duration": 4,
                                "contentFile": "market-types/02-stocks.html"
                            },
                            {
                                "id": "crypto",
                                "slug": "crypto",
                                "title": "Cryptocurrency Markets",
                                "order": 3,
                                "type": "content",
                                "duration": 4,
                                "contentFile": "market-types/03-crypto.html"
                            },
                            {
                                "id": "quiz",
                                "slug": "quiz",
                                "title": "Knowledge Check",
                                "order": 4,
                                "type": "quiz",
                                "quizId": "intro-market-types"
                            }
                        ]
                    },
                    {
                        "id": "trading-terminology",
                        "slug": "trading-terminology",
                        "title": "Essential Trading Terminology",
                        "order": 3,
                        "totalDuration": 10,
                        "parts": [
                            {
                                "id": "basic-terms",
                                "slug": "basic-terms",
                                "title": "Basic Trading Terms",
                                "order": 1,
                                "type": "content",
                                "duration": 5,
                                "contentFile": "trading-terminology/01-basic-terms.html"
                            },
                            {
                                "id": "order-types",
                                "slug": "order-types",
                                "title": "Order Types Explained",
                                "order": 2,
                                "type": "content",
                                "duration": 5,
                                "contentFile": "trading-terminology/02-order-types.html"
                            },
                            {
                                "id": "quiz",
                                "slug": "quiz",
                                "title": "Knowledge Check",
                                "order": 3,
                                "type": "quiz",
                                "quizId": "intro-terminology"
                            }
                        ]
                    }
                ]
            },
            {
                "id": "market-participants",
                "title": "Market Participants",
                "order": 2,
                "lessons": [
                    {
                        "id": "retail-vs-institutional",
                        "slug": "retail-vs-institutional",
                        "title": "Retail vs Institutional Traders",
                        "order": 4,
                        "totalDuration": 6,
                        "parts": [
                            {
                                "id": "main",
                                "slug": "main",
                                "title": "Retail vs Institutional Traders",
                                "order": 1,
                                "type": "content",
                                "duration": 6,
                                "contentFile": "retail-vs-institutional/01-main.html"
                            }
                        ]
                    },
                    {
                        "id": "brokers-exchanges",
                        "slug": "brokers-exchanges",
                        "title": "Brokers and Exchanges",
                        "order": 5,
                        "totalDuration": 5,
                        "parts": [
                            {
                                "id": "main",
                                "slug": "main",
                                "title": "Brokers and Exchanges",
                                "order": 1,
                                "type": "content",
                                "duration": 5,
                                "contentFile": "brokers-exchanges/01-main.html"
                            }
                        ]
                    }
                ]
            },
            {
                "id": "getting-started-practical",
                "title": "Getting Started Practically",
                "order": 3,
                "lessons": [
                    {
                        "id": "choosing-broker",
                        "slug": "choosing-broker",
                        "title": "Choosing Your First Broker",
                        "order": 6,
                        "totalDuration": 5,
                        "parts": [
                            {
                                "id": "main",
                                "slug": "main",
                                "title": "Choosing Your First Broker",
                                "order": 1,
                                "type": "content",
                                "duration": 5,
                                "contentFile": "choosing-broker/01-main.html"
                            }
                        ]
                    },
                    {
                        "id": "demo-accounts",
                        "slug": "demo-accounts",
                        "title": "Demo Accounts & Practice",
                        "order": 7,
                        "totalDuration": 5,
                        "parts": [
                            {
                                "id": "main",
                                "slug": "main",
                                "title": "Demo Accounts & Practice",
                                "order": 1,
                                "type": "content",
                                "duration": 5,
                                "contentFile": "demo-accounts/01-main.html"
                            }
                        ]
                    },
                    {
                        "id": "course-summary",
                        "slug": "course-summary",
                        "title": "Course Summary & Next Steps",
                        "order": 8,
                        "totalDuration": 7,
                        "parts": [
                            {
                                "id": "main",
                                "slug": "main",
                                "title": "Course Summary",
                                "order": 1,
                                "type": "content",
                                "duration": 5,
                                "contentFile": "course-summary/01-main.html"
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
    },
    # ─────────────────────────────────────────────────────────────────────────
    # Course 4: SMC Fundamentals (Example of complex multi-part lessons)
    # ─────────────────────────────────────────────────────────────────────────
    {
        "courseId": "4",
        "totalLessons": 15,
        "totalDuration": 90,
        "sections": [
            {
                "id": "foundations",
                "title": "Foundations",
                "order": 1,
                "lessons": [
                    {
                        "id": "what-is-smc",
                        "slug": "what-is-smc",
                        "title": "What is Smart Money?",
                        "order": 1,
                        "totalDuration": 5,
                        "parts": [
                            {
                                "id": "main",
                                "slug": "main",
                                "title": "What is Smart Money?",
                                "order": 1,
                                "type": "content",
                                "duration": 5,
                                "contentFile": "what-is-smc/01-main.html"
                            }
                        ]
                    },
                    {
                        "id": "market-structure",
                        "slug": "market-structure",
                        "title": "Market Structure",
                        "order": 2,
                        "totalDuration": 25,
                        "parts": [
                            {
                                "id": "basics",
                                "slug": "basics",
                                "title": "Understanding Highs & Lows",
                                "order": 1,
                                "type": "content",
                                "duration": 8,
                                "contentFile": "market-structure/01-basics.html"
                            },
                            {
                                "id": "bos",
                                "slug": "bos",
                                "title": "Break of Structure (BOS)",
                                "order": 2,
                                "type": "content",
                                "duration": 10,
                                "contentFile": "market-structure/02-bos.html"
                            },
                            {
                                "id": "choch",
                                "slug": "choch",
                                "title": "Change of Character (CHoCH)",
                                "order": 3,
                                "type": "content",
                                "duration": 7,
                                "contentFile": "market-structure/03-choch.html"
                            },
                            {
                                "id": "quiz",
                                "slug": "quiz",
                                "title": "Knowledge Check",
                                "order": 4,
                                "type": "quiz",
                                "quizId": "smc-market-structure"
                            }
                        ]
                    },
                    {
                        "id": "liquidity",
                        "slug": "liquidity",
                        "title": "Understanding Liquidity",
                        "order": 3,
                        "totalDuration": 20,
                        "parts": [
                            {
                                "id": "what-is-liquidity",
                                "slug": "what-is-liquidity",
                                "title": "What is Liquidity?",
                                "order": 1,
                                "type": "content",
                                "duration": 6,
                                "contentFile": "liquidity/01-what-is-liquidity.html"
                            },
                            {
                                "id": "buy-side",
                                "slug": "buy-side",
                                "title": "Buy-Side Liquidity",
                                "order": 2,
                                "type": "content",
                                "duration": 7,
                                "contentFile": "liquidity/02-buy-side.html"
                            },
                            {
                                "id": "sell-side",
                                "slug": "sell-side",
                                "title": "Sell-Side Liquidity",
                                "order": 3,
                                "type": "content",
                                "duration": 7,
                                "contentFile": "liquidity/03-sell-side.html"
                            },
                            {
                                "id": "quiz",
                                "slug": "quiz",
                                "title": "Knowledge Check",
                                "order": 4,
                                "type": "quiz",
                                "quizId": "smc-liquidity"
                            }
                        ]
                    }
                ]
            },
            {
                "id": "key-concepts",
                "title": "Key SMC Concepts",
                "order": 2,
                "lessons": [
                    {
                        "id": "order-blocks",
                        "slug": "order-blocks",
                        "title": "Order Blocks",
                        "order": 4,
                        "totalDuration": 18,
                        "parts": [
                            {
                                "id": "intro",
                                "slug": "intro",
                                "title": "What are Order Blocks?",
                                "order": 1,
                                "type": "content",
                                "duration": 5,
                                "contentFile": "order-blocks/01-intro.html"
                            },
                            {
                                "id": "bullish-ob",
                                "slug": "bullish-ob",
                                "title": "Bullish Order Blocks",
                                "order": 2,
                                "type": "content",
                                "duration": 6,
                                "contentFile": "order-blocks/02-bullish-ob.html"
                            },
                            {
                                "id": "bearish-ob",
                                "slug": "bearish-ob",
                                "title": "Bearish Order Blocks",
                                "order": 3,
                                "type": "content",
                                "duration": 6,
                                "contentFile": "order-blocks/03-bearish-ob.html"
                            },
                            {
                                "id": "quiz",
                                "slug": "quiz",
                                "title": "Knowledge Check",
                                "order": 4,
                                "type": "quiz",
                                "quizId": "smc-order-blocks"
                            }
                        ]
                    },
                    {
                        "id": "fair-value-gaps",
                        "slug": "fair-value-gaps",
                        "title": "Fair Value Gaps (FVG)",
                        "order": 5,
                        "totalDuration": 15,
                        "parts": [
                            {
                                "id": "intro",
                                "slug": "intro",
                                "title": "What are Fair Value Gaps?",
                                "order": 1,
                                "type": "content",
                                "duration": 5,
                                "contentFile": "fair-value-gaps/01-intro.html"
                            },
                            {
                                "id": "bullish-fvg",
                                "slug": "bullish-fvg",
                                "title": "Bullish FVGs",
                                "order": 2,
                                "type": "content",
                                "duration": 5,
                                "contentFile": "fair-value-gaps/02-bullish-fvg.html"
                            },
                            {
                                "id": "bearish-fvg",
                                "slug": "bearish-fvg",
                                "title": "Bearish FVGs",
                                "order": 3,
                                "type": "content",
                                "duration": 5,
                                "contentFile": "fair-value-gaps/03-bearish-fvg.html"
                            }
                        ]
                    },
                    {
                        "id": "imbalance-trading",
                        "slug": "imbalance-trading",
                        "title": "Trading Imbalances",
                        "order": 6,
                        "totalDuration": 10,
                        "parts": [
                            {
                                "id": "main",
                                "slug": "main",
                                "title": "Trading Imbalances",
                                "order": 1,
                                "type": "content",
                                "duration": 10,
                                "contentFile": "imbalance-trading/01-main.html"
                            }
                        ]
                    }
                ]
            },
            {
                "id": "practical-application",
                "title": "Practical Application",
                "order": 3,
                "lessons": [
                    {
                        "id": "entry-models",
                        "slug": "entry-models",
                        "title": "SMC Entry Models",
                        "order": 7,
                        "totalDuration": 20,
                        "parts": [
                            {
                                "id": "overview",
                                "slug": "overview",
                                "title": "Entry Model Overview",
                                "order": 1,
                                "type": "content",
                                "duration": 5,
                                "contentFile": "entry-models/01-overview.html"
                            },
                            {
                                "id": "ob-entry",
                                "slug": "ob-entry",
                                "title": "Order Block Entry Model",
                                "order": 2,
                                "type": "content",
                                "duration": 8,
                                "contentFile": "entry-models/02-ob-entry.html"
                            },
                            {
                                "id": "fvg-entry",
                                "slug": "fvg-entry",
                                "title": "FVG Entry Model",
                                "order": 3,
                                "type": "content",
                                "duration": 7,
                                "contentFile": "entry-models/03-fvg-entry.html"
                            },
                            {
                                "id": "quiz",
                                "slug": "quiz",
                                "title": "Final Assessment",
                                "order": 4,
                                "type": "quiz",
                                "quizId": "smc-entry-models"
                            }
                        ]
                    }
                ]
            }
        ]
    },
    # ─────────────────────────────────────────────────────────────────────────
    # Course 2: Understanding Candlestick Charts
    # ─────────────────────────────────────────────────────────────────────────
    {
        "courseId": "2",
        "totalLessons": 12,
        "totalDuration": 60,
        "sections": [
            {
                "id": "candlestick-basics",
                "title": "Candlestick Basics",
                "order": 1,
                "lessons": [
                    {
                        "id": "candlestick-anatomy",
                        "slug": "candlestick-anatomy",
                        "title": "Anatomy of a Candlestick",
                        "order": 1,
                        "totalDuration": 8,
                        "parts": [
                            {
                                "id": "structure",
                                "slug": "structure",
                                "title": "Candlestick Structure",
                                "order": 1,
                                "type": "content",
                                "duration": 4,
                                "contentFile": "candlestick-anatomy/01-structure.html"
                            },
                            {
                                "id": "interpretation",
                                "slug": "interpretation",
                                "title": "Reading the Candle",
                                "order": 2,
                                "type": "content",
                                "duration": 4,
                                "contentFile": "candlestick-anatomy/02-interpretation.html"
                            },
                            {
                                "id": "quiz",
                                "slug": "quiz",
                                "title": "Knowledge Check",
                                "order": 3,
                                "type": "quiz",
                                "quizId": "candle-anatomy-quiz"
                            }
                        ]
                    },
                    {
                        "id": "reading-price-action",
                        "slug": "reading-price-action",
                        "title": "Reading Price Action",
                        "order": 2,
                        "totalDuration": 6,
                        "parts": [
                            {
                                "id": "main",
                                "slug": "main",
                                "title": "Reading Price Action",
                                "order": 1,
                                "type": "content",
                                "duration": 6,
                                "contentFile": "reading-price-action/01-main.html"
                            }
                        ]
                    }
                ]
            },
            {
                "id": "reversal-patterns",
                "title": "Reversal Patterns",
                "order": 2,
                "lessons": [
                    {
                        "id": "hammer-hanging-man",
                        "slug": "hammer-hanging-man",
                        "title": "Hammer & Hanging Man",
                        "order": 3,
                        "totalDuration": 8,
                        "parts": [
                            {
                                "id": "hammer",
                                "slug": "hammer",
                                "title": "The Hammer Pattern",
                                "order": 1,
                                "type": "content",
                                "duration": 4,
                                "contentFile": "hammer-hanging-man/01-hammer.html"
                            },
                            {
                                "id": "hanging-man",
                                "slug": "hanging-man",
                                "title": "The Hanging Man Pattern",
                                "order": 2,
                                "type": "content",
                                "duration": 4,
                                "contentFile": "hammer-hanging-man/02-hanging-man.html"
                            }
                        ]
                    },
                    {
                        "id": "engulfing-patterns",
                        "slug": "engulfing-patterns",
                        "title": "Engulfing Patterns",
                        "order": 4,
                        "totalDuration": 10,
                        "parts": [
                            {
                                "id": "bullish-engulfing",
                                "slug": "bullish-engulfing",
                                "title": "Bullish Engulfing",
                                "order": 1,
                                "type": "content",
                                "duration": 4,
                                "contentFile": "engulfing-patterns/01-bullish-engulfing.html"
                            },
                            {
                                "id": "bearish-engulfing",
                                "slug": "bearish-engulfing",
                                "title": "Bearish Engulfing",
                                "order": 2,
                                "type": "content",
                                "duration": 4,
                                "contentFile": "engulfing-patterns/02-bearish-engulfing.html"
                            },
                            {
                                "id": "quiz",
                                "slug": "quiz",
                                "title": "Knowledge Check",
                                "order": 3,
                                "type": "quiz",
                                "quizId": "engulfing-quiz"
                            }
                        ]
                    },
                    {
                        "id": "doji-patterns",
                        "slug": "doji-patterns",
                        "title": "Doji Patterns",
                        "order": 5,
                        "totalDuration": 5,
                        "parts": [
                            {
                                "id": "main",
                                "slug": "main",
                                "title": "Doji Patterns",
                                "order": 1,
                                "type": "content",
                                "duration": 5,
                                "contentFile": "doji-patterns/01-main.html"
                            }
                        ]
                    },
                    {
                        "id": "morning-evening-star",
                        "slug": "morning-evening-star",
                        "title": "Morning & Evening Star",
                        "order": 6,
                        "totalDuration": 8,
                        "parts": [
                            {
                                "id": "morning-star",
                                "slug": "morning-star",
                                "title": "Morning Star Pattern",
                                "order": 1,
                                "type": "content",
                                "duration": 4,
                                "contentFile": "morning-evening-star/01-morning-star.html"
                            },
                            {
                                "id": "evening-star",
                                "slug": "evening-star",
                                "title": "Evening Star Pattern",
                                "order": 2,
                                "type": "content",
                                "duration": 4,
                                "contentFile": "morning-evening-star/02-evening-star.html"
                            }
                        ]
                    }
                ]
            },
            {
                "id": "continuation-patterns",
                "title": "Continuation Patterns",
                "order": 3,
                "lessons": [
                    {
                        "id": "three-methods",
                        "slug": "three-methods",
                        "title": "Rising & Falling Three Methods",
                        "order": 7,
                        "totalDuration": 5,
                        "parts": [
                            {
                                "id": "main",
                                "slug": "main",
                                "title": "Rising & Falling Three Methods",
                                "order": 1,
                                "type": "content",
                                "duration": 5,
                                "contentFile": "three-methods/01-main.html"
                            }
                        ]
                    },
                    {
                        "id": "inside-bars",
                        "slug": "inside-bars",
                        "title": "Inside Bars",
                        "order": 8,
                        "totalDuration": 5,
                        "parts": [
                            {
                                "id": "main",
                                "slug": "main",
                                "title": "Inside Bars",
                                "order": 1,
                                "type": "content",
                                "duration": 5,
                                "contentFile": "inside-bars/01-main.html"
                            }
                        ]
                    }
                ]
            },
            {
                "id": "practical-application",
                "title": "Practical Application",
                "order": 4,
                "lessons": [
                    {
                        "id": "pattern-context",
                        "slug": "pattern-context",
                        "title": "Context Matters",
                        "order": 9,
                        "totalDuration": 5,
                        "parts": [
                            {
                                "id": "main",
                                "slug": "main",
                                "title": "Context Matters",
                                "order": 1,
                                "type": "content",
                                "duration": 5,
                                "contentFile": "pattern-context/01-main.html"
                            }
                        ]
                    },
                    {
                        "id": "combining-patterns",
                        "slug": "combining-patterns",
                        "title": "Combining Patterns with Levels",
                        "order": 10,
                        "totalDuration": 5,
                        "parts": [
                            {
                                "id": "main",
                                "slug": "main",
                                "title": "Combining Patterns with Levels",
                                "order": 1,
                                "type": "content",
                                "duration": 5,
                                "contentFile": "combining-patterns/01-main.html"
                            }
                        ]
                    },
                    {
                        "id": "timeframe-considerations",
                        "slug": "timeframe-considerations",
                        "title": "Timeframe Considerations",
                        "order": 11,
                        "totalDuration": 4,
                        "parts": [
                            {
                                "id": "main",
                                "slug": "main",
                                "title": "Timeframe Considerations",
                                "order": 1,
                                "type": "content",
                                "duration": 4,
                                "contentFile": "timeframe-considerations/01-main.html"
                            }
                        ]
                    },
                    {
                        "id": "candlestick-summary",
                        "slug": "candlestick-summary",
                        "title": "Course Summary",
                        "order": 12,
                        "totalDuration": 7,
                        "parts": [
                            {
                                "id": "main",
                                "slug": "main",
                                "title": "Course Summary",
                                "order": 1,
                                "type": "content",
                                "duration": 5,
                                "contentFile": "candlestick-summary/01-main.html"
                            },
                            {
                                "id": "quiz",
                                "slug": "quiz",
                                "title": "Final Quiz",
                                "order": 2,
                                "type": "quiz",
                                "quizId": "candlestick-final-quiz"
                            }
                        ]
                    }
                ]
            }
        ]
    }
]

# ═══════════════════════════════════════════════════════════════════════════════
# QUIZZES COLLECTION (NEW)
# ═══════════════════════════════════════════════════════════════════════════════
quizzes = [
    {
        "id": "intro-market-types",
        "courseId": "1",
        "lessonId": "market-types",
        "title": "Market Types Quiz",
        "passingScore": 70,
        "questions": [
            {
                "id": "q1",
                "type": "multiple-choice",
                "question": "Which market operates 24 hours a day, 5 days a week?",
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
                "id": "q2",
                "type": "true-false",
                "question": "Cryptocurrency markets close on weekends.",
                "correctAnswer": False,
                "explanation": "Crypto markets operate 24/7, including weekends and holidays."
            },
            {
                "id": "q3",
                "type": "multiple-choice",
                "question": "What is the most liquid market in the world?",
                "options": [
                    {"id": "a", "text": "Stock Market"},
                    {"id": "b", "text": "Bond Market"},
                    {"id": "c", "text": "Forex Market"},
                    {"id": "d", "text": "Crypto Market"}
                ],
                "correctAnswer": "c",
                "explanation": "The forex market is the most liquid market, with over $6 trillion in daily trading volume."
            }
        ]
    },
    {
        "id": "intro-terminology",
        "courseId": "1",
        "lessonId": "trading-terminology",
        "title": "Trading Terminology Quiz",
        "passingScore": 70,
        "questions": [
            {
                "id": "q1",
                "type": "multiple-choice",
                "question": "What is a 'pip' in forex trading?",
                "options": [
                    {"id": "a", "text": "A type of trading order"},
                    {"id": "b", "text": "The smallest price movement"},
                    {"id": "c", "text": "A trading strategy"},
                    {"id": "d", "text": "A chart pattern"}
                ],
                "correctAnswer": "b",
                "explanation": "A pip (percentage in point) is the smallest price movement in forex, typically 0.0001 for most pairs."
            },
            {
                "id": "q2",
                "type": "multiple-choice",
                "question": "What does 'going long' mean?",
                "options": [
                    {"id": "a", "text": "Holding a trade for a long time"},
                    {"id": "b", "text": "Buying with expectation price will rise"},
                    {"id": "c", "text": "Using high leverage"},
                    {"id": "d", "text": "Trading on higher timeframes"}
                ],
                "correctAnswer": "b",
                "explanation": "Going long means buying an asset with the expectation that its price will increase."
            },
            {
                "id": "q3",
                "type": "true-false",
                "question": "A stop-loss order is used to limit potential losses on a trade.",
                "correctAnswer": True,
                "explanation": "A stop-loss automatically closes your position at a predetermined price to limit losses."
            }
        ]
    },
    {
        "id": "intro-final-quiz",
        "courseId": "1",
        "lessonId": "course-summary",
        "title": "Introduction to Trading - Final Quiz",
        "passingScore": 80,
        "questions": [
            {
                "id": "q1",
                "type": "multiple-choice",
                "question": "Who typically has more market-moving power?",
                "options": [
                    {"id": "a", "text": "Retail traders"},
                    {"id": "b", "text": "Institutional traders"},
                    {"id": "c", "text": "Day traders"},
                    {"id": "d", "text": "Swing traders"}
                ],
                "correctAnswer": "b",
                "explanation": "Institutional traders (banks, hedge funds) move significantly larger volumes and have more market impact."
            },
            {
                "id": "q2",
                "type": "true-false",
                "question": "You should always start trading with real money to learn faster.",
                "correctAnswer": False,
                "explanation": "It's recommended to start with a demo account to learn without risking real capital."
            },
            {
                "id": "q3",
                "type": "multiple-choice",
                "question": "What is the role of a broker?",
                "options": [
                    {"id": "a", "text": "To provide trading signals"},
                    {"id": "b", "text": "To facilitate trade execution"},
                    {"id": "c", "text": "To guarantee profits"},
                    {"id": "d", "text": "To manage your money"}
                ],
                "correctAnswer": "b",
                "explanation": "A broker acts as an intermediary to execute your buy and sell orders in the market."
            },
            {
                "id": "q4",
                "type": "multiple-choice",
                "question": "What is 'spread' in trading?",
                "options": [
                    {"id": "a", "text": "The difference between buy and sell price"},
                    {"id": "b", "text": "The daily price range"},
                    {"id": "c", "text": "The commission fee"},
                    {"id": "d", "text": "The leverage ratio"}
                ],
                "correctAnswer": "a",
                "explanation": "The spread is the difference between the bid (sell) and ask (buy) price, representing a cost of trading."
            }
        ]
    },
    {
        "id": "candle-anatomy-quiz",
        "courseId": "2",
        "lessonId": "candlestick-anatomy",
        "title": "Candlestick Anatomy Quiz",
        "passingScore": 70,
        "questions": [
            {
                "id": "q1",
                "type": "multiple-choice",
                "question": "What does a long upper wick typically indicate?",
                "options": [
                    {"id": "a", "text": "Strong buying pressure"},
                    {"id": "b", "text": "Strong selling pressure / rejection"},
                    {"id": "c", "text": "Market indecision"},
                    {"id": "d", "text": "Low volatility"}
                ],
                "correctAnswer": "b",
                "explanation": "A long upper wick shows that price was pushed up but sellers rejected those higher prices."
            },
            {
                "id": "q2",
                "type": "true-false",
                "question": "A green/bullish candle means the close is higher than the open.",
                "correctAnswer": True,
                "explanation": "Bullish candles close higher than they open, indicating buying pressure during that period."
            },
            {
                "id": "q3",
                "type": "multiple-choice",
                "question": "What does the body of a candlestick represent?",
                "options": [
                    {"id": "a", "text": "The high and low of the period"},
                    {"id": "b", "text": "The open and close of the period"},
                    {"id": "c", "text": "The trading volume"},
                    {"id": "d", "text": "The price direction"}
                ],
                "correctAnswer": "b",
                "explanation": "The body shows the range between the opening and closing prices of that period."
            }
        ]
    },
    {
        "id": "engulfing-quiz",
        "courseId": "2",
        "lessonId": "engulfing-patterns",
        "title": "Engulfing Patterns Quiz",
        "passingScore": 70,
        "questions": [
            {
                "id": "q1",
                "type": "multiple-choice",
                "question": "A bullish engulfing pattern requires:",
                "options": [
                    {"id": "a", "text": "The second candle's body engulfs the first"},
                    {"id": "b", "text": "Both candles to be green"},
                    {"id": "c", "text": "A doji candle"},
                    {"id": "d", "text": "Three consecutive candles"}
                ],
                "correctAnswer": "a",
                "explanation": "A bullish engulfing has a green candle whose body completely engulfs the previous red candle's body."
            },
            {
                "id": "q2",
                "type": "true-false",
                "question": "Engulfing patterns are more significant at key support or resistance levels.",
                "correctAnswer": True,
                "explanation": "Context matters - engulfing patterns at key levels have higher probability of leading to reversals."
            }
        ]
    },
    {
        "id": "candlestick-final-quiz",
        "courseId": "2",
        "lessonId": "candlestick-summary",
        "title": "Candlestick Charts - Final Quiz",
        "passingScore": 80,
        "questions": [
            {
                "id": "q1",
                "type": "multiple-choice",
                "question": "A hammer pattern at a support level suggests:",
                "options": [
                    {"id": "a", "text": "Continued selling"},
                    {"id": "b", "text": "Potential bullish reversal"},
                    {"id": "c", "text": "Range-bound market"},
                    {"id": "d", "text": "Trend continuation"}
                ],
                "correctAnswer": "b",
                "explanation": "A hammer at support shows buyers stepped in to reject lower prices, suggesting a potential reversal."
            },
            {
                "id": "q2",
                "type": "true-false",
                "question": "Candlestick patterns on higher timeframes are generally more reliable.",
                "correctAnswer": True,
                "explanation": "Higher timeframes have less noise and patterns are formed with more market participation."
            },
            {
                "id": "q3",
                "type": "multiple-choice",
                "question": "What is the 'morning star' pattern?",
                "options": [
                    {"id": "a", "text": "A single candle reversal pattern"},
                    {"id": "b", "text": "A three-candle bullish reversal pattern"},
                    {"id": "c", "text": "A continuation pattern"},
                    {"id": "d", "text": "A bearish pattern"}
                ],
                "correctAnswer": "b",
                "explanation": "The morning star is a three-candle bullish reversal: bearish candle, small-bodied candle, then bullish candle."
            },
            {
                "id": "q4",
                "type": "multiple-choice",
                "question": "When trading candlestick patterns, you should:",
                "options": [
                    {"id": "a", "text": "Trade every pattern you see"},
                    {"id": "b", "text": "Only trade on 1-minute charts"},
                    {"id": "c", "text": "Consider the pattern's location and context"},
                    {"id": "d", "text": "Ignore other technical analysis"}
                ],
                "correctAnswer": "c",
                "explanation": "Context is crucial - patterns at key levels with confluence have higher probability of success."
            }
        ]
    },
    # ─────────────────────────────────────────────────────────────────────────
    # SMC Fundamentals Quizzes (Course 4)
    # ─────────────────────────────────────────────────────────────────────────
    {
        "id": "smc-market-structure",
        "courseId": "4",
        "lessonId": "market-structure",
        "title": "Market Structure Quiz",
        "passingScore": 70,
        "questions": [
            {
                "id": "q1",
                "type": "multiple-choice",
                "question": "What is a Break of Structure (BOS)?",
                "options": [
                    {"id": "a", "text": "When price breaks a trendline"},
                    {"id": "b", "text": "When price breaks a previous swing high/low in the direction of the trend"},
                    {"id": "c", "text": "When a candlestick pattern forms"},
                    {"id": "d", "text": "When volume increases"}
                ],
                "correctAnswer": "b",
                "explanation": "A BOS occurs when price breaks a previous swing high (in uptrend) or swing low (in downtrend), confirming trend continuation."
            },
            {
                "id": "q2",
                "type": "multiple-choice",
                "question": "What does CHoCH (Change of Character) indicate?",
                "options": [
                    {"id": "a", "text": "Trend continuation"},
                    {"id": "b", "text": "Potential trend reversal"},
                    {"id": "c", "text": "Consolidation"},
                    {"id": "d", "text": "Strong momentum"}
                ],
                "correctAnswer": "b",
                "explanation": "CHoCH signals a potential change in market direction - it's the first break against the current trend structure."
            },
            {
                "id": "q3",
                "type": "true-false",
                "question": "In an uptrend, price should be making higher highs and higher lows.",
                "correctAnswer": True,
                "explanation": "This is the classic definition of an uptrend structure in market analysis."
            },
            {
                "id": "q4",
                "type": "multiple-choice",
                "question": "Which break is more significant for a trend reversal?",
                "options": [
                    {"id": "a", "text": "BOS (Break of Structure)"},
                    {"id": "b", "text": "CHoCH (Change of Character)"},
                    {"id": "c", "text": "Both are equally significant"},
                    {"id": "d", "text": "Neither indicates reversal"}
                ],
                "correctAnswer": "b",
                "explanation": "CHoCH specifically indicates a potential trend reversal, while BOS confirms trend continuation."
            }
        ]
    },
    {
        "id": "smc-liquidity",
        "courseId": "4",
        "lessonId": "liquidity",
        "title": "Liquidity Concepts Quiz",
        "passingScore": 70,
        "questions": [
            {
                "id": "q1",
                "type": "multiple-choice",
                "question": "Where is buy-side liquidity typically found?",
                "options": [
                    {"id": "a", "text": "Below swing lows"},
                    {"id": "b", "text": "Above swing highs"},
                    {"id": "c", "text": "At the open price"},
                    {"id": "d", "text": "At the close price"}
                ],
                "correctAnswer": "b",
                "explanation": "Buy-side liquidity (stop losses from shorts, buy stops) rests above swing highs and equal highs."
            },
            {
                "id": "q2",
                "type": "multiple-choice",
                "question": "What is a 'liquidity sweep' or 'stop hunt'?",
                "options": [
                    {"id": "a", "text": "When price moves in a straight line"},
                    {"id": "b", "text": "When smart money pushes price through key levels to trigger stops"},
                    {"id": "c", "text": "When volume decreases"},
                    {"id": "d", "text": "When the market closes"}
                ],
                "correctAnswer": "b",
                "explanation": "A liquidity sweep is when price is pushed through levels where stops are clustered, allowing institutions to fill large orders."
            },
            {
                "id": "q3",
                "type": "true-false",
                "question": "Equal highs and equal lows are considered liquidity pools.",
                "correctAnswer": True,
                "explanation": "Equal highs/lows are obvious levels where traders place stops, making them attractive targets for liquidity collection."
            }
        ]
    },
    {
        "id": "smc-order-blocks",
        "courseId": "4",
        "lessonId": "order-blocks",
        "title": "Order Blocks Quiz",
        "passingScore": 70,
        "questions": [
            {
                "id": "q1",
                "type": "multiple-choice",
                "question": "What is an Order Block?",
                "options": [
                    {"id": "a", "text": "A random candle on the chart"},
                    {"id": "b", "text": "The last opposing candle before a strong impulsive move"},
                    {"id": "c", "text": "A type of chart pattern"},
                    {"id": "d", "text": "A trading indicator"}
                ],
                "correctAnswer": "b",
                "explanation": "An order block is the last down-candle before an up-move (bullish OB) or last up-candle before a down-move (bearish OB)."
            },
            {
                "id": "q2",
                "type": "multiple-choice",
                "question": "A bullish order block is typically identified as:",
                "options": [
                    {"id": "a", "text": "The last green candle before a move down"},
                    {"id": "b", "text": "The last red candle before a strong move up"},
                    {"id": "c", "text": "Any candle with a long wick"},
                    {"id": "d", "text": "A doji candle"}
                ],
                "correctAnswer": "b",
                "explanation": "A bullish OB is the last bearish (red) candle before price impulsively moves higher - it marks institutional buying."
            },
            {
                "id": "q3",
                "type": "true-false",
                "question": "Order blocks should be used in confluence with market structure.",
                "correctAnswer": True,
                "explanation": "Order blocks are most effective when they align with the overall market structure and trend direction."
            },
            {
                "id": "q4",
                "type": "multiple-choice",
                "question": "When does an order block become 'mitigated'?",
                "options": [
                    {"id": "a", "text": "When price touches the order block once"},
                    {"id": "b", "text": "When price breaks through the order block"},
                    {"id": "c", "text": "After 24 hours"},
                    {"id": "d", "text": "When a new order block forms"}
                ],
                "correctAnswer": "b",
                "explanation": "An OB is mitigated when price returns to it and trades through it, suggesting the orders have been filled."
            }
        ]
    },
    {
        "id": "smc-entry-models",
        "courseId": "4",
        "lessonId": "entry-models",
        "title": "SMC Entry Models - Final Assessment",
        "passingScore": 80,
        "questions": [
            {
                "id": "q1",
                "type": "multiple-choice",
                "question": "Before entering a trade using SMC concepts, you should first:",
                "options": [
                    {"id": "a", "text": "Just find any order block"},
                    {"id": "b", "text": "Determine the higher timeframe trend and bias"},
                    {"id": "c", "text": "Enter immediately on any FVG"},
                    {"id": "d", "text": "Wait for a news event"}
                ],
                "correctAnswer": "b",
                "explanation": "Always establish your directional bias on higher timeframes before looking for entry opportunities on lower timeframes."
            },
            {
                "id": "q2",
                "type": "multiple-choice",
                "question": "What is the ideal sequence for a bullish SMC trade setup?",
                "options": [
                    {"id": "a", "text": "CHoCH → Liquidity sweep → Order block → Entry"},
                    {"id": "b", "text": "Liquidity sweep → CHoCH → Order block entry"},
                    {"id": "c", "text": "Order block → CHoCH → Liquidity sweep"},
                    {"id": "d", "text": "Entry → Order block → CHoCH"}
                ],
                "correctAnswer": "b",
                "explanation": "Smart money typically sweeps liquidity, causes a CHoCH to confirm reversal, then price returns to an OB for entry."
            },
            {
                "id": "q3",
                "type": "true-false",
                "question": "FVGs (Fair Value Gaps) can serve as entry points similar to order blocks.",
                "correctAnswer": True,
                "explanation": "FVGs represent imbalance in price and often get 'filled' - they can be excellent entry zones when aligned with structure."
            },
            {
                "id": "q4",
                "type": "multiple-choice",
                "question": "Where should your stop loss typically be placed in an order block entry?",
                "options": [
                    {"id": "a", "text": "Just below the order block (for longs)"},
                    {"id": "b", "text": "At the entry price"},
                    {"id": "c", "text": "100 pips away"},
                    {"id": "d", "text": "At the previous day's close"}
                ],
                "correctAnswer": "a",
                "explanation": "For long entries, the stop loss goes below the order block low - if price breaks through, the setup is invalidated."
            },
            {
                "id": "q5",
                "type": "multiple-choice",
                "question": "What makes an order block 'refined'?",
                "options": [
                    {"id": "a", "text": "Using it on a higher timeframe"},
                    {"id": "b", "text": "Drilling down to a lower timeframe to find the exact candle"},
                    {"id": "c", "text": "Adding more indicators"},
                    {"id": "d", "text": "Waiting longer to enter"}
                ],
                "correctAnswer": "b",
                "explanation": "Refining means going to lower timeframes to identify a smaller, more precise entry zone within the higher timeframe OB."
            }
        ]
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
    """Clear existing data before reseeding (optional)"""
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
    
    # Sample verification - print first course to check schema
    print("\n📋 Sample course document (Course 1):")
    course_1 = db.collection('courses').document('1').get()
    if course_1.exists:
        data = course_1.to_dict()
        print(f"    - slug: {data.get('slug', 'N/A')}")
        print(f"    - title: {data.get('title', 'N/A')}")
        print(f"    - lessonCount: {data.get('lessonCount', 'N/A')}")
        print(f"    - objectives: {len(data.get('objectives', []))} items")
        print(f"    - prerequisites: {data.get('prerequisites', [])}")

if __name__ == "__main__":
    print("=" * 60)
    print("🎓 TradingBuddy Learning Hub - Database Seeder")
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
    print("✅ All data seeded successfully!")
    print("=" * 60)
    print("\nDatabase Schema Summary:")
    print("  📦 courses          - 20 documents (with slug, lessonCount, objectives, prerequisites)")
    print("  📦 courseLessons    - 3 documents (courses 1, 2 & 4 with multi-part lessons)")
    print("  📦 quizzes          - 10 documents (quizzes for courses 1, 2 & 4)")
    print("  📦 learningPaths    - 4 documents (unchanged)")
    print("\n  📂 NEW PARTS-BASED LESSON STRUCTURE:")
    print("      sections[] > lessons[] > parts[]")
    print("      Each part can be type: 'content' or 'quiz'")
    print("\n  🔗 URL PATTERN:")
    print("      Single-part:  /learn/{courseSlug}/{lessonSlug}")
    print("      Multi-part:   /learn/{courseSlug}/{lessonSlug}/{partSlug}")
    print("\n  👤 users/{userId}/  - User collections (created on user interaction):")
    print("      ├─ learningProgress/progress")
    print("      ├─ courseProgress/{courseId}")
    print("      ├─ quizAttempts/{quizId_attemptNum}")
    print("      ├─ lessonNotes/{lessonId}")
    print("      └─ bookmarks/data")
    print("=" * 60)
