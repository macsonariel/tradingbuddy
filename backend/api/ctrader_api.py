"""
cTrader Open API REST Endpoints

FastAPI router for cTrader integration.
Handles OAuth flow and account data access.
"""

import os
from datetime import datetime, timedelta
from typing import Optional, List
from fastapi import APIRouter, HTTPException, Query, Request
from fastapi.responses import RedirectResponse

from backend.integrations.ctrader_service import (
    get_ctrader_service,
    validate_state,
    has_tokens,
    restore_tokens_from_firebase,
)
from backend.integrations.ctrader_models import (
    CTraderAccount,
    CTraderPosition,
    CTraderDeal,
    CTraderSymbol,
    CTraderConnectionStatus,
    CTraderAuthResponse,
    CTraderCallbackResponse,
    HostType,
)
from backend.integrations.firebase_service import (
    save_ctrader_connection,
    get_ctrader_accounts,
    get_ctrader_tokens,
    get_ctrader_connection_status,
    delete_ctrader_connection,
    get_current_user_id,
    is_firebase_available,
)


router = APIRouter(prefix="/api/ctrader", tags=["cTrader"])


# =============================================================================
# Configuration
# =============================================================================

def get_redirect_uri(request: Request) -> str:
    """Get the OAuth redirect URI based on request."""
    base_url = os.getenv(
        "CTRADER_REDIRECT_URI",
        f"{request.base_url}api/ctrader/callback"
    )
    return base_url.rstrip("/")


# =============================================================================
# Demo Mode (for testing without real cTrader connection)
# =============================================================================

_demo_mode_active = False
_demo_account_id = 99999

def is_demo_mode() -> bool:
    """Check if demo mode is active."""
    return _demo_mode_active

def get_demo_account():
    """Get the mock demo account data."""
    return {
        "ctid_trader_account_id": _demo_account_id,
        "broker_title": "Demo Broker",
        "deposit_currency": "USD",
        "balance": 10250.75,
        "equity": 10485.30,
        "is_live": False,
        "trader_registration_timestamp": 1705000000000,
        "server_name": "Demo Server",
        "leverage": 100,
    }

@router.get("/auth", response_model=CTraderAuthResponse)
async def initiate_auth(
    request: Request,
    host_type: HostType = Query(HostType.DEMO, description="Demo or Live account"),
    scope: str = Query("trading", description="Permission scope (accounts or trading)"),
):
    """
    Initiate OAuth authorization flow.
    
    Returns the authorization URL to redirect the user to cTrader login.
    """
    service = get_ctrader_service()
    service.host_type = host_type
    
    redirect_uri = get_redirect_uri(request)
    auth_url, state = service.get_auth_url(redirect_uri, scope)
    
    return CTraderAuthResponse(auth_url=auth_url, state=state)


@router.get("/auth/redirect")
async def auth_redirect(
    request: Request,
    host_type: HostType = Query(HostType.DEMO, description="Demo or Live account"),
):
    """
    Redirect user to cTrader authorization page.
    
    Use this endpoint to directly redirect the user (opens in browser).
    """
    service = get_ctrader_service()
    service.host_type = host_type
    
    redirect_uri = get_redirect_uri(request)
    auth_url, state = service.get_auth_url(redirect_uri, "trading")
    
    return RedirectResponse(url=auth_url)


@router.get("/callback")
async def oauth_callback(
    request: Request,
    code: str = Query(..., description="Authorization code from cTrader"),
    state: Optional[str] = Query(None, description="State parameter for CSRF protection"),
):
    """
    OAuth callback endpoint.
    
    Exchanges authorization code for access token and fetches accounts.
    Returns a beautiful HTML page with auto-close functionality.
    """
    from fastapi.responses import HTMLResponse
    import json
    
    # Validate state if provided
    if state and not validate_state(state):
        error_html = get_callback_html(success=False, error="Invalid state parameter")
        return HTMLResponse(content=error_html)
    
    service = get_ctrader_service()
    redirect_uri = get_redirect_uri(request)
    
    try:
        # Exchange code for tokens
        tokens = await service.exchange_code_for_token(code, redirect_uri)
        
        # Connect to WebSocket API
        connected = await service.connect()
        if not connected:
            error_html = get_callback_html(success=False, error="Failed to connect to cTrader API")
            return HTMLResponse(content=error_html)
        
        # Fetch accounts
        accounts = await service.get_accounts()
        
        # Convert accounts to serializable format
        accounts_data = [
            {
                "id": acc.ctid_trader_account_id,
                "ctid_trader_account_id": acc.ctid_trader_account_id,
                "broker": acc.broker_title or "Unknown Broker",
                "broker_title": acc.broker_title,
                "broker_name": acc.broker_name,
                "is_live": acc.is_live,
                "currency": acc.deposit_currency or "USD",
                "deposit_currency": acc.deposit_currency,
            }
            for acc in accounts
        ]
        
        # Save to Firebase for persistence
        user_id = get_current_user_id(request)
        tokens_dict = {
            "access_token": tokens.access_token,
            "refresh_token": tokens.refresh_token,
            "expires_at": tokens.expires_at.isoformat() if tokens.expires_at else None,
            "token_type": tokens.token_type,
        }
        await save_ctrader_connection(user_id, accounts_data, tokens_dict)
        
        success_html = get_callback_html(success=True, accounts=accounts_data)
        return HTMLResponse(content=success_html)
        
    except Exception as e:
        error_html = get_callback_html(success=False, error=str(e))
        return HTMLResponse(content=error_html)


def get_callback_html(success: bool, accounts: list = None, error: str = None) -> str:
    """Generate the HTML for the OAuth callback page."""
    import json
    
    accounts_json = json.dumps(accounts or [])
    account_count = len(accounts) if accounts else 0
    
    if success and accounts:
        account_list_html = "".join([
            f'''
            <div class="account-card">
                <div class="account-icon">{"🟢" if acc.get("is_live") else "🟡"}</div>
                <div class="account-details">
                    <div class="account-id">Account #{acc.get("id")}</div>
                    <div class="account-broker">{acc.get("broker")}</div>
                </div>
                <div class="account-type">{"LIVE" if acc.get("is_live") else "DEMO"}</div>
            </div>
            '''
            for acc in accounts
        ])
    else:
        account_list_html = ""
    
    return f'''
    <!DOCTYPE html>
    <html>
    <head>
        <title>{"✓ Connected" if success else "Connection Failed"} - Trading Buddy</title>
        <meta name="viewport" content="width=device-width, initial-scale=1">
        <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet">
        <style>
            * {{
                margin: 0;
                padding: 0;
                box-sizing: border-box;
            }}
            body {{
                font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
                min-height: 100vh;
                display: flex;
                justify-content: center;
                align-items: center;
                background: linear-gradient(135deg, #0f0f1a 0%, #1a1a2e 50%, #16213e 100%);
                color: #e2e8f0;
                padding: 20px;
            }}
            .container {{
                text-align: center;
                max-width: 440px;
                width: 100%;
                animation: fadeIn 0.5s ease-out;
            }}
            @keyframes fadeIn {{
                from {{ opacity: 0; transform: translateY(20px); }}
                to {{ opacity: 1; transform: translateY(0); }}
            }}
            .status-icon {{
                width: 80px;
                height: 80px;
                border-radius: 50%;
                display: flex;
                align-items: center;
                justify-content: center;
                margin: 0 auto 24px;
                font-size: 40px;
                {"background: linear-gradient(135deg, #22c55e, #16a34a); box-shadow: 0 8px 32px rgba(34, 197, 94, 0.3);" if success else "background: linear-gradient(135deg, #ef4444, #dc2626); box-shadow: 0 8px 32px rgba(239, 68, 68, 0.3);"}
            }}
            h1 {{
                font-size: 1.75rem;
                font-weight: 700;
                margin-bottom: 8px;
                {"color: #22c55e;" if success else "color: #ef4444;"}
            }}
            .subtitle {{
                color: #94a3b8;
                font-size: 0.95rem;
                margin-bottom: 24px;
            }}
            .accounts-container {{
                background: rgba(255, 255, 255, 0.05);
                border: 1px solid rgba(255, 255, 255, 0.1);
                border-radius: 16px;
                padding: 16px;
                margin-bottom: 24px;
            }}
            .accounts-title {{
                font-size: 0.75rem;
                font-weight: 600;
                text-transform: uppercase;
                letter-spacing: 1px;
                color: #64748b;
                margin-bottom: 12px;
            }}
            .account-card {{
                display: flex;
                align-items: center;
                gap: 12px;
                padding: 12px;
                background: rgba(255, 255, 255, 0.03);
                border-radius: 10px;
                margin-bottom: 8px;
            }}
            .account-card:last-child {{
                margin-bottom: 0;
            }}
            .account-icon {{
                font-size: 20px;
            }}
            .account-details {{
                flex: 1;
                text-align: left;
            }}
            .account-id {{
                font-weight: 600;
                font-size: 0.9rem;
            }}
            .account-broker {{
                font-size: 0.75rem;
                color: #94a3b8;
            }}
            .account-type {{
                font-size: 0.65rem;
                font-weight: 700;
                padding: 4px 8px;
                border-radius: 4px;
                background: rgba(139, 92, 246, 0.2);
                color: #a78bfa;
            }}
            .error-message {{
                background: rgba(239, 68, 68, 0.1);
                border: 1px solid rgba(239, 68, 68, 0.3);
                border-radius: 10px;
                padding: 16px;
                margin-bottom: 24px;
                color: #fca5a5;
                font-size: 0.9rem;
            }}
            .countdown {{
                font-size: 0.85rem;
                color: #64748b;
                margin-bottom: 16px;
            }}
            .countdown span {{
                color: #8b5cf6;
                font-weight: 600;
            }}
            .buttons {{
                display: flex;
                gap: 12px;
                justify-content: center;
            }}
            .btn {{
                display: inline-flex;
                align-items: center;
                gap: 8px;
                padding: 12px 24px;
                border-radius: 10px;
                font-weight: 600;
                font-size: 0.9rem;
                cursor: pointer;
                border: none;
                transition: all 0.2s ease;
                text-decoration: none;
            }}
            .btn-primary {{
                background: linear-gradient(135deg, #8b5cf6, #6366f1);
                color: white;
                box-shadow: 0 4px 16px rgba(139, 92, 246, 0.3);
            }}
            .btn-primary:hover {{
                transform: translateY(-2px);
                box-shadow: 0 6px 20px rgba(139, 92, 246, 0.4);
            }}
            .btn-secondary {{
                background: rgba(255, 255, 255, 0.1);
                color: #e2e8f0;
                border: 1px solid rgba(255, 255, 255, 0.2);
            }}
            .btn-secondary:hover {{
                background: rgba(255, 255, 255, 0.15);
            }}
            .logo {{
                margin-bottom: 32px;
                opacity: 0.9;
            }}
            .logo svg {{
                width: 48px;
                height: 48px;
            }}
        </style>
    </head>
    <body>
        <div class="container">
            <div class="logo">
                <svg viewBox="0 0 48 48" fill="none" xmlns="http://www.w3.org/2000/svg">
                    <rect width="48" height="48" rx="12" fill="url(#gradient)"/>
                    <path d="M14 28L20 22L26 26L34 18" stroke="white" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"/>
                    <circle cx="34" cy="18" r="3" fill="white"/>
                    <defs>
                        <linearGradient id="gradient" x1="0" y1="0" x2="48" y2="48">
                            <stop offset="0%" stop-color="#8b5cf6"/>
                            <stop offset="100%" stop-color="#6366f1"/>
                        </linearGradient>
                    </defs>
                </svg>
            </div>
            
            <div class="status-icon">
                {"✓" if success else "✗"}
            </div>
            
            <h1>{"Account Linked Successfully!" if success else "Connection Failed"}</h1>
            <p class="subtitle">
                {"Your cTrader account is now connected to Trading Buddy" if success else "There was a problem connecting your account"}
            </p>
            
            {"" if not success else f'''
            <div class="accounts-container">
                <div class="accounts-title">{account_count} Account{"s" if account_count != 1 else ""} Found</div>
                {account_list_html}
            </div>
            '''}
            
            {"" if success else f'''
            <div class="error-message">
                {error or "Unknown error occurred"}
            </div>
            '''}
            
            {"" if not success else '''
            <p class="countdown">
                This window will close in <span id="countdown">5</span> seconds...
            </p>
            '''}
            
            <div class="buttons">
                <a href="/app/html/dashboard/dashboard.html" class="btn btn-primary">
                    {"Open Dashboard" if success else "Back to Dashboard"}
                </a>
                {"" if not success else '''
                <button onclick="window.close()" class="btn btn-secondary">
                    Close Now
                </button>
                '''}
            </div>
        </div>
        
        <script>
            // Post message to parent window if opened as popup
            if (window.opener) {{
                window.opener.postMessage({{
                    type: 'ctrader-auth',
                    success: {"true" if success else "false"},
                    accounts: {accounts_json},
                    error: {"null" if success else f'"{error}"' if error else "null"}
                }}, '*');
            }}
            
            // Auto-close countdown
            {"" if not success else '''
            let seconds = 5;
            const countdownEl = document.getElementById("countdown");
            const interval = setInterval(() => {
                seconds--;
                if (countdownEl) countdownEl.textContent = seconds;
                if (seconds <= 0) {
                    clearInterval(interval);
                    if (window.opener) {
                        window.close();
                    } else {
                        window.location.href = "/app/html/dashboard/dashboard.html";
                    }
                }
            }, 1000);
            '''}
        </script>
    </body>
    </html>
    '''


@router.get("/callback/html")
async def oauth_callback_html(
    request: Request,
    code: str = Query(..., description="Authorization code from cTrader"),
    state: Optional[str] = Query(None, description="State parameter"),
):
    """
    OAuth callback that returns HTML (for popup handling).
    
    This endpoint is used when opening OAuth in a popup window.
    It returns HTML that posts a message to the parent window.
    """
    result = await oauth_callback(request, code, state)
    
    # Return HTML that communicates with parent window
    html = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <title>cTrader Authorization</title>
        <style>
            body {{
                font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
                display: flex;
                justify-content: center;
                align-items: center;
                height: 100vh;
                margin: 0;
                background: linear-gradient(135deg, #1a1f2e 0%, #2d3748 100%);
                color: white;
            }}
            .container {{
                text-align: center;
                padding: 2rem;
            }}
            .success {{ color: #48bb78; }}
            .error {{ color: #fc8181; }}
        </style>
    </head>
    <body>
        <div class="container">
            {"<h2 class='success'>✓ Connected Successfully!</h2>" if result.success else f"<h2 class='error'>✗ Connection Failed</h2><p>{result.error}</p>"}
            <p>{"This window will close automatically..." if result.success else "Please close this window and try again."}</p>
        </div>
        <script>
            if (window.opener) {{
                window.opener.postMessage({{
                    type: 'ctrader-auth',
                    success: {'true' if result.success else 'false'},
                    accounts: {result.accounts if result.success else '[]'},
                    error: {'null' if result.success else f'"{result.error}"'}
                }}, '*');
                if ({'true' if result.success else 'false'}) {{
                    setTimeout(() => window.close(), 2000);
                }}
            }}
        </script>
    </body>
    </html>
    """
    
    from fastapi.responses import HTMLResponse
    return HTMLResponse(content=html)


# =============================================================================
# Connection Status
# =============================================================================

@router.get("/status", response_model=CTraderConnectionStatus)
async def get_status(request: Request):
    """
    Get current cTrader connection status.
    """
    # Return demo status if demo mode is active
    if is_demo_mode():
        return CTraderConnectionStatus(
            connected=True,
            authenticated=True,
            account_count=1,
            host_type="demo",
            demo_mode=True,
        )
    
    service = get_ctrader_service()
    return service.get_status()


@router.get("/accounts/linked")
async def get_linked_accounts(request: Request):
    """
    Get linked cTrader accounts from Firebase.
    
    Returns accounts that were previously linked via OAuth.
    This allows the frontend to populate the account dropdown
    even after page refresh.
    """
    user_id = get_current_user_id(request)
    
    # Get accounts from Firebase
    accounts = await get_ctrader_accounts(user_id)
    
    # Also get connection status
    status = await get_ctrader_connection_status(user_id)
    
    return {
        "success": True,
        "accounts": accounts,
        "connected": status.get("connected", False),
        "hasTokens": status.get("hasTokens", False),
        "lastSyncAt": status.get("lastSyncAt"),
    }


@router.post("/demo/activate")
async def activate_demo_mode():
    """
    Activate demo mode with mock data.
    
    This simulates having a connected cTrader account for testing.
    """
    global _demo_mode_active
    _demo_mode_active = True
    return {
        "success": True,
        "message": "Demo mode activated",
        "account": get_demo_account()
    }


@router.post("/demo/deactivate")
async def deactivate_demo_mode():
    """
    Deactivate demo mode.
    """
    global _demo_mode_active
    _demo_mode_active = False
    return {"success": True, "message": "Demo mode deactivated"}


@router.post("/connect")
async def connect():
    """
    Establish WebSocket connection to cTrader.
    
    Requires that OAuth has been completed first.
    """
    # Demo mode is always "connected"
    if is_demo_mode():
        return {"success": True, "message": "Demo mode - already connected"}
    
    if not has_tokens():
        raise HTTPException(
            status_code=401,
            detail="Not authenticated. Please complete OAuth flow first."
        )
    
    service = get_ctrader_service()
    
    try:
        connected = await service.connect()
        if connected:
            return {"success": True, "message": "Connected to cTrader API"}
        else:
            raise HTTPException(status_code=500, detail="Failed to connect")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/disconnect")
async def disconnect(request: Request):
    """
    Disconnect from cTrader API and clear tokens.
    """
    global _demo_mode_active
    
    # Also deactivate demo mode if active
    if is_demo_mode():
        _demo_mode_active = False
        return {"success": True, "message": "Demo mode deactivated"}
    
    # Clear from Firebase
    user_id = get_current_user_id(request)
    await delete_ctrader_connection(user_id)
    
    service = get_ctrader_service()
    await service.disconnect()
    return {"success": True, "message": "Disconnected from cTrader API"}


# =============================================================================
# Account Endpoints
# =============================================================================

@router.get("/accounts", response_model=List[CTraderAccount])
async def get_accounts():
    """
    Get list of trading accounts linked to the access token.
    """
    # Return demo account if demo mode is active
    if is_demo_mode():
        demo = get_demo_account()
        return [CTraderAccount(**demo)]
    
    service = get_ctrader_service()
    
    if not service._connected:
        if not has_tokens():
            raise HTTPException(status_code=401, detail="Not authenticated")
        await service.connect()
    
    try:
        accounts = await service.get_accounts()
        return accounts
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/accounts/{account_id}", response_model=CTraderAccount)
async def get_account_details(request: Request, account_id: int):
    """
    Get detailed account information including balance and equity.
    """
    service = get_ctrader_service()
    
    if not service._connected:
        # Try to restore tokens from Firebase if not in memory
        user_id = get_current_user_id(request)
        await restore_tokens_from_firebase(user_id)
        
        if not has_tokens():
            raise HTTPException(status_code=401, detail="Not authenticated")
        await service.connect()
    
    try:
        account = await service.get_trader_info(account_id)
        return account
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# =============================================================================
# Position & Order Endpoints
# =============================================================================

@router.get("/accounts/{account_id}/positions", response_model=List[CTraderPosition])
async def get_positions(request: Request, account_id: int):
    """
    Get open positions for an account.
    """
    service = get_ctrader_service()
    
    if not service._connected:
        # Try to restore tokens from Firebase if not in memory
        user_id = get_current_user_id(request)
        await restore_tokens_from_firebase(user_id)
        
        if not has_tokens():
            raise HTTPException(status_code=401, detail="Not authenticated")
        await service.connect()
    
    try:
        result = await service.get_positions_and_orders(account_id)
        return result["positions"]
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# =============================================================================
# Trade History Endpoints
# =============================================================================

@router.get("/accounts/{account_id}/history", response_model=List[CTraderDeal])
async def get_trade_history(
    request: Request,
    account_id: int,
    days: int = Query(30, ge=1, le=365, description="Number of days of history"),
    limit: int = Query(100, ge=1, le=1000, description="Maximum number of deals"),
):
    """
    Get trade history (closed deals) for an account.
    """
    service = get_ctrader_service()
    
    if not service._connected:
        # Try to restore tokens from Firebase if not in memory
        user_id = get_current_user_id(request)
        await restore_tokens_from_firebase(user_id)
        
        if not has_tokens():
            raise HTTPException(status_code=401, detail="Not authenticated")
        await service.connect()
    
    try:
        from_timestamp = datetime.utcnow() - timedelta(days=days)
        deals = await service.get_deal_history(
            account_id,
            from_timestamp=from_timestamp,
            max_rows=limit,
        )
        return deals
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# =============================================================================
# Symbol & Market Data Endpoints
# =============================================================================

@router.get("/accounts/{account_id}/symbols", response_model=List[CTraderSymbol])
async def get_symbols(account_id: int):
    """
    Get available trading symbols for an account.
    """
    service = get_ctrader_service()
    
    if not service._connected:
        if not has_tokens():
            raise HTTPException(status_code=401, detail="Not authenticated")
        await service.connect()
    
    try:
        symbols = await service.get_symbols(account_id)
        return symbols
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/accounts/{account_id}/ohlcv")
async def get_ohlcv(
    account_id: int,
    symbol_id: int = Query(..., description="Symbol ID"),
    period: str = Query("H1", description="Timeframe (M1, M5, M15, M30, H1, H4, D1)"),
    count: int = Query(100, ge=1, le=5000, description="Number of bars"),
):
    """
    Get OHLCV data (trendbars) for a symbol.
    """
    service = get_ctrader_service()
    
    if not service._connected:
        if not has_tokens():
            raise HTTPException(status_code=401, detail="Not authenticated")
        await service.connect()
    
    try:
        trendbars = await service.get_trendbars(
            account_id,
            symbol_id,
            period=period,
            count=count,
        )
        
        # Convert to standard OHLCV format
        ohlcv = [
            {
                "timestamp": bar.timestamp,
                "open": bar.open,
                "high": bar.high,
                "low": bar.low,
                "close": bar.close,
                "volume": bar.volume,
            }
            for bar in trendbars
        ]
        
        return {"symbol_id": symbol_id, "period": period, "data": ohlcv}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
