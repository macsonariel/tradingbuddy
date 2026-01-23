"""
cTrader Open API Service

Asyncio-based service for interacting with cTrader Open API.
Uses websockets and aiohttp for async communication.

This module handles:
- OAuth 2.0 authentication flow
- WebSocket connection to cTrader backend
- Account data fetching
- Position and order management
- Historical trade data
"""

import os
import json
import asyncio
import hashlib
import secrets
from datetime import datetime, timedelta
from typing import Optional, Dict, List, Any, Callable
from urllib.parse import urlencode

import aiohttp
import websockets

from .ctrader_models import (
    CTraderTokens,
    CTraderAccount,
    CTraderPosition,
    CTraderDeal,
    CTraderSymbol,
    CTraderTrendbar,
    CTraderConnectionStatus,
    HostType,
    TradeType,
)


# =============================================================================
# CONSTANTS
# =============================================================================

# cTrader API endpoints
CTRADER_AUTH_URL = "https://id.ctrader.com/my/settings/openapi/grantingaccess/"
CTRADER_TOKEN_URL = "https://openapi.ctrader.com/apps/token"

# WebSocket endpoints
PROTOBUF_DEMO_HOST = "demo.ctraderapi.com"
PROTOBUF_LIVE_HOST = "live.ctraderapi.com"
PROTOBUF_PORT = 5035

# JSON WebSocket endpoints (easier to work with than protobuf)
JSON_DEMO_HOST = "demo.ctraderapi.com"
JSON_LIVE_HOST = "live.ctraderapi.com"
JSON_PORT = 5036  # JSON port

# Message types (from cTrader Open API)
PROTO_OA_APPLICATION_AUTH_REQ = 2100
PROTO_OA_APPLICATION_AUTH_RES = 2101
PROTO_OA_ACCOUNT_AUTH_REQ = 2102
PROTO_OA_ACCOUNT_AUTH_RES = 2103
PROTO_OA_GET_ACCOUNTS_BY_ACCESS_TOKEN_REQ = 2149
PROTO_OA_GET_ACCOUNTS_BY_ACCESS_TOKEN_RES = 2150
PROTO_OA_TRADER_REQ = 2121
PROTO_OA_TRADER_RES = 2122
PROTO_OA_RECONCILE_REQ = 2124
PROTO_OA_RECONCILE_RES = 2125
PROTO_OA_DEAL_LIST_REQ = 2133
PROTO_OA_DEAL_LIST_RES = 2134
PROTO_OA_GET_TRENDBARS_REQ = 2137
PROTO_OA_GET_TRENDBARS_RES = 2138
PROTO_OA_SYMBOLS_LIST_REQ = 2114
PROTO_OA_SYMBOLS_LIST_RES = 2115
PROTO_OA_SUBSCRIBE_SPOTS_REQ = 2127
PROTO_OA_SUBSCRIBE_SPOTS_RES = 2128
PROTO_OA_SPOT_EVENT = 2131
PROTO_OA_ERROR_RES = 2142
PROTO_HEARTBEAT_EVENT = 51


# =============================================================================
# TOKEN STORAGE (In-memory, can be extended to file/DB)
# =============================================================================

class TokenStorage:
    """Simple in-memory token storage"""
    
    def __init__(self):
        self._tokens: Optional[CTraderTokens] = None
        self._auth_states: Dict[str, datetime] = {}  # state -> created_at
    
    def save_tokens(self, tokens: CTraderTokens):
        """Save OAuth tokens"""
        self._tokens = tokens
    
    def get_tokens(self) -> Optional[CTraderTokens]:
        """Get saved tokens"""
        return self._tokens
    
    def clear_tokens(self):
        """Clear saved tokens"""
        self._tokens = None
    
    def create_auth_state(self) -> str:
        """Create a new OAuth state parameter"""
        state = secrets.token_urlsafe(32)
        self._auth_states[state] = datetime.utcnow()
        # Clean up old states (older than 10 minutes)
        cutoff = datetime.utcnow() - timedelta(minutes=10)
        self._auth_states = {
            s: t for s, t in self._auth_states.items() if t > cutoff
        }
        return state
    
    def validate_state(self, state: str) -> bool:
        """Validate and consume OAuth state"""
        if state in self._auth_states:
            del self._auth_states[state]
            return True
        return False


# Global token storage instance
_token_storage = TokenStorage()


# =============================================================================
# CTRADER SERVICE
# =============================================================================

class CTraderService:
    """
    Async service for cTrader Open API interactions.
    
    Usage:
        service = CTraderService(client_id, client_secret)
        
        # Get OAuth URL
        auth_url = service.get_auth_url(redirect_uri)
        
        # After OAuth callback
        await service.exchange_code_for_token(code, redirect_uri)
        
        # Connect and authenticate
        await service.connect()
        
        # Fetch data
        accounts = await service.get_accounts()
        positions = await service.get_positions(account_id)
    """
    
    def __init__(
        self,
        client_id: Optional[str] = None,
        client_secret: Optional[str] = None,
        host_type: HostType = HostType.DEMO
    ):
        self.client_id = client_id or os.getenv("CTRADER_CLIENT_ID", "")
        self.client_secret = client_secret or os.getenv("CTRADER_CLIENT_SECRET", "")
        self.host_type = host_type
        
        # Connection state
        self._ws: Optional[websockets.WebSocketClientProtocol] = None
        self._connected = False
        self._app_authenticated = False
        self._authenticated_accounts: Dict[int, bool] = {}  # account_id -> authenticated
        
        # Data caches
        self._accounts: List[CTraderAccount] = []
        self._symbols: Dict[int, CTraderSymbol] = {}  # symbol_id -> symbol
        
        # Message handling
        self._msg_id = 0
        self._pending_requests: Dict[str, asyncio.Future] = {}
        self._event_handlers: Dict[int, List[Callable]] = {}
        
        # Background tasks
        self._heartbeat_task: Optional[asyncio.Task] = None
        self._receive_task: Optional[asyncio.Task] = None
    
    # =========================================================================
    # OAuth 2.0 Flow
    # =========================================================================
    
    def get_auth_url(self, redirect_uri: str, scope: str = "trading") -> tuple[str, str]:
        """
        Get the OAuth authorization URL.
        
        Args:
            redirect_uri: OAuth callback URL
            scope: Permission scope ("accounts" or "trading")
            
        Returns:
            Tuple of (auth_url, state)
        """
        state = _token_storage.create_auth_state()
        
        params = {
            "client_id": self.client_id,
            "redirect_uri": redirect_uri,
            "scope": scope,
            "product": "web",
        }
        
        auth_url = f"{CTRADER_AUTH_URL}?{urlencode(params)}"
        return auth_url, state
    
    async def exchange_code_for_token(
        self,
        code: str,
        redirect_uri: str
    ) -> CTraderTokens:
        """
        Exchange authorization code for access token.
        
        Args:
            code: Authorization code from OAuth callback
            redirect_uri: Same redirect URI used in auth request
            
        Returns:
            CTraderTokens with access and refresh tokens
        """
        params = {
            "grant_type": "authorization_code",
            "code": code,
            "redirect_uri": redirect_uri,
            "client_id": self.client_id,
            "client_secret": self.client_secret,
        }
        
        async with aiohttp.ClientSession() as session:
            async with session.get(
                CTRADER_TOKEN_URL,
                params=params,
                headers={"Accept": "application/json"}
            ) as response:
                data = await response.json()
                
                if data.get("errorCode"):
                    raise Exception(f"Token exchange failed: {data.get('description', 'Unknown error')}")
                
                tokens = CTraderTokens(
                    access_token=data["accessToken"],
                    refresh_token=data["refreshToken"],
                    expires_at=datetime.utcnow() + timedelta(seconds=data["expiresIn"]),
                    token_type=data.get("tokenType", "bearer"),
                )
                
                _token_storage.save_tokens(tokens)
                return tokens
    
    async def refresh_access_token(self) -> CTraderTokens:
        """Refresh expired access token using refresh token."""
        tokens = _token_storage.get_tokens()
        if not tokens:
            raise Exception("No tokens available to refresh")
        
        params = {
            "grant_type": "refresh_token",
            "refresh_token": tokens.refresh_token,
            "client_id": self.client_id,
            "client_secret": self.client_secret,
        }
        
        async with aiohttp.ClientSession() as session:
            async with session.get(
                CTRADER_TOKEN_URL,
                params=params,
                headers={"Accept": "application/json"}
            ) as response:
                data = await response.json()
                
                if data.get("errorCode"):
                    raise Exception(f"Token refresh failed: {data.get('description')}")
                
                new_tokens = CTraderTokens(
                    access_token=data["accessToken"],
                    refresh_token=data.get("refreshToken", tokens.refresh_token),
                    expires_at=datetime.utcnow() + timedelta(seconds=data["expiresIn"]),
                    token_type=data.get("tokenType", "bearer"),
                )
                
                _token_storage.save_tokens(new_tokens)
                return new_tokens
    
    # =========================================================================
    # WebSocket Connection
    # =========================================================================
    
    async def connect(self) -> bool:
        """
        Connect to cTrader WebSocket API.
        
        Returns:
            True if connected and app authenticated successfully
        """
        if self._connected:
            return True
        
        # Select host based on type
        host = JSON_LIVE_HOST if self.host_type == HostType.LIVE else JSON_DEMO_HOST
        uri = f"wss://{host}:{JSON_PORT}"
        
        try:
            self._ws = await websockets.connect(
                uri,
                ssl=True,
                ping_interval=30,
                ping_timeout=10,
            )
            self._connected = True
            
            # Start background tasks
            self._receive_task = asyncio.create_task(self._receive_loop())
            self._heartbeat_task = asyncio.create_task(self._heartbeat_loop())
            
            # Authenticate application
            await self._authenticate_app()
            
            return True
            
        except Exception as e:
            print(f"Connection failed: {e}")
            self._connected = False
            return False
    
    async def disconnect(self):
        """Disconnect from cTrader API."""
        if self._heartbeat_task:
            self._heartbeat_task.cancel()
        if self._receive_task:
            self._receive_task.cancel()
        
        if self._ws:
            await self._ws.close()
            self._ws = None
        
        self._connected = False
        self._app_authenticated = False
        self._authenticated_accounts.clear()
    
    async def _authenticate_app(self):
        """Send application authentication request."""
        request = {
            "payloadType": PROTO_OA_APPLICATION_AUTH_REQ,
            "payload": {
                "clientId": self.client_id,
                "clientSecret": self.client_secret,
            }
        }
        
        response = await self._send_request(request, PROTO_OA_APPLICATION_AUTH_RES)
        self._app_authenticated = True
        return response
    
    async def authenticate_account(self, account_id: int) -> bool:
        """
        Authenticate a specific trading account.
        
        Args:
            account_id: The ctidTraderAccountId
            
        Returns:
            True if authentication successful
        """
        tokens = _token_storage.get_tokens()
        if not tokens:
            raise Exception("No access token available")
        
        if tokens.is_expired():
            tokens = await self.refresh_access_token()
        
        request = {
            "payloadType": PROTO_OA_ACCOUNT_AUTH_REQ,
            "payload": {
                "ctidTraderAccountId": account_id,
                "accessToken": tokens.access_token,
            }
        }
        
        response = await self._send_request(request, PROTO_OA_ACCOUNT_AUTH_RES)
        self._authenticated_accounts[account_id] = True
        return True
    
    # =========================================================================
    # Message Handling
    # =========================================================================
    
    def _next_msg_id(self) -> str:
        """Generate next message ID."""
        self._msg_id += 1
        return str(self._msg_id)
    
    async def _send_request(
        self,
        request: Dict[str, Any],
        expected_response_type: int,
        timeout: float = 30.0
    ) -> Dict[str, Any]:
        """
        Send request and wait for response.
        
        Args:
            request: Request payload
            expected_response_type: Expected response payloadType
            timeout: Timeout in seconds
            
        Returns:
            Response payload
        """
        if not self._ws or not self._connected:
            raise Exception("Not connected to cTrader API")
        
        msg_id = self._next_msg_id()
        request["clientMsgId"] = msg_id
        
        # Create future for response
        future = asyncio.get_event_loop().create_future()
        self._pending_requests[msg_id] = future
        
        try:
            await self._ws.send(json.dumps(request))
            response = await asyncio.wait_for(future, timeout=timeout)
            return response
        finally:
            self._pending_requests.pop(msg_id, None)
    
    async def _receive_loop(self):
        """Background task to receive WebSocket messages."""
        try:
            async for message in self._ws:
                try:
                    data = json.loads(message)
                    await self._handle_message(data)
                except json.JSONDecodeError:
                    print(f"Invalid JSON received: {message[:100]}")
        except websockets.exceptions.ConnectionClosed:
            self._connected = False
            print("WebSocket connection closed")
        except asyncio.CancelledError:
            pass
    
    async def _handle_message(self, data: Dict[str, Any]):
        """Handle incoming WebSocket message."""
        payload_type = data.get("payloadType", 0)
        client_msg_id = data.get("clientMsgId")
        payload = data.get("payload", {})
        
        # Check if this is a response to a pending request
        if client_msg_id and client_msg_id in self._pending_requests:
            future = self._pending_requests[client_msg_id]
            if not future.done():
                if payload_type == PROTO_OA_ERROR_RES:
                    error_code = payload.get("errorCode", "UNKNOWN")
                    description = payload.get("description", "Unknown error")
                    future.set_exception(Exception(f"cTrader error {error_code}: {description}"))
                else:
                    future.set_result(payload)
            return
        
        # Handle events
        if payload_type in self._event_handlers:
            for handler in self._event_handlers[payload_type]:
                try:
                    await handler(payload)
                except Exception as e:
                    print(f"Event handler error: {e}")
    
    async def _heartbeat_loop(self):
        """Send periodic heartbeats to keep connection alive."""
        try:
            while self._connected:
                await asyncio.sleep(25)
                if self._ws and self._connected:
                    heartbeat = {
                        "payloadType": PROTO_HEARTBEAT_EVENT,
                        "payload": {}
                    }
                    await self._ws.send(json.dumps(heartbeat))
        except asyncio.CancelledError:
            pass
    
    # =========================================================================
    # Account Operations
    # =========================================================================
    
    async def get_accounts(self) -> List[CTraderAccount]:
        """
        Get list of trading accounts linked to the access token.
        
        Returns:
            List of CTraderAccount objects
        """
        tokens = _token_storage.get_tokens()
        if not tokens:
            raise Exception("No access token available")
        
        if tokens.is_expired():
            tokens = await self.refresh_access_token()
        
        request = {
            "payloadType": PROTO_OA_GET_ACCOUNTS_BY_ACCESS_TOKEN_REQ,
            "payload": {
                "accessToken": tokens.access_token,
            }
        }
        
        response = await self._send_request(request, PROTO_OA_GET_ACCOUNTS_BY_ACCESS_TOKEN_RES)
        
        accounts = []
        for acc_data in response.get("ctidTraderAccount", []):
            account = CTraderAccount(
                ctid_trader_account_id=acc_data["ctidTraderAccountId"],
                is_live=acc_data.get("isLive", False),
                broker_name=acc_data.get("brokerName"),
                broker_title=acc_data.get("brokerTitleShort"),
                deposit_currency=acc_data.get("depositCurrency"),
            )
            accounts.append(account)
        
        self._accounts = accounts
        return accounts
    
    async def get_trader_info(self, account_id: int) -> CTraderAccount:
        """
        Get detailed trader/account information.
        
        Args:
            account_id: The ctidTraderAccountId
            
        Returns:
            CTraderAccount with balance and equity info
        """
        if account_id not in self._authenticated_accounts:
            await self.authenticate_account(account_id)
        
        request = {
            "payloadType": PROTO_OA_TRADER_REQ,
            "payload": {
                "ctidTraderAccountId": account_id,
            }
        }
        
        response = await self._send_request(request, PROTO_OA_TRADER_RES)
        trader = response.get("trader", {})
        
        # Find existing account or create new
        account = next(
            (a for a in self._accounts if a.ctid_trader_account_id == account_id),
            CTraderAccount(ctid_trader_account_id=account_id, is_live=False)
        )
        
        # Update with trader info (amounts are in cents, divide by 100)
        account.balance = trader.get("balance", 0) / 100
        account.equity = (trader.get("balance", 0) + trader.get("unrealizedPnl", 0)) / 100
        account.margin_used = trader.get("usedMargin", 0) / 100
        account.free_margin = trader.get("freeMargin", 0) / 100
        account.leverage = trader.get("leverageInCents", 10000) // 100
        account.deposit_currency = trader.get("depositAssetName")
        
        return account
    
    # =========================================================================
    # Position & Order Operations
    # =========================================================================
    
    async def get_positions_and_orders(self, account_id: int) -> Dict[str, List]:
        """
        Get open positions and pending orders for an account.
        
        Args:
            account_id: The ctidTraderAccountId
            
        Returns:
            Dict with 'positions' and 'orders' lists
        """
        if account_id not in self._authenticated_accounts:
            await self.authenticate_account(account_id)
        
        request = {
            "payloadType": PROTO_OA_RECONCILE_REQ,
            "payload": {
                "ctidTraderAccountId": account_id,
            }
        }
        
        response = await self._send_request(request, PROTO_OA_RECONCILE_RES)
        
        positions = []
        for pos_data in response.get("position", []):
            position = CTraderPosition(
                position_id=pos_data["positionId"],
                entry_timestamp=datetime.fromtimestamp(pos_data["tradeData"]["openTimestamp"] / 1000),
                symbol_id=pos_data["tradeData"]["symbolId"],
                trade_side=TradeType.BUY if pos_data["tradeData"]["tradeSide"] == "BUY" else TradeType.SELL,
                volume=pos_data["tradeData"]["volume"] / 100,  # Convert from cents
                entry_price=pos_data.get("price", 0),
                stop_loss=pos_data.get("stopLoss"),
                take_profit=pos_data.get("takeProfit"),
                swap=pos_data.get("swap", 0) / 100,
                commission=pos_data.get("commission", 0) / 100,
            )
            # Get symbol name if available
            if pos_data["tradeData"]["symbolId"] in self._symbols:
                position.symbol_name = self._symbols[pos_data["tradeData"]["symbolId"]].symbol_name
            positions.append(position)
        
        orders = []
        # Parse orders similarly...
        for ord_data in response.get("order", []):
            # Would parse order data here
            pass
        
        return {"positions": positions, "orders": orders}
    
    # =========================================================================
    # Trade History
    # =========================================================================
    
    async def get_deal_history(
        self,
        account_id: int,
        from_timestamp: Optional[datetime] = None,
        to_timestamp: Optional[datetime] = None,
        max_rows: int = 100
    ) -> List[CTraderDeal]:
        """
        Get historical deals/trades.
        
        Args:
            account_id: The ctidTraderAccountId
            from_timestamp: Start of period (default: 30 days ago)
            to_timestamp: End of period (default: now)
            max_rows: Maximum number of deals to return
            
        Returns:
            List of CTraderDeal objects
        """
        if account_id not in self._authenticated_accounts:
            await self.authenticate_account(account_id)
        
        if not from_timestamp:
            from_timestamp = datetime.utcnow() - timedelta(days=30)
        if not to_timestamp:
            to_timestamp = datetime.utcnow()
        
        request = {
            "payloadType": PROTO_OA_DEAL_LIST_REQ,
            "payload": {
                "ctidTraderAccountId": account_id,
                "fromTimestamp": int(from_timestamp.timestamp() * 1000),
                "toTimestamp": int(to_timestamp.timestamp() * 1000),
                "maxRows": max_rows,
            }
        }
        
        response = await self._send_request(request, PROTO_OA_DEAL_LIST_RES)
        
        deals = []
        for deal_data in response.get("deal", []):
            deal = CTraderDeal(
                deal_id=deal_data["dealId"],
                position_id=deal_data["positionId"],
                order_id=deal_data["orderId"],
                execution_timestamp=datetime.fromtimestamp(deal_data["executionTimestamp"] / 1000),
                symbol_id=deal_data["symbolId"],
                trade_side=TradeType.BUY if deal_data["tradeSide"] == "BUY" else TradeType.SELL,
                volume=deal_data["volume"] / 100,
                execution_price=deal_data["executionPrice"],
                realized_pnl=deal_data.get("closePositionDetail", {}).get("grossProfit", 0) / 100 if deal_data.get("closePositionDetail") else None,
                commission=deal_data.get("commission", 0) / 100,
                swap=deal_data.get("closePositionDetail", {}).get("swap", 0) / 100 if deal_data.get("closePositionDetail") else 0,
                close_position=deal_data.get("closePositionDetail") is not None,
            )
            deals.append(deal)
        
        return deals
    
    # =========================================================================
    # Symbols & Market Data
    # =========================================================================
    
    async def get_symbols(self, account_id: int) -> List[CTraderSymbol]:
        """
        Get list of available trading symbols.
        
        Args:
            account_id: The ctidTraderAccountId
            
        Returns:
            List of CTraderSymbol objects
        """
        if account_id not in self._authenticated_accounts:
            await self.authenticate_account(account_id)
        
        request = {
            "payloadType": PROTO_OA_SYMBOLS_LIST_REQ,
            "payload": {
                "ctidTraderAccountId": account_id,
            }
        }
        
        response = await self._send_request(request, PROTO_OA_SYMBOLS_LIST_RES)
        
        symbols = []
        for sym_data in response.get("symbol", []):
            symbol = CTraderSymbol(
                symbol_id=sym_data["symbolId"],
                symbol_name=sym_data.get("symbolName", f"Symbol_{sym_data['symbolId']}"),
                description=sym_data.get("description"),
                digits=sym_data.get("digits", 5),
                pip_position=sym_data.get("pipPosition", 4),
                min_volume=sym_data.get("minVolume", 100) / 100,
                max_volume=sym_data.get("maxVolume", 10000000) / 100,
                volume_step=sym_data.get("stepVolume", 100) / 100,
            )
            symbols.append(symbol)
            self._symbols[symbol.symbol_id] = symbol
        
        return symbols
    
    async def get_trendbars(
        self,
        account_id: int,
        symbol_id: int,
        period: str = "H1",
        from_timestamp: Optional[datetime] = None,
        to_timestamp: Optional[datetime] = None,
        count: int = 100
    ) -> List[CTraderTrendbar]:
        """
        Get historical OHLCV data (trendbars).
        
        Args:
            account_id: The ctidTraderAccountId
            symbol_id: Symbol ID to get data for
            period: Timeframe (M1, M5, M15, M30, H1, H4, D1, W1, MN1)
            from_timestamp: Start time
            to_timestamp: End time
            count: Number of bars
            
        Returns:
            List of CTraderTrendbar objects
        """
        if account_id not in self._authenticated_accounts:
            await self.authenticate_account(account_id)
        
        if not to_timestamp:
            to_timestamp = datetime.utcnow()
        if not from_timestamp:
            # Calculate based on count and period
            period_minutes = {
                "M1": 1, "M5": 5, "M15": 15, "M30": 30,
                "H1": 60, "H4": 240, "D1": 1440, "W1": 10080, "MN1": 43200
            }
            minutes = period_minutes.get(period, 60) * count
            from_timestamp = to_timestamp - timedelta(minutes=minutes)
        
        request = {
            "payloadType": PROTO_OA_GET_TRENDBARS_REQ,
            "payload": {
                "ctidTraderAccountId": account_id,
                "symbolId": symbol_id,
                "period": period,
                "fromTimestamp": int(from_timestamp.timestamp() * 1000),
                "toTimestamp": int(to_timestamp.timestamp() * 1000),
                "count": count,
            }
        }
        
        response = await self._send_request(request, PROTO_OA_GET_TRENDBARS_RES)
        
        trendbars = []
        for bar_data in response.get("trendbar", []):
            # Prices need to be divided by 10^digits
            digits = 5  # Default, should get from symbol
            if symbol_id in self._symbols:
                digits = self._symbols[symbol_id].digits
            
            divisor = 10 ** digits
            bar = CTraderTrendbar(
                timestamp=bar_data["utcTimestampInMinutes"] * 60 * 1000,
                open=bar_data["low"] / divisor + bar_data.get("deltaOpen", 0) / divisor,
                high=bar_data["low"] / divisor + bar_data.get("deltaHigh", 0) / divisor,
                low=bar_data["low"] / divisor,
                close=bar_data["low"] / divisor + bar_data.get("deltaClose", 0) / divisor,
                volume=bar_data.get("volume", 0),
            )
            trendbars.append(bar)
        
        return trendbars
    
    # =========================================================================
    # Status
    # =========================================================================
    
    def get_status(self) -> CTraderConnectionStatus:
        """Get current connection status."""
        return CTraderConnectionStatus(
            connected=self._connected,
            authenticated=self._app_authenticated,
            host_type=self.host_type,
            account_count=len(self._authenticated_accounts),
            active_account_id=next(iter(self._authenticated_accounts.keys()), None) if self._authenticated_accounts else None,
        )


# =============================================================================
# SINGLETON INSTANCE
# =============================================================================

_ctrader_service: Optional[CTraderService] = None


def get_ctrader_service() -> CTraderService:
    """Get or create the global cTrader service instance."""
    global _ctrader_service
    
    if _ctrader_service is None:
        _ctrader_service = CTraderService()
    
    return _ctrader_service


def validate_state(state: str) -> bool:
    """Validate OAuth state parameter."""
    return _token_storage.validate_state(state)


def has_tokens() -> bool:
    """Check if we have stored tokens."""
    return _token_storage.get_tokens() is not None


async def restore_tokens_from_firebase(user_id: str) -> bool:
    """
    Restore OAuth tokens from Firebase into in-memory storage.
    
    Call this before API operations that require tokens if the in-memory
    tokens might be gone (e.g., after server restart or page refresh).
    
    Args:
        user_id: Firebase user ID
        
    Returns:
        True if tokens were restored successfully
    """
    from backend.integrations.firebase_service import get_ctrader_tokens
    
    # Skip if we already have tokens in memory
    if _token_storage.get_tokens() is not None:
        return True
    
    try:
        firebase_tokens = await get_ctrader_tokens(user_id)
        if firebase_tokens:
            # Restore tokens to in-memory storage
            tokens = CTraderTokens(
                access_token=firebase_tokens.get("accessToken"),
                refresh_token=firebase_tokens.get("refreshToken"),
                expires_at=datetime.fromisoformat(firebase_tokens["expiresAt"]) if firebase_tokens.get("expiresAt") else None,
                token_type=firebase_tokens.get("tokenType", "bearer"),
            )
            _token_storage.save_tokens(tokens)
            print(f"✅ Restored cTrader tokens from Firebase for user {user_id}")
            return True
    except Exception as e:
        print(f"❌ Failed to restore tokens from Firebase: {e}")
    
    return False
