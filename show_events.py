"""8-Section Market Analysis Display."""
import requests

def show_analysis():
    r = requests.get(
        "http://localhost:8000/api/price-action/annotations",
        params={"symbol": "BTCUSDT", "timeframe": "1h", "periods": 100}
    )
    d = r.json()

    if not d.get("success"):
        print(f"API Error: {d}")
        return

    data = d.get("data", {})
    a = data.get("analysis", {})

    if not a:
        print("No analysis available.")
        return

    lines = []
    lines.append("=" * 70)
    lines.append("8-SECTION MARKET ANALYSIS")
    lines.append("=" * 70)

    # Section 1: Market Context
    s1 = a.get("section_1_context", {})
    lines.append("")
    lines.append("SECTION 1: MARKET CONTEXT — 'Where am I?'")
    lines.append("-" * 50)
    lines.append(f"  HTF Direction:   {s1.get('htf_direction', 'N/A').upper()}")
    lines.append(f"  Detail:          {s1.get('htf_direction_detail', '')}")
    lines.append(f"  External Range:  {s1.get('external_range', 'N/A')}")
    lines.append(f"  HTF Leg:         {s1.get('htf_leg', 'N/A').upper()} - {s1.get('htf_leg_detail', '')}")

    # Section 2: Structure
    s2 = a.get("section_2_structure", {})
    lines.append("")
    lines.append("SECTION 2: STRUCTURE — 'How is price moving?'")
    lines.append("-" * 50)
    lines.append(f"  Local Structure: {s2.get('local_structure', 'N/A').upper()}")
    lines.append(f"  Detail:          {s2.get('local_structure_detail', '')}")
    lines.append(f"  Protected ({s2.get('protected_count', 0)}):  {s2.get('protected_levels', 'N/A')}")
    lines.append(f"  Invalidated ({s2.get('invalidated_count', 0)}): {s2.get('invalidated_levels', 'N/A')}")
    lines.append(f"  Recent Event:    {s2.get('recent_event', 'N/A')}")

    # Section 3: Liquidity
    s3 = a.get("section_3_liquidity", {})
    lines.append("")
    lines.append("SECTION 3: LIQUIDITY — 'Where are the incentives?'")
    lines.append("-" * 50)
    lines.append(f"  Buy-side:  {s3.get('buy_side_liquidity', 'N/A')}")
    lines.append(f"  Sell-side: {s3.get('sell_side_liquidity', 'N/A')}")
    lines.append(f"  Taken:     {s3.get('liquidity_taken', 'N/A')}")
    lines.append(f"  Remaining: {s3.get('liquidity_remaining', 'N/A')}")

    # Section 4: Important Levels
    s4 = a.get("section_4_levels", {})
    lines.append("")
    lines.append("SECTION 4: IMPORTANT LEVELS — 'What matters right now?'")
    lines.append("-" * 50)
    lines.append(f"  Valid Zones:     {s4.get('valid_zones', 'N/A')}")
    lines.append(f"  Invalid Zones:   {s4.get('invalid_zones', 'N/A')}")
    lines.append(f"  Nearest:         {s4.get('nearest_reaction', 'N/A')}")

    # Section 5: Momentum
    s5 = a.get("section_5_momentum", {})
    lines.append("")
    lines.append("SECTION 5: MOMENTUM & VOLATILITY — 'How strong is the move?'")
    lines.append("-" * 50)
    lines.append(f"  Impulse:    {s5.get('impulse_strength', 'N/A')}")
    lines.append(f"  Correction: {s5.get('correction_character', 'N/A')}")
    lines.append(f"  Volatility: {s5.get('volatility_trend', 'N/A')}")
    lines.append(f"  Aligned:    {s5.get('momentum_aligned', 'N/A')}")

    # Section 6: Direction
    s6 = a.get("section_6_direction", {})
    lines.append("")
    lines.append("SECTION 6: PROBABILISTIC DIRECTION — 'What is price leaning toward?'")
    lines.append("-" * 50)
    lines.append(f"  Bias:       {s6.get('directional_bias', 'N/A')}")
    lines.append(f"  Reasoning:  {s6.get('bias_reasoning', 'N/A')}")
    lines.append(f"  Path:       {s6.get('path_of_least_resistance', 'N/A')}")
    lines.append(f"  Confidence: {s6.get('confidence_level', 'N/A')}")

    # Section 7: Invalidation
    s7 = a.get("section_7_invalidation", {})
    lines.append("")
    lines.append("SECTION 7: INVALIDATION — 'What would prove this wrong?'")
    lines.append("-" * 50)
    lines.append(f"  Swing:  {s7.get('invalidation_swing', 'N/A')}")
    lines.append(f"  Signal: {s7.get('structural_shift_signal', 'N/A')}")

    # Section 8: Projection
    s8 = a.get("section_8_projection", {})
    lines.append("")
    lines.append("SECTION 8: PROJECTION — 'What could we learn next?'")
    lines.append("-" * 50)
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

    for line in lines:
        print(line)
    
    with open("analysis_output.txt", "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print("\n[Saved to analysis_output.txt]")

if __name__ == "__main__":
    show_analysis()
