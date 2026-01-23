"""
Firebase Service for cTrader Account Persistence

Handles storing and retrieving cTrader account data in Firebase Firestore.
Uses Firebase Admin SDK with service account credentials.
"""

import os
from datetime import datetime
from typing import Optional, List, Dict, Any

import firebase_admin
from firebase_admin import credentials, firestore
from google.cloud.firestore_v1 import FieldFilter


# =============================================================================
# CONFIGURATION
# =============================================================================

# Path to service account key (relative to this file)
SERVICE_ACCOUNT_PATH = os.path.join(
    os.path.dirname(__file__),
    "..",
    "auth",
    "serviceAccountKey.json"
)

# Development mode user ID (matches frontend config.js)
DEV_USER_ID = "sample_user_123"


# =============================================================================
# FIREBASE INITIALIZATION
# =============================================================================

_db: Optional[firestore.Client] = None
_initialized = False


def get_firestore_client() -> Optional[firestore.Client]:
    """Get or initialize the Firestore client."""
    global _db, _initialized
    
    if _initialized:
        return _db
    
    if not os.path.exists(SERVICE_ACCOUNT_PATH):
        print(f"⚠️ Firebase service account key not found at: {SERVICE_ACCOUNT_PATH}")
        print("   cTrader accounts will not be persisted to Firebase.")
        _initialized = True
        return None
    
    try:
        # Check if already initialized
        try:
            firebase_admin.get_app()
        except ValueError:
            # Not initialized yet, do it now
            cred = credentials.Certificate(SERVICE_ACCOUNT_PATH)
            firebase_admin.initialize_app(cred)
        
        _db = firestore.client()
        _initialized = True
        print("✅ Firebase Admin SDK initialized for cTrader persistence")
        return _db
        
    except Exception as e:
        print(f"❌ Firebase initialization error: {e}")
        _initialized = True
        return None


def is_firebase_available() -> bool:
    """Check if Firebase is available."""
    return get_firestore_client() is not None


# =============================================================================
# CTRADER ACCOUNT OPERATIONS
# =============================================================================

async def save_ctrader_connection(
    user_id: str,
    accounts: List[Dict[str, Any]],
    tokens: Optional[Dict[str, Any]] = None
) -> bool:
    """
    Save cTrader connection data for a user.
    
    Args:
        user_id: Firebase user ID
        accounts: List of cTrader account dictionaries
        tokens: Optional OAuth tokens to store (access_token, refresh_token, expires_at)
    
    Returns:
        True if saved successfully
    """
    db = get_firestore_client()
    if not db:
        print("❌ Firestore client not available")
        return False
    
    try:
        # Reference to user's ctrader document
        ctrader_ref = db.collection("users").document(user_id).collection("integrations").document("ctrader")
        
        # Prepare accounts data
        # Note: SERVER_TIMESTAMP cannot be used inside arrays, use datetime instead
        accounts_data = []
        for acc in accounts:
            accounts_data.append({
                "ctidTraderAccountId": acc.get("ctid_trader_account_id") or acc.get("id"),
                "brokerTitle": acc.get("broker_title") or acc.get("broker") or "Unknown",
                "brokerName": acc.get("broker_name"),
                "isLive": acc.get("is_live", False),
                "depositCurrency": acc.get("deposit_currency") or acc.get("currency") or "USD",
                "linkedAt": datetime.utcnow().isoformat(),  # Use ISO string for array items
            })
        
        # Build document data
        doc_data = {
            "accounts": accounts_data,
            "accountCount": len(accounts_data),
            "lastSyncAt": firestore.SERVER_TIMESTAMP,  # OK at top level
            "isConnected": True,
        }
        
        # Add tokens if provided (consider encrypting these in production)
        if tokens:
            doc_data["tokens"] = {
                "accessToken": tokens.get("access_token"),
                "refreshToken": tokens.get("refresh_token"),
                "expiresAt": tokens.get("expires_at"),
                "tokenType": tokens.get("token_type", "bearer"),
            }
        
        # Save to Firestore
        ctrader_ref.set(doc_data, merge=True)
        
        print(f"✅ Saved {len(accounts_data)} cTrader accounts for user {user_id}")
        return True
        
    except Exception as e:
        import traceback
        print(f"❌ Error saving cTrader connection: {e}")
        traceback.print_exc()
        return False


async def get_ctrader_accounts(user_id: str) -> List[Dict[str, Any]]:
    """
    Get linked cTrader accounts for a user.
    
    Args:
        user_id: Firebase user ID
    
    Returns:
        List of account dictionaries
    """
    db = get_firestore_client()
    if not db:
        return []
    
    try:
        ctrader_ref = db.collection("users").document(user_id).collection("integrations").document("ctrader")
        doc = ctrader_ref.get()
        
        if not doc.exists:
            return []
        
        data = doc.to_dict()
        accounts = data.get("accounts", [])
        
        # Convert Firestore timestamps to ISO strings
        for acc in accounts:
            if acc.get("linkedAt") and hasattr(acc["linkedAt"], "isoformat"):
                acc["linkedAt"] = acc["linkedAt"].isoformat()
        
        return accounts
        
    except Exception as e:
        print(f"❌ Error fetching cTrader accounts: {e}")
        return []


async def get_ctrader_tokens(user_id: str) -> Optional[Dict[str, Any]]:
    """
    Get stored cTrader OAuth tokens for a user.
    
    Args:
        user_id: Firebase user ID
    
    Returns:
        Token dictionary or None
    """
    db = get_firestore_client()
    if not db:
        return None
    
    try:
        ctrader_ref = db.collection("users").document(user_id).collection("integrations").document("ctrader")
        doc = ctrader_ref.get()
        
        if not doc.exists:
            return None
        
        data = doc.to_dict()
        return data.get("tokens")
        
    except Exception as e:
        print(f"❌ Error fetching cTrader tokens: {e}")
        return None


async def get_ctrader_connection_status(user_id: str) -> Dict[str, Any]:
    """
    Get cTrader connection status for a user.
    
    Args:
        user_id: Firebase user ID
    
    Returns:
        Connection status dictionary
    """
    db = get_firestore_client()
    if not db:
        return {"connected": False, "accountCount": 0}
    
    try:
        ctrader_ref = db.collection("users").document(user_id).collection("integrations").document("ctrader")
        doc = ctrader_ref.get()
        
        if not doc.exists:
            return {"connected": False, "accountCount": 0}
        
        data = doc.to_dict()
        return {
            "connected": data.get("isConnected", False),
            "accountCount": data.get("accountCount", 0),
            "lastSyncAt": data.get("lastSyncAt"),
            "hasTokens": "tokens" in data,
        }
        
    except Exception as e:
        print(f"❌ Error fetching connection status: {e}")
        return {"connected": False, "accountCount": 0}


async def delete_ctrader_connection(user_id: str) -> bool:
    """
    Delete cTrader connection data for a user (disconnect).
    
    Args:
        user_id: Firebase user ID
    
    Returns:
        True if deleted successfully
    """
    db = get_firestore_client()
    if not db:
        return False
    
    try:
        ctrader_ref = db.collection("users").document(user_id).collection("integrations").document("ctrader")
        ctrader_ref.delete()
        
        print(f"✅ Deleted cTrader connection for user {user_id}")
        return True
        
    except Exception as e:
        print(f"❌ Error deleting cTrader connection: {e}")
        return False


async def update_account_balance(
    user_id: str,
    account_id: int,
    balance: float,
    equity: float
) -> bool:
    """
    Update balance and equity for a specific account.
    
    Args:
        user_id: Firebase user ID
        account_id: cTrader account ID
        balance: Current balance
        equity: Current equity
    
    Returns:
        True if updated successfully
    """
    db = get_firestore_client()
    if not db:
        return False
    
    try:
        ctrader_ref = db.collection("users").document(user_id).collection("integrations").document("ctrader")
        doc = ctrader_ref.get()
        
        if not doc.exists:
            return False
        
        data = doc.to_dict()
        accounts = data.get("accounts", [])
        
        # Find and update the account
        updated = False
        for acc in accounts:
            if acc.get("ctidTraderAccountId") == account_id:
                acc["balance"] = balance
                acc["equity"] = equity
                acc["lastBalanceUpdate"] = datetime.utcnow()
                updated = True
                break
        
        if updated:
            ctrader_ref.update({"accounts": accounts})
            return True
        
        return False
        
    except Exception as e:
        print(f"❌ Error updating account balance: {e}")
        return False


# =============================================================================
# HELPER - GET CURRENT USER ID
# =============================================================================

def get_current_user_id(request=None) -> str:
    """
    Get the current user ID.
    
    In development mode, returns the dev user ID.
    In production, would extract from request headers/session.
    
    Args:
        request: FastAPI request object (optional)
    
    Returns:
        User ID string
    """
    # TODO: In production, extract user ID from Firebase auth token in request header
    # For now, use dev user ID
    return DEV_USER_ID
