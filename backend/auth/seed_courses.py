"""
Seed Firestore with Learning Hub Courses, Lessons, Quizzes, and Learning Paths
This script populates the database with course content following the new schema.

Course 1: Introduction to Trading
- 5 Sections, 22 Lessons, 5 Quizzes
- Content files at: static/content/lessons/introduction-to-trading/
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
        "slug": "introduction-to-trading",
        "title": "Introduction to Trading",
        "description": "Master the fundamentals of trading cryptocurrency markets. Learn what trading is, how crypto markets work, develop the right mindset, understand risk management, and execute your first trade.",
        "shortDescription": "Complete beginner's guide to crypto trading fundamentals.",
        "category": "fundamentals",
        "level": "beginner",
        "duration": 120,
        "lessonCount": 24,
        "partCount": 24,
        "image": "https://images.unsplash.com/photo-1611974789855-9c2a0a7236a3?w=400&h=250&fit=crop",
        "featured": True,
        "isPublished": True,
        "sortOrder": 1,
        "objectives": [
            "Understand what trading is and the different trading styles",
            "Learn how cryptocurrency and perpetual futures markets work",
            "Develop the right trading mindset and avoid common mistakes",
            "Master risk management, position sizing, and stop losses",
            "Execute your first trade on a crypto exchange"
        ],
        "prerequisites": [],
        "createdAt": firestore.SERVER_TIMESTAMP
    }
]

# ═══════════════════════════════════════════════════════════════════════════════
# COURSE LESSONS COLLECTION
# 5 Sections, 22 Lessons total
# ═══════════════════════════════════════════════════════════════════════════════
course_lessons = [
    {
        "courseId": "1",
        "courseSlug": "introduction-to-trading",
        "totalLessons": 22,
        "totalParts": 22,
        "totalDuration": 120,
        "sections": [
            # ───────────────────────────────────────────────────────────────────
            # SECTION 1: What is Trading (4 lessons)
            # ───────────────────────────────────────────────────────────────────
            {
                "id": "what-is-trading",
                "title": "What is Trading?",
                "description": "Understand the fundamentals of trading and different market types.",
                "order": 1,
                "sectionFile": "sections/1_what-is-trading.html",
                "lessons": [
                    {
                        "id": "1-1-defining-trading",
                        "slug": "1-1-defining-trading",
                        "title": "Defining Trading",
                        "description": "Learn what trading means and how it differs from investing.",
                        "order": 1,
                        "duration": 5,
                        "partCount": 1,
                        "parts": [
                            {
                                "id": "main",
                                "slug": "main",
                                "title": "Defining Trading",
                                "order": 1,
                                "type": "content",
                                "duration": 5,
                                "contentFile": "lessons/chapter_1_what_is_trading/1_1_defining-trading.html"
                            }
                        ]
                    },
                    {
                        "id": "1-2-why-people-trade",
                        "slug": "1-2-why-people-trade",
                        "title": "Why People Trade",
                        "description": "Explore the motivations and goals behind trading.",
                        "order": 2,
                        "duration": 5,
                        "partCount": 1,
                        "parts": [
                            {
                                "id": "main",
                                "slug": "main",
                                "title": "Why People Trade",
                                "order": 1,
                                "type": "content",
                                "duration": 5,
                                "contentFile": "lessons/chapter_1_what_is_trading/1_2_why-people-trade.html"
                            }
                        ]
                    },
                    {
                        "id": "1-3-types-of-markets",
                        "slug": "1-3-types-of-markets",
                        "title": "Types of Markets",
                        "description": "Overview of stocks, forex, commodities, and crypto markets.",
                        "order": 3,
                        "duration": 6,
                        "partCount": 1,
                        "parts": [
                            {
                                "id": "main",
                                "slug": "main",
                                "title": "Types of Markets",
                                "order": 1,
                                "type": "content",
                                "duration": 6,
                                "contentFile": "lessons/chapter_1_what_is_trading/1_3_types-of-markets.html"
                            }
                        ]
                    },
                    {
                        "id": "1-4-trading-styles-timeframes",
                        "slug": "1-4-trading-styles-timeframes",
                        "title": "Trading Styles & Timeframes",
                        "description": "Scalping, day trading, swing trading, and position trading explained.",
                        "order": 4,
                        "duration": 6,
                        "partCount": 1,
                        "parts": [
                            {
                                "id": "main",
                                "slug": "main",
                                "title": "Trading Styles & Timeframes",
                                "order": 1,
                                "type": "content",
                                "duration": 6,
                                "contentFile": "lessons/chapter_1_what_is_trading/1_4_trading-styles-timeframes.html"
                            },
                            {
                                "id": "quiz",
                                "slug": "quiz",
                                "title": "Section 1 Quiz",
                                "order": 2,
                                "type": "quiz",
                                "quizId": "section-1-quiz"
                            }
                        ]
                    }
                ]
            },
            # ───────────────────────────────────────────────────────────────────
            # SECTION 2: Understanding Financial Markets (5 lessons)
            # ───────────────────────────────────────────────────────────────────
            {
                "id": "understanding-financial-markets",
                "title": "Understanding Financial Markets",
                "description": "Deep dive into how financial markets operate and what moves them.",
                "order": 2,
                "sectionFile": "sections/2_understanding-financial-markets.html",
                "lessons": [
                    {
                        "id": "2-1-how-markets-work",
                        "slug": "2-1-how-markets-work",
                        "title": "How Markets Work",
                        "description": "Order books, bid/ask spreads, and market mechanics.",
                        "order": 1,
                        "duration": 6,
                        "partCount": 1,
                        "parts": [
                            {
                                "id": "main",
                                "slug": "main",
                                "title": "How Markets Work",
                                "order": 1,
                                "type": "content",
                                "duration": 6,
                                "contentFile": "lessons/chapter_2_understanding_financial_markets/2_1_how-markets-work.html"
                            }
                        ]
                    },
                    {
                        "id": "2-2-market-participants-structure",
                        "slug": "2-2-market-participants-structure",
                        "title": "Market Participants & Structure",
                        "description": "Understanding retail traders, institutions, and market makers.",
                        "order": 2,
                        "duration": 7,
                        "partCount": 1,
                        "parts": [
                            {
                                "id": "main",
                                "slug": "main",
                                "title": "Market Participants & Structure",
                                "order": 1,
                                "type": "content",
                                "duration": 7,
                                "contentFile": "lessons/chapter_2_understanding_financial_markets/2_2_market-participants-structure.html"
                            }
                        ]
                    },
                    {
                        "id": "2-3-what-moves-markets",
                        "slug": "2-3-what-moves-markets",
                        "title": "What Moves Markets",
                        "description": "Supply, demand, news, and sentiment drivers.",
                        "order": 3,
                        "duration": 6,
                        "partCount": 1,
                        "parts": [
                            {
                                "id": "main",
                                "slug": "main",
                                "title": "What Moves Markets",
                                "order": 1,
                                "type": "content",
                                "duration": 6,
                                "contentFile": "lessons/chapter_2_understanding_financial_markets/2_3_what-moves-markets.html"
                            }
                        ]
                    },
                    {
                        "id": "2-4-spot-vs-derivatives",
                        "slug": "2-4-spot-vs-derivatives",
                        "title": "Spot vs Derivatives",
                        "description": "Understanding spot markets, futures, and options.",
                        "order": 4,
                        "duration": 7,
                        "partCount": 1,
                        "parts": [
                            {
                                "id": "main",
                                "slug": "main",
                                "title": "Spot vs Derivatives",
                                "order": 1,
                                "type": "content",
                                "duration": 7,
                                "contentFile": "lessons/chapter_2_understanding_financial_markets/2_4_spot-vs-derivatives.html"
                            }
                        ]
                    },
                    {
                        "id": "2-5-leverage-and-margin",
                        "slug": "2-5-leverage-and-margin",
                        "title": "Leverage and Margin",
                        "description": "Understanding leverage, margin, and liquidation.",
                        "order": 5,
                        "duration": 8,
                        "partCount": 1,
                        "parts": [
                            {
                                "id": "main",
                                "slug": "main",
                                "title": "Leverage and Margin",
                                "order": 1,
                                "type": "content",
                                "duration": 8,
                                "contentFile": "lessons/chapter_2_understanding_financial_markets/2_5_leverage-and-margin.html"
                            },
                            {
                                "id": "quiz",
                                "slug": "quiz",
                                "title": "Section 2 Quiz",
                                "order": 2,
                                "type": "quiz",
                                "quizId": "section-2-quiz"
                            }
                        ]
                    }
                ]
            },
            # ───────────────────────────────────────────────────────────────────
            # SECTION 3: The Trading Mindset (5 lessons)
            # ───────────────────────────────────────────────────────────────────
            {
                "id": "the-trading-mindset",
                "title": "The Trading Mindset",
                "description": "Develop the psychology and habits of successful traders.",
                "order": 3,
                "sectionFile": "sections/3_the-trading-mindset.html",
                "lessons": [
                    {
                        "id": "3-1-psychology-of-trading",
                        "slug": "3-1-psychology-of-trading",
                        "title": "Psychology of Trading",
                        "description": "Understanding the mental game of trading.",
                        "order": 1,
                        "duration": 6,
                        "partCount": 1,
                        "parts": [
                            {
                                "id": "main",
                                "slug": "main",
                                "title": "Psychology of Trading",
                                "order": 1,
                                "type": "content",
                                "duration": 6,
                                "contentFile": "lessons/chapter_3_the_trading_mindset/3_1_psychology-of-trading.html"
                            }
                        ]
                    },
                    {
                        "id": "3-2-emotional-discipline",
                        "slug": "3-2-emotional-discipline",
                        "title": "Emotional Discipline",
                        "description": "Mastering fear, greed, and everything in between.",
                        "order": 2,
                        "duration": 7,
                        "partCount": 1,
                        "parts": [
                            {
                                "id": "main",
                                "slug": "main",
                                "title": "Emotional Discipline",
                                "order": 1,
                                "type": "content",
                                "duration": 7,
                                "contentFile": "lessons/chapter_3_the_trading_mindset/3_2_emotional-discipline.html"
                            }
                        ]
                    },
                    {
                        "id": "3-3-developing-patience-and-discipline",
                        "slug": "3-3-developing-patience-and-discipline",
                        "title": "Developing Patience and Discipline",
                        "description": "The two traits that separate winners from losers.",
                        "order": 3,
                        "duration": 6,
                        "partCount": 1,
                        "parts": [
                            {
                                "id": "main",
                                "slug": "main",
                                "title": "Developing Patience and Discipline",
                                "order": 1,
                                "type": "content",
                                "duration": 6,
                                "contentFile": "lessons/chapter_3_the_trading_mindset/3_3_developing-patience-and-discipline.html"
                            }
                        ]
                    },
                    {
                        "id": "3-4-building-a-trading-routine",
                        "slug": "3-4-building-a-trading-routine",
                        "title": "Building a Trading Routine",
                        "description": "Creating structure and consistency in your trading day.",
                        "order": 4,
                        "duration": 5,
                        "partCount": 1,
                        "parts": [
                            {
                                "id": "main",
                                "slug": "main",
                                "title": "Building a Trading Routine",
                                "order": 1,
                                "type": "content",
                                "duration": 5,
                                "contentFile": "lessons/chapter_3_the_trading_mindset/3_4_building-a-trading-routine.html"
                            }
                        ]
                    },
                    {
                        "id": "3-5-handling-losses-and-setbacks",
                        "slug": "3-5-handling-losses-and-setbacks",
                        "title": "Handling Losses and Setbacks",
                        "description": "Developing resilience and learning from losing trades.",
                        "order": 5,
                        "duration": 6,
                        "partCount": 1,
                        "parts": [
                            {
                                "id": "main",
                                "slug": "main",
                                "title": "Handling Losses and Setbacks",
                                "order": 1,
                                "type": "content",
                                "duration": 6,
                                "contentFile": "lessons/chapter_3_the_trading_mindset/3_5_handling-losses-and-setbacks.html"
                            },
                            {
                                "id": "quiz",
                                "slug": "quiz",
                                "title": "Section 3 Quiz",
                                "order": 2,
                                "type": "quiz",
                                "quizId": "section-3-quiz"
                            }
                        ]
                    }
                ]
            },
            # ───────────────────────────────────────────────────────────────────
            # SECTION 4: Risk Management Fundamentals (5 lessons)
            # ───────────────────────────────────────────────────────────────────
            {
                "id": "risk-management-fundamentals",
                "title": "Risk Management Fundamentals",
                "description": "Protect your capital with proven risk management techniques.",
                "order": 4,
                "sectionFile": "sections/4_risk-management-fundamentals.html",
                "lessons": [
                    {
                        "id": "4-1-why-risk-management-matters",
                        "slug": "4-1-why-risk-management-matters",
                        "title": "Why Risk Management Matters",
                        "description": "The math of losing and why capital preservation is key.",
                        "order": 1,
                        "duration": 5,
                        "partCount": 1,
                        "parts": [
                            {
                                "id": "main",
                                "slug": "main",
                                "title": "Why Risk Management Matters",
                                "order": 1,
                                "type": "content",
                                "duration": 5,
                                "contentFile": "lessons/chapter_4_risk_management_fundamentals/4_1_why-risk-management-matters.html"
                            }
                        ]
                    },
                    {
                        "id": "4-2-position-sizing",
                        "slug": "4-2-position-sizing",
                        "title": "Position Sizing",
                        "description": "How to calculate the right position size for each trade.",
                        "order": 2,
                        "duration": 7,
                        "partCount": 1,
                        "parts": [
                            {
                                "id": "main",
                                "slug": "main",
                                "title": "Position Sizing",
                                "order": 1,
                                "type": "content",
                                "duration": 7,
                                "contentFile": "lessons/chapter_4_risk_management_fundamentals/4_2_position-sizing.html"
                            }
                        ]
                    },
                    {
                        "id": "4-3-stop-losses",
                        "slug": "4-3-stop-losses",
                        "title": "Stop Losses",
                        "description": "Setting and managing stop-loss orders effectively.",
                        "order": 3,
                        "duration": 6,
                        "partCount": 1,
                        "parts": [
                            {
                                "id": "main",
                                "slug": "main",
                                "title": "Stop Losses",
                                "order": 1,
                                "type": "content",
                                "duration": 6,
                                "contentFile": "lessons/chapter_4_risk_management_fundamentals/4_3_stop-losses.html"
                            }
                        ]
                    },
                    {
                        "id": "4-4-risk-reward-ratios",
                        "slug": "4-4-risk-reward-ratios",
                        "title": "Risk/Reward Ratios",
                        "description": "Evaluating trades with risk-to-reward analysis.",
                        "order": 4,
                        "duration": 6,
                        "partCount": 1,
                        "parts": [
                            {
                                "id": "main",
                                "slug": "main",
                                "title": "Risk/Reward Ratios",
                                "order": 1,
                                "type": "content",
                                "duration": 6,
                                "contentFile": "lessons/chapter_4_risk_management_fundamentals/4_4_risk-reward-ratios.html"
                            }
                        ]
                    },
                    {
                        "id": "4-5-portfolio-management",
                        "slug": "4-5-portfolio-management",
                        "title": "Portfolio Management",
                        "description": "Managing multiple positions and overall exposure.",
                        "order": 5,
                        "duration": 5,
                        "partCount": 1,
                        "parts": [
                            {
                                "id": "main",
                                "slug": "main",
                                "title": "Portfolio Management",
                                "order": 1,
                                "type": "content",
                                "duration": 5,
                                "contentFile": "lessons/chapter_4_risk_management_fundamentals/4_5_portfolio-management.html"
                            },
                            {
                                "id": "quiz",
                                "slug": "quiz",
                                "title": "Section 4 Quiz",
                                "order": 2,
                                "type": "quiz",
                                "quizId": "section-4-quiz"
                            }
                        ]
                    }
                ]
            },
            # ───────────────────────────────────────────────────────────────────
            # SECTION 5: Getting Started with Trading (5 lessons)
            # ───────────────────────────────────────────────────────────────────
            {
                "id": "getting-started-with-trading",
                "title": "Getting Started with Trading",
                "description": "Set up your trading environment and make your first trade.",
                "order": 5,
                "sectionFile": "sections/5_getting-started-with-trading.html",
                "lessons": [
                    {
                        "id": "5-1-choosing-trading-platform",
                        "slug": "5-1-choosing-trading-platform",
                        "title": "Choosing a Trading Platform",
                        "description": "Comparing exchanges and what to look for.",
                        "order": 1,
                        "duration": 6,
                        "partCount": 1,
                        "parts": [
                            {
                                "id": "main",
                                "slug": "main",
                                "title": "Choosing a Trading Platform",
                                "order": 1,
                                "type": "content",
                                "duration": 6,
                                "contentFile": "lessons/chapter_5_getting_started_with_trading/5_1_choosing-trading-platform.html"
                            }
                        ]
                    },
                    {
                        "id": "5-2-platform-navigation",
                        "slug": "5-2-platform-navigation",
                        "title": "Platform Navigation",
                        "description": "Getting familiar with exchange interfaces.",
                        "order": 2,
                        "duration": 7,
                        "partCount": 1,
                        "parts": [
                            {
                                "id": "main",
                                "slug": "main",
                                "title": "Platform Navigation",
                                "order": 1,
                                "type": "content",
                                "duration": 7,
                                "contentFile": "lessons/chapter_5_getting_started_with_trading/5_2_platform-navigation.html"
                            }
                        ]
                    },
                    {
                        "id": "5-3-first-trade",
                        "slug": "5-3-first-trade",
                        "title": "Your First Trade",
                        "description": "Step-by-step guide to executing your first trade.",
                        "order": 3,
                        "duration": 8,
                        "partCount": 1,
                        "parts": [
                            {
                                "id": "main",
                                "slug": "main",
                                "title": "Your First Trade",
                                "order": 1,
                                "type": "content",
                                "duration": 8,
                                "contentFile": "lessons/chapter_5_getting_started_with_trading/5_3_first-trade.html"
                            }
                        ]
                    },
                    {
                        "id": "5-4-understanding-trading-costs",
                        "slug": "5-4-understanding-trading-costs",
                        "title": "Understanding Trading Costs",
                        "description": "Fees, spreads, and funding rates explained.",
                        "order": 4,
                        "duration": 5,
                        "partCount": 1,
                        "parts": [
                            {
                                "id": "main",
                                "slug": "main",
                                "title": "Understanding Trading Costs",
                                "order": 1,
                                "type": "content",
                                "duration": 5,
                                "contentFile": "lessons/chapter_5_getting_started_with_trading/5_4_understanding-trading-costs.html"
                            }
                        ]
                    },
                    {
                        "id": "5-5-building-learning-plan",
                        "slug": "5-5-building-learning-plan",
                        "title": "Building Your Learning Plan",
                        "description": "Create a roadmap for continued trading education.",
                        "order": 5,
                        "duration": 5,
                        "partCount": 1,
                        "parts": [
                            {
                                "id": "main",
                                "slug": "main",
                                "title": "Building Your Learning Plan",
                                "order": 1,
                                "type": "content",
                                "duration": 5,
                                "contentFile": "lessons/chapter_5_getting_started_with_trading/5_5_building-learning-plan.html"
                            },
                            {
                                "id": "quiz",
                                "slug": "quiz",
                                "title": "Section 5 Quiz",
                                "order": 2,
                                "type": "quiz",
                                "quizId": "section-5-quiz"
                            }
                        ]
                    }
                ]
            }
        ]
    }
]

# ═══════════════════════════════════════════════════════════════════════════════
# QUIZZES COLLECTION - 5 section quizzes
# ═══════════════════════════════════════════════════════════════════════════════
quizzes = [
    # Section 1 Quiz: What is Trading
    {
        "id": "section-1-quiz",
        "courseId": "1",
        "sectionId": "what-is-trading",
        "title": "Section 1: What is Trading Quiz",
        "description": "Test your understanding of trading fundamentals and market types.",
        "passingScore": 70,
        "timeLimit": None,
        "allowRetakes": True,
        "questions": [
            {
                "id": "q1",
                "type": "multiple-choice",
                "question": "What is the main difference between trading and investing?",
                "points": 1,
                "options": [
                    {"id": "a", "text": "Trading involves physical goods, investing is digital"},
                    {"id": "b", "text": "Trading focuses on short-term profits, investing on long-term growth"},
                    {"id": "c", "text": "Trading requires more money than investing"},
                    {"id": "d", "text": "There is no difference"}
                ],
                "correctAnswer": "b",
                "explanation": "Trading typically focuses on profiting from short-term price movements, while investing aims for long-term capital appreciation."
            },
            {
                "id": "q2",
                "type": "multiple-choice",
                "question": "Which trading style involves holding positions for seconds to minutes?",
                "points": 1,
                "options": [
                    {"id": "a", "text": "Position trading"},
                    {"id": "b", "text": "Swing trading"},
                    {"id": "c", "text": "Scalping"},
                    {"id": "d", "text": "Day trading"}
                ],
                "correctAnswer": "c",
                "explanation": "Scalping is the fastest trading style, with trades lasting seconds to minutes, aiming for small but frequent profits."
            },
            {
                "id": "q3",
                "type": "true-false",
                "question": "The cryptocurrency market operates 24/7, unlike traditional stock markets.",
                "points": 1,
                "correctAnswer": True,
                "explanation": "Crypto markets never close - they operate 24 hours a day, 7 days a week, including holidays."
            }
        ]
    },
    # Section 2 Quiz: Understanding Crypto Markets
    {
        "id": "section-2-quiz",
        "courseId": "1",
        "sectionId": "understanding-crypto-markets",
        "title": "Section 2: Understanding Crypto Markets Quiz",
        "description": "Test your knowledge of crypto market mechanics and trading instruments.",
        "passingScore": 70,
        "timeLimit": None,
        "allowRetakes": True,
        "questions": [
            {
                "id": "q1",
                "type": "multiple-choice",
                "question": "What is the key difference between spot trading and perpetual futures?",
                "points": 1,
                "options": [
                    {"id": "a", "text": "Spot trading uses leverage, futures don't"},
                    {"id": "b", "text": "Perpetual futures allow you to profit from falling prices, spot doesn't easily"},
                    {"id": "c", "text": "Spot trading is only for Bitcoin"},
                    {"id": "d", "text": "Futures are only for professional traders"}
                ],
                "correctAnswer": "b",
                "explanation": "Perpetual futures let you go 'short' to profit when prices fall, while spot trading typically requires you to own the asset to sell it."
            },
            {
                "id": "q2",
                "type": "multiple-choice",
                "question": "What happens when your margin drops below the maintenance level?",
                "points": 1,
                "options": [
                    {"id": "a", "text": "You get a bonus"},
                    {"id": "b", "text": "Your position gets liquidated"},
                    {"id": "c", "text": "Trading fees are waived"},
                    {"id": "d", "text": "Your leverage increases automatically"}
                ],
                "correctAnswer": "b",
                "explanation": "When margin falls below maintenance level, the exchange liquidates your position to prevent further losses."
            },
            {
                "id": "q3",
                "type": "true-false",
                "question": "Using 10x leverage means a 10% price move against you will wipe out 100% of your margin.",
                "points": 1,
                "correctAnswer": True,
                "explanation": "With 10x leverage, your gains and losses are multiplied by 10. A 10% move against you = 100% loss of margin."
            }
        ]
    },
    # Section 3 Quiz: Trading Mindset
    {
        "id": "section-3-quiz",
        "courseId": "1",
        "sectionId": "trading-mindset",
        "title": "Section 3: Trading Mindset Quiz",
        "description": "Test your understanding of trading psychology and discipline.",
        "passingScore": 70,
        "timeLimit": None,
        "allowRetakes": True,
        "questions": [
            {
                "id": "q1",
                "type": "multiple-choice",
                "question": "What is 'revenge trading'?",
                "points": 1,
                "options": [
                    {"id": "a", "text": "Trading to compete against other traders"},
                    {"id": "b", "text": "Making impulsive trades to recover losses quickly"},
                    {"id": "c", "text": "Trading the same asset repeatedly"},
                    {"id": "d", "text": "A successful trading strategy"}
                ],
                "correctAnswer": "b",
                "explanation": "Revenge trading is making impulsive, often larger trades to quickly recover losses - it usually leads to even bigger losses."
            },
            {
                "id": "q2",
                "type": "multiple-choice",
                "question": "What does FOMO stand for in trading?",
                "points": 1,
                "options": [
                    {"id": "a", "text": "First Order Market Only"},
                    {"id": "b", "text": "Fear Of Missing Out"},
                    {"id": "c", "text": "Follow Other Market Operators"},
                    {"id": "d", "text": "Financial Order Management Office"}
                ],
                "correctAnswer": "b",
                "explanation": "FOMO (Fear Of Missing Out) causes traders to enter positions without proper analysis, usually at the worst times."
            },
            {
                "id": "q3",
                "type": "true-false",
                "question": "Keeping a trading journal is considered a good habit for improving performance.",
                "points": 1,
                "correctAnswer": True,
                "explanation": "A trading journal helps you track decisions, learn from mistakes, and identify patterns in your trading behavior."
            }
        ]
    },
    # Section 4 Quiz: Risk Management
    {
        "id": "section-4-quiz",
        "courseId": "1",
        "sectionId": "risk-management",
        "title": "Section 4: Risk Management Quiz",
        "description": "Test your knowledge of risk management principles and techniques.",
        "passingScore": 70,
        "timeLimit": None,
        "allowRetakes": True,
        "questions": [
            {
                "id": "q1",
                "type": "multiple-choice",
                "question": "If you lose 50% of your account, how much do you need to gain to break even?",
                "points": 1,
                "options": [
                    {"id": "a", "text": "50%"},
                    {"id": "b", "text": "75%"},
                    {"id": "c", "text": "100%"},
                    {"id": "d", "text": "150%"}
                ],
                "correctAnswer": "c",
                "explanation": "If you have $100 and lose 50% ($50 left), you need a 100% gain on $50 to get back to $100."
            },
            {
                "id": "q2",
                "type": "multiple-choice",
                "question": "What is a common recommended risk per trade for beginners?",
                "points": 1,
                "options": [
                    {"id": "a", "text": "10-20% of account"},
                    {"id": "b", "text": "1-2% of account"},
                    {"id": "c", "text": "50% of account"},
                    {"id": "d", "text": "As much as possible"}
                ],
                "correctAnswer": "b",
                "explanation": "Risking 1-2% per trade ensures you can survive a losing streak without devastating your account."
            },
            {
                "id": "q3",
                "type": "true-false",
                "question": "A 2:1 risk/reward ratio means you risk $2 to potentially make $1.",
                "points": 1,
                "correctAnswer": False,
                "explanation": "A 2:1 R:R means you potentially make $2 for every $1 risked. The reward comes first in the ratio."
            }
        ]
    },
    # Section 5 Quiz: Getting Started
    {
        "id": "section-5-quiz",
        "courseId": "1",
        "sectionId": "getting-started",
        "title": "Section 5: Getting Started Quiz",
        "description": "Test your knowledge of exchange setup and executing trades.",
        "passingScore": 70,
        "timeLimit": None,
        "allowRetakes": True,
        "questions": [
            {
                "id": "q1",
                "type": "multiple-choice",
                "question": "What is a market order?",
                "points": 1,
                "options": [
                    {"id": "a", "text": "An order that executes at the best available price immediately"},
                    {"id": "b", "text": "An order that waits for a specific price"},
                    {"id": "c", "text": "An order that only works during market hours"},
                    {"id": "d", "text": "An order placed by market makers only"}
                ],
                "correctAnswer": "a",
                "explanation": "Market orders execute immediately at the best available price, ensuring quick entry but with potential slippage."
            },
            {
                "id": "q2",
                "type": "multiple-choice",
                "question": "What is the difference between isolated and cross margin?",
                "points": 1,
                "options": [
                    {"id": "a", "text": "Isolated uses more leverage"},
                    {"id": "b", "text": "Cross margin shares margin across positions, isolated doesn't"},
                    {"id": "c", "text": "There is no difference"},
                    {"id": "d", "text": "Isolated margin is only for spot trading"}
                ],
                "correctAnswer": "b",
                "explanation": "Cross margin shares your entire available balance across positions; isolated margin limits risk to the margin assigned to each position."
            },
            {
                "id": "q3",
                "type": "true-false",
                "question": "It's recommended to practice on a testnet before trading with real money.",
                "points": 1,
                "correctAnswer": True,
                "explanation": "Testnet trading lets you practice without risking real money, helping you learn platform mechanics and test strategies."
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
        "description": "Start from zero and build a solid foundation in crypto trading fundamentals.",
        "icon": "🚀",
        "courses": 1,
        "duration": "2 hours",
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
    print("   Course 1: Introduction to Trading (Full Version)")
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
    print("  📦 courses        - 1 document (introduction-to-trading)")
    print("  📦 courseLessons  - 1 document (22 lessons in 5 sections)")
    print("  📦 quizzes        - 5 documents (1 per section)")
    print("  📦 learningPaths  - 1 document")
    print("\n  📂 COURSE STRUCTURE:")
    print("      Section 1: What is Trading (4 lessons + quiz)")
    print("      Section 2: Understanding Financial Markets (5 lessons + quiz)")
    print("      Section 3: Trading Mindset (5 lessons + quiz)")
    print("      Section 4: Risk Management (5 lessons + quiz)")
    print("      Section 5: Getting Started (5 lessons + quiz)")
    print("\n  🔗 URL PATTERN:")
    print("      /learn/introduction-to-trading/{lesson-slug}")
    print("=" * 60)
