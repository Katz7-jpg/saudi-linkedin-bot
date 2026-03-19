#!/usr/bin/env python
"""Test script for SLAI Safety Filter integration."""

import sys
sys.path.insert(0, '.')

from slai_safety_filter import SLAISafetyFilter, RiskLevel, get_slai_definition
from messaging import MessageGenerator, validate_message_safety

print("=" * 60)
print("SLAI Safety Filter Test Suite")
print("=" * 60)

# Test 1: Import safety filter
print("\n[Test 1] Import SLAI Safety Filter")
try:
    filter = SLAISafetyFilter()
    print("  PASSED: Safety filter imported successfully")
except Exception as e:
    print(f"  FAILED: {e}")
    sys.exit(1)

# Test 2: Safe message
print("\n[Test 2] Safe message")
safe_msg = "I noticed your work in infrastructure and would like to connect."
result = filter.check_message(safe_msg)
assert result.is_safe == True
assert result.risk_level == RiskLevel.LOW
print(f"  PASSED: Safe message detected as safe (risk: {result.risk_level.value})")

# Test 3: Unsafe message detection
print("\n[Test 3] Unsafe message detection")
unsafe_msg = "I have insider knowledge about internal bottlenecks."
result = filter.check_message(unsafe_msg)
assert result.is_safe == True  # Should be rewritten, not blocked
assert result.risk_level == RiskLevel.HIGH
assert "insider knowledge" in result.detected_phrases
assert "internal bottlenecks" in result.detected_phrases
print(f"  PASSED: Detected {len(result.detected_phrases)} unsafe phrases")
print(f"    Phrases: {result.detected_phrases}")
print(f"    Rewritten: {result.safe_message[:60]}...")

# Test 4: Message rewrite
print("\n[Test 4] Message rewrite engine")
rewrite_msg = "Based on confidential insights from internal data."
result = filter.check_message(rewrite_msg)
assert result.action_taken == "rewritten"
print(f"  PASSED: Message rewritten")
print(f"    Original: {rewrite_msg}")
print(f"    Safe:     {result.safe_message}")

# Test 5: SLAI Definition
print("\n[Test 5] SLAI Definition")
definition = get_slai_definition()
assert "compliance" in definition
assert "publicly" in definition
print(f"  PASSED: Definition retrieved")
print(f"    {definition[:80]}...")

# Test 6: MessageGenerator integration
print("\n[Test 6] MessageGenerator with safety filter")
gen = MessageGenerator(enable_safety_filter=True)
msg = gen.generate_connection_message("Ahmed", "SABIC", "Chemicals", "high_value")
print(f"  PASSED: Message generated")
print(f"    Content: {msg.content[:80]}...")

# Test 7: External validation
print("\n[Test 7] External message validation")
test_msg = "I have exclusive access to confidential information."
result = validate_message_safety(test_msg)
assert result.risk_level == RiskLevel.HIGH
print(f"  PASSED: External validation works (risk: {result.risk_level.value})")

print("\n" + "=" * 60)
print("All tests passed!")
print("=" * 60)
