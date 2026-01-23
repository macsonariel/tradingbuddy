"""
cTrader Open API Models

Pydantic models for cTrader data structures.
"""

from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
from enum import Enum


class HostType(str, Enum):
    """cTrader host type"""
    DEMO = "demo"
    LIVE = "live"


class TradeType(str, Enum):
    """Trade direction"""
    BUY = "BUY"
    SELL = "SELL"


class PositionStatus(str, Enum):
    """Position status"""
    OPEN = "POSITION_STATUS_OPEN"
    CLOSED = "POSITION_STATUS_CLOSED"
    ERROR = "POSITION_STATUS_ERROR"


class OrderType(str, Enum):
    """Order type"""
    MARKET = "MARKET"
    LIMIT = "LIMIT"
    STOP = "STOP"
    STOP_LIMIT = "STOP_LIMIT"


# ============================================================================
# Token Management
# ============================================================================

class CTraderTokens(BaseModel):
    """OAuth tokens for cTrader API"""
    access_token: str
    refresh_token: str
    expires_at: datetime  # When the access token expires
    token_type: str = "bearer"
    
    def is_expired(self) -> bool:
        """Check if access token is expired (with 5 minute buffer)"""
        from datetime import timedelta
        return datetime.utcnow() >= (self.expires_at - timedelta(minutes=5))


class CTraderAuthState(BaseModel):
    """State for OAuth flow"""
    state: str
    redirect_uri: str
    created_at: datetime = Field(default_factory=datetime.utcnow)


# ============================================================================
# Account Models
# ============================================================================

class CTraderAccount(BaseModel):
    """Trading account information"""
    ctid_trader_account_id: int
    is_live: bool
    broker_name: Optional[str] = None
    broker_title: Optional[str] = None
    deposit_currency: Optional[str] = None
    
    # Trader info (populated after account auth)
    balance: Optional[float] = None
    equity: Optional[float] = None
    margin_used: Optional[float] = None
    free_margin: Optional[float] = None
    leverage: Optional[int] = None
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class CTraderAccountSummary(BaseModel):
    """Summary of connected accounts"""
    total_accounts: int
    live_accounts: int
    demo_accounts: int
    accounts: List[CTraderAccount]


# ============================================================================
# Position & Order Models
# ============================================================================

class CTraderPosition(BaseModel):
    """Open position"""
    position_id: int
    entry_timestamp: datetime
    symbol_id: int
    symbol_name: Optional[str] = None
    trade_side: TradeType
    volume: float  # In lots
    entry_price: float
    
    # Current state
    current_price: Optional[float] = None
    unrealized_pnl: Optional[float] = None
    swap: float = 0.0
    commission: float = 0.0
    
    # Risk management
    stop_loss: Optional[float] = None
    take_profit: Optional[float] = None
    trailing_stop: Optional[float] = None
    
    # Metadata
    label: Optional[str] = None
    comment: Optional[str] = None


class CTraderOrder(BaseModel):
    """Pending order"""
    order_id: int
    order_type: OrderType
    symbol_id: int
    symbol_name: Optional[str] = None
    trade_side: TradeType
    volume: float
    
    # Prices
    limit_price: Optional[float] = None
    stop_price: Optional[float] = None
    
    # Risk management
    stop_loss: Optional[float] = None
    take_profit: Optional[float] = None
    
    # Metadata
    expiration_timestamp: Optional[datetime] = None
    label: Optional[str] = None
    comment: Optional[str] = None


# ============================================================================
# Trade History Models
# ============================================================================

class CTraderDeal(BaseModel):
    """Executed deal (part of a position)"""
    deal_id: int
    position_id: int
    order_id: int
    execution_timestamp: datetime
    
    symbol_id: int
    symbol_name: Optional[str] = None
    trade_side: TradeType
    volume: float
    execution_price: float
    
    # Financials
    realized_pnl: Optional[float] = None
    commission: float = 0.0
    swap: float = 0.0
    
    # Metadata
    close_position: bool = False
    label: Optional[str] = None
    comment: Optional[str] = None


class CTraderTradeHistory(BaseModel):
    """Trade history response"""
    account_id: int
    deals: List[CTraderDeal]
    has_more: bool = False
    total_count: Optional[int] = None


# ============================================================================
# Symbol & Market Data Models
# ============================================================================

class CTraderSymbol(BaseModel):
    """Trading symbol information"""
    symbol_id: int
    symbol_name: str
    description: Optional[str] = None
    
    # Pricing
    digits: int = 5
    pip_position: int = 4
    
    # Trading conditions
    min_volume: float = 0.01
    max_volume: float = 100.0
    volume_step: float = 0.01
    
    # Asset info
    base_asset: Optional[str] = None
    quote_asset: Optional[str] = None


class CTraderTrendbar(BaseModel):
    """OHLCV candlestick data"""
    timestamp: int  # Unix timestamp in milliseconds
    open: float
    high: float
    low: float
    close: float
    volume: float = 0.0


class CTraderSpotPrice(BaseModel):
    """Real-time spot price"""
    symbol_id: int
    bid: float
    ask: float
    timestamp: datetime


# ============================================================================
# Connection Status
# ============================================================================

class CTraderConnectionStatus(BaseModel):
    """Connection status response"""
    connected: bool
    authenticated: bool
    host_type: Optional[HostType] = None
    account_count: int = 0
    active_account_id: Optional[int] = None
    last_heartbeat: Optional[datetime] = None
    error: Optional[str] = None
    demo_mode: bool = False


# ============================================================================
# API Response Models
# ============================================================================

class CTraderAuthResponse(BaseModel):
    """OAuth authorization response"""
    auth_url: str
    state: str


class CTraderCallbackResponse(BaseModel):
    """OAuth callback response"""
    success: bool
    accounts: List[CTraderAccount] = []
    error: Optional[str] = None


class CTraderApiError(BaseModel):
    """API error response"""
    error_code: str
    message: str
    details: Optional[str] = None
