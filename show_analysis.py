"""Human Readable Analysis - Direct Engine Test."""
import sys
sys.path.insert(0, ".")
import requests

from backend.chart.engines.price_action_engine.engine import PriceActionAnalyzer
from backend.chart.engines.price_action_engine.engine.data.loaders.binance_adapter import convert_binance_data


def fetch_klines(symbol: str, interval: str, limit: int = 100):
    """Fetch klines directly from Binance."""
    url = f"https://api.binance.com/api/v3/klines?symbol={symbol}&interval={interval}&limit={limit}"
    resp = requests.get(url)
    data = resp.json()
    # Convert to dict format expected by convert_binance_data
    return [
        {
            "timestamp": int(k[0]),
            "open": float(k[1]),
            "high": float(k[2]),
            "low": float(k[3]),
            "close": float(k[4]),
            "volume": float(k[5])
        } for k in data
    ]


def run_analysis():
    """Run full analysis and display results."""
    print("=" * 70)
    print("FETCHING DATA...")
    print("=" * 70)
    
    # Fetch data
    raw = fetch_klines("BTCUSDT", "1h", 100)
    candles = convert_binance_data(raw)
    
    print(f"Got {len(candles)} candles")
    current_price = candles[-1].close
    print(f"Current price: {current_price:,.2f}")
    
    # Run analysis
    print("\nRUNNING ANALYSIS...")
    analyzer = PriceActionAnalyzer(symbol="BTCUSDT")
    snapshot = analyzer.analyze_timeframe(candles, "1h", is_htf=True)
    
    # Get analysis
    analysis = snapshot.analysis
    if not analysis:
        print("ERROR: No analysis produced!")
        return
    
    # Display 8 sections
    lines = []
    lines.append("")
    lines.append("=" * 70)
    lines.append("8-SECTION MARKET ANALYSIS - BTCUSDT 1H")
    lines.append("=" * 70)
    
    a = analysis.to_dict()
    
    # Section 1: Context
    s1 = a.get("section_1_context", {})
    lines.append("")
    lines.append("┌──────────────────────────────────────────────────────────────┐")
    lines.append("│ SECTION 1: MARKET CONTEXT — 'Where am I?'                   │")
    lines.append("└──────────────────────────────────────────────────────────────┘")
    lines.append(f"  HTF Direction:   {s1.get('htf_direction', 'N/A').upper()}")
    lines.append(f"  Detail:          {s1.get('htf_direction_detail', '')}")
    lines.append(f"  External Range:  {s1.get('external_range', 'N/A')}")
    lines.append(f"  HTF Leg:         {s1.get('htf_leg', 'N/A').upper()}")

    # Section 2: Structure
    s2 = a.get("section_2_structure", {})
    lines.append("")
    lines.append("┌──────────────────────────────────────────────────────────────┐")
    lines.append("│ SECTION 2: STRUCTURE — 'How is price moving?'               │")
    lines.append("└──────────────────────────────────────────────────────────────┘")
    lines.append(f"  Local Structure: {s2.get('local_structure', 'N/A').upper()}")
    lines.append(f"  Protected ({s2.get('protected_count', 0)}):  {s2.get('protected_levels', 'N/A')}")
    lines.append(f"  Broken ({s2.get('invalidated_count', 0)}):    {s2.get('invalidated_levels', 'N/A')}")
    lines.append(f"  Recent Event:    {s2.get('recent_event', 'N/A')}")

    # Section 3: Liquidity
    s3 = a.get("section_3_liquidity", {})
    lines.append("")
    lines.append("┌──────────────────────────────────────────────────────────────┐")
    lines.append("│ SECTION 3: LIQUIDITY — 'Where are the incentives?'          │")
    lines.append("└──────────────────────────────────────────────────────────────┘")
    lines.append(f"  Buy-Side:    {s3.get('buy_side_liquidity', 'N/A')}")
    lines.append(f"  Sell-Side:   {s3.get('sell_side_liquidity', 'N/A')}")
    lines.append(f"  Remaining:   {s3.get('liquidity_remaining', 'N/A')}")

    # Section 4: Levels
    s4 = a.get("section_4_levels", {})
    lines.append("")
    lines.append("┌──────────────────────────────────────────────────────────────┐")
    lines.append("│ SECTION 4: IMPORTANT LEVELS — 'What matters now?'           │")
    lines.append("└──────────────────────────────────────────────────────────────┘")
    lines.append(f"  Valid Zones:   {s4.get('valid_zones', 'N/A')}")
    lines.append(f"  Invalid Zones: {s4.get('invalid_zones', 'N/A')}")
    lines.append(f"  Nearest:       {s4.get('nearest_reaction', 'N/A')}")

    # Section 5: Momentum
    s5 = a.get("section_5_momentum", {})
    lines.append("")
    lines.append("┌──────────────────────────────────────────────────────────────┐")
    lines.append("│ SECTION 5: MOMENTUM — 'How strong is the move?'             │")
    lines.append("└──────────────────────────────────────────────────────────────┘")
    lines.append(f"  Impulse:     {s5.get('impulse_strength', 'N/A')}")
    lines.append(f"  Correction:  {s5.get('correction_character', 'N/A')}")
    lines.append(f"  Volatility:  {s5.get('volatility_trend', 'N/A')}")
    lines.append(f"  Aligned:     {s5.get('momentum_aligned', 'N/A')}")

    # Section 6: Direction
    s6 = a.get("section_6_direction", {})
    lines.append("")
    lines.append("┌──────────────────────────────────────────────────────────────┐")
    lines.append("│ SECTION 6: DIRECTION — 'What is price leaning toward?'      │")
    lines.append("└──────────────────────────────────────────────────────────────┘")
    lines.append(f"  Bias:        {s6.get('directional_bias', 'N/A')}")
    lines.append(f"  Reasoning:   {s6.get('bias_reasoning', 'N/A')}")
    lines.append(f"  Path:        {s6.get('path_of_least_resistance', 'N/A')}")
    lines.append(f"  Confidence:  {s6.get('confidence_level', 'N/A')}")

    # Section 7: Invalidation
    s7 = a.get("section_7_invalidation", {})
    lines.append("")
    lines.append("┌──────────────────────────────────────────────────────────────┐")
    lines.append("│ SECTION 7: INVALIDATION — 'What would prove this wrong?'    │")
    lines.append("└──────────────────────────────────────────────────────────────┘")
    lines.append(f"  Swing:       {s7.get('invalidation_swing', 'N/A')}")
    lines.append(f"  Signal:      {s7.get('structural_shift_signal', 'N/A')}")

    # Section 8: Projection
    s8 = a.get("section_8_projection", {})
    lines.append("")
    lines.append("┌──────────────────────────────────────────────────────────────┐")
    lines.append("│ SECTION 8: PROJECTION — 'What could we learn next?'         │")
    lines.append("└──────────────────────────────────────────────────────────────┘")
    lines.append(f"  If Reaches:    {s8.get('if_price_reaches', 'N/A')}")
    lines.append(f"  Next Area:     {s8.get('next_area_of_interest', 'N/A')}")
    lines.append(f"  Bullish Case:  {s8.get('bullish_scenario', 'N/A')}")
    lines.append(f"  Bearish Case:  {s8.get('bearish_scenario', 'N/A')}")

    # Summary
    lines.append("")
    lines.append("=" * 70)
    lines.append(f"STATE: {a.get('market_state', 'N/A')} | CLARITY: {a.get('clarity_score', 0)}%")
    lines.append(f"SUMMARY: {a.get('summary', 'N/A')}")
    lines.append("=" * 70)
    
    # Leg info
    if snapshot.legs:
        lines.append("")
        lines.append(f"LEGS DETECTED: {len(snapshot.legs)}")
        for i, leg in enumerate(snapshot.legs[-3:], 1):
            lines.append(f"  {i}. {leg.direction.upper()} {leg.leg_type} | {leg.start_price:,.2f} -> {leg.end_price:,.2f} | {leg.candle_count} candles")
    
    # Pattern info
    if snapshot.patterns:
        lines.append("")
        lines.append(f"CANDLESTICK PATTERNS: {len(snapshot.patterns)}")
        for p in snapshot.patterns:
            signal_icon = "🟢" if p.signal == "bullish" else "🔴" if p.signal == "bearish" else "⚪"
            lines.append(f"  {signal_icon} {p.pattern_type.upper()} ({p.signal}) at {p.price:,.2f} - {p.description}")

    # Print all
    for line in lines:
        print(line)
    
    # Save
    with open("analysis_output.txt", "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print("\n[Saved to analysis_output.txt]")


if __name__ == "__main__":
    run_analysis()
