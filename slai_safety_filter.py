"""
SLAI Safety Positioning Protocol Module.

This module implements a safety compliance layer that filters all messages
for insider language and ensures safe positioning for the LinkedIn bot.

Core Features:
- Language Filter: Block/rewrite phrases implying insider access
- Message Rewrite Engine: Convert unsafe messages to safe neutral framing
- Risk Scoring Layer: Assign sensitivity risk scores (Low/Medium/High)
- Engagement Safety Check: Validate messages before sending
"""

import re
import logging
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from enum import Enum

logger = logging.getLogger(__name__)


class RiskLevel(Enum):
    """Risk level classification for messages."""
    LOW = "low"      # Public, general, operational → SEND
    MEDIUM = "medium"  # Slightly assertive → REWRITE
    HIGH = "high"    # Implies insider/confidential → BLOCK


@dataclass
class SafetyResult:
    """Result of safety check on a message."""
    is_safe: bool
    risk_level: RiskLevel
    original_message: str
    safe_message: str
    detected_phrases: List[str]
    action_taken: str  # "sent", "rewritten", "blocked"


# ============================================================================
# BLOCK PHRASES (High Risk - Imply Insider Access)
# ============================================================================

BLOCK_PHRASES = [
    "insider knowledge",
    "insider information",
    "internal data",
    "internal information",
    "confidential insights",
    "confidential data",
    "from within projects",
    "behind-the-scenes access",
    "behind the scenes access",
    "private sources",
    "internal bottlenecks",
    "confidential information",
    "privileged information",
    "exclusive access",
    "exclusive insights",
    "leaked information",
    "classified information",
    "restricted information",
    "internal documents",
    "internal meetings",
    "private meetings",
    "confidential meetings",
    "insider sources",
    "company confidential",
    "trade secrets",
    "proprietary information",
    "non-public information",
    "undisclosed information",
    "unreleased data",
    "pre-announcement",
    "early access",
    "confidential sources",
]

# ============================================================================
# SAFE REPLACEMENTS
# ============================================================================

SAFE_REPLACEMENTS: Dict[str, str] = {
    "insider knowledge": "based on publicly available information",
    "insider information": "based on industry research",
    "internal data": "from observable industry patterns",
    "internal information": "from regulatory frameworks and disclosures",
    "confidential insights": "from publicly available industry analysis",
    "confidential data": "from published industry reports",
    "from within projects": "based on common infrastructure practices",
    "behind-the-scenes access": "from public project documentation",
    "behind the scenes access": "from public project documentation",
    "private sources": "from public industry sources",
    "internal bottlenecks": "from publicly discussed operational challenges",
    "confidential information": "from publicly disclosed information",
    "privileged information": "from publicly available regulatory filings",
    "exclusive access": "from public industry publications",
    "exclusive insights": "from published industry analysis",
    "leaked information": "from public sources",
    "classified information": "from public regulatory disclosures",
    "restricted information": "from publicly available information",
    "internal documents": "from public industry publications",
    "internal meetings": "from public conference proceedings",
    "private meetings": "from public industry events",
    "confidential meetings": "from public industry conferences",
    "insider sources": "from public industry analysts",
    "company confidential": "from public company disclosures",
    "trade secrets": "from public industry practices",
    "proprietary information": "from publicly available industry standards",
    "non-public information": "from public regulatory filings",
    "undisclosed information": "from public company announcements",
    "unreleased data": "from published research",
    "pre-announcement": "from public roadmaps",
    "early access": "from public beta programs",
    "confidential sources": "from public industry analysts",
}

# ============================================================================
# POSITIONING STATEMENTS
# ============================================================================

POSITIONING_STATEMENTS = [
    "analyst of publicly available regulatory frameworks",
    "specialist in operational efficiency and system optimization",
    "researcher of infrastructure processes and compliance systems",
    "expert in publicly available industry frameworks and standards",
    "professional focused on observable market trends and public data",
]

# ============================================================================
# SLAI DEFINITION
# ============================================================================

SLAI_DEFINITION = (
    "A framework for improving compliance tracking, auditability, and "
    "operational transparency using publicly defined regulatory structures "
    "and enterprise systems."
)


# ============================================================================
# SAFETY FILTER CLASS
# ============================================================================

class SLAISafetyFilter:
    """
    Safety filter that monitors and filters messages for insider language.
    
    This filter ensures all outgoing messages comply with safety guidelines
    by detecting and neutralizing phrases that could imply insider access
    or confidential information.
    """
    
    def __init__(self, block_mode: bool = False):
        """
        Initialize the safety filter.
        
        Args:
            block_mode: If True, block high-risk messages entirely.
                       If False, rewrite them to safe alternatives.
        """
        self.block_mode = block_mode
        self._build_patterns()
        logger.info("SLAISafetyFilter initialized")
    
    def _build_patterns(self):
        """Compile regex patterns for phrase detection."""
        # Create case-insensitive patterns for all block phrases
        self.block_patterns = []
        for phrase in BLOCK_PHRASES:
            pattern = re.compile(r'\b' + re.escape(phrase) + r'\b', re.IGNORECASE)
            self.block_patterns.append((phrase, pattern))
    
    def detect_unsafe_phrases(self, text: str) -> List[Tuple[str, str]]:
        """
        Detect all unsafe phrases in the given text.
        
        Args:
            text: Text to scan for unsafe phrases
            
        Returns:
            List of tuples (original_phrase, matched_text)
        """
        detected = []
        text_lower = text.lower()
        
        for phrase, pattern in self.block_patterns:
            matches = pattern.findall(text)
            if matches:
                detected.append((phrase, matches[0] if isinstance(matches[0], str) else phrase))
        
        return detected
    
    def calculate_risk_score(self, text: str) -> RiskLevel:
        """
        Calculate the risk level of a message.
        
        Args:
            text: Message text to evaluate
            
        Returns:
            RiskLevel enum value
        """
        detected = self.detect_unsafe_phrases(text)
        
        if not detected:
            # Check for partial matches or suspicious patterns
            suspicious_patterns = [
                r'\b(confidential|secret|private|internal|exclusive)\b.*\b(project|data|info|insight|source)\b',
                r'\b(leaked|undisclosed|unreleased|restricted)\b',
                r'\b(know something|have info|heard from)\b',
                r'\b(insider|behind the scenes)\b',
            ]
            
            for pattern in suspicious_patterns:
                if re.search(pattern, text, re.IGNORECASE):
                    return RiskLevel.MEDIUM
            
            return RiskLevel.LOW
        
        # Count high-risk phrases
        high_risk_count = len(detected)
        
        if high_risk_count >= 2:
            return RiskLevel.HIGH
        elif high_risk_count == 1:
            return RiskLevel.HIGH
        
        return RiskLevel.MEDIUM
    
    def rewrite_to_safe(self, text: str) -> str:
        """
        Rewrite unsafe message to use safe language.
        
        Args:
            text: Original unsafe message
            
        Returns:
            Safe rewritten message
        """
        safe_text = text
        
        # Replace each unsafe phrase with safe alternative
        for unsafe_phrase, pattern in self.block_patterns:
            safe_replacement = SAFE_REPLACEMENTS.get(unsafe_phrase, "")
            if safe_replacement:
                safe_text = pattern.sub(safe_replacement, safe_text)
        
        # Clean up any double spaces or awkward phrasing
        safe_text = re.sub(r'\s+', ' ', safe_text)
        safe_text = safe_text.strip()
        
        return safe_text
    
    def add_positioning_if_needed(self, text: str) -> str:
        """
        Add appropriate positioning statement if message discusses industry insights.
        
        Args:
            text: Message text
            
        Returns:
            Text with positioning if needed
        """
        # Check if message discusses industry insights
        insight_patterns = [
            r'\b(insight|analysis|trend|observation)\b',
            r'\b(industry|market|sector)\b.*\b(data|research|study)\b',
        ]
        
        needs_positioning = any(
            re.search(pattern, text, re.IGNORECASE)
            for pattern in insight_patterns
        )
        
        if needs_positioning:
            # Add positioning statement at the end
            positioning = random.choice(POSITIONING_STATEMENTS)
            if not text.endswith(positioning):
                text += f"\n\n(Note: Based on my work as a {positioning})"
        
        return text
    
    def check_message(self, message: str) -> SafetyResult:
        """
        Perform complete safety check on a message.
        
        Args:
            message: Message text to check
            
        Returns:
            SafetyResult with analysis and action
        """
        # Detect unsafe phrases
        detected = self.detect_unsafe_phrases(message)
        
        # Calculate risk score
        risk_level = self.calculate_risk_score(message)
        
        # Determine action based on risk level
        if risk_level == RiskLevel.LOW:
            return SafetyResult(
                is_safe=True,
                risk_level=risk_level,
                original_message=message,
                safe_message=message,
                detected_phrases=[],
                action_taken="sent"
            )
        
        if risk_level == RiskLevel.HIGH and self.block_mode:
            logger.warning(f"Blocking high-risk message: {detected}")
            return SafetyResult(
                is_safe=False,
                risk_level=risk_level,
                original_message=message,
                safe_message="",
                detected_phrases=[d[0] for d in detected],
                action_taken="blocked"
            )
        
        # Rewrite to safe version
        safe_message = self.rewrite_to_safe(message)
        safe_message = self.add_positioning_if_needed(safe_message)
        
        logger.info(f"Rewrote message from risk level {risk_level.value}")
        
        return SafetyResult(
            is_safe=True,
            risk_level=risk_level,
            original_message=message,
            safe_message=safe_message,
            detected_phrases=[d[0] for d in detected],
            action_taken="rewritten"
        )
    
    def validate_for_sending(self, message: str) -> Tuple[bool, str]:
        """
        Validate a message and return whether it's safe to send.
        
        Args:
            message: Message to validate
            
        Returns:
            Tuple of (is_safe, processed_message)
        """
        result = self.check_message(message)
        
        if result.is_safe:
            return True, result.safe_message
        else:
            return False, ""


# ============================================================================
# MESSAGE SAFETY WRAPPER
# ============================================================================

class MessageSafetyWrapper:
    """
    Wrapper that adds safety filtering to message generation.
    
    This class wraps message generation and applies safety checks
    to all outgoing messages.
    """
    
    def __init__(self, message_generator, block_mode: bool = False):
        """
        Initialize the safety wrapper.
        
        Args:
            message_generator: The underlying message generator to wrap
            block_mode: If True, block high-risk messages
        """
        self.message_generator = message_generator
        self.safety_filter = SLAISafetyFilter(block_mode=block_mode)
        logger.info("MessageSafetyWrapper initialized")
    
    def generate_safe_connection_message(self, *args, **kwargs) -> Tuple[str, SafetyResult]:
        """
        Generate a safe connection message.
        
        Returns:
            Tuple of (safe_message_content, SafetyResult)
        """
        # Generate the message using underlying generator
        message = self.message_generator.generate_connection_message(*args, **kwargs)
        
        # Apply safety filter
        result = self.safety_filter.check_message(message.content)
        
        return result.safe_message, result
    
    def generate_safe_followup_message(self, *args, **kwargs) -> Tuple[str, SafetyResult]:
        """
        Generate a safe followup message.
        
        Returns:
            Tuple of (safe_message_content, SafetyResult)
        """
        # Generate the message using underlying generator
        message = self.message_generator.generate_followup_message(*args, **kwargs)
        
        # Apply safety filter
        result = self.safety_filter.check_message(message.content)
        
        return result.safe_message, result
    
    def generate_safe_direct_outreach(self, *args, **kwargs) -> Tuple[str, SafetyResult]:
        """
        Generate a safe direct outreach message.
        
        Returns:
            Tuple of (safe_message_content, SafetyResult)
        """
        # Generate the message using underlying generator
        message = self.message_generator.generate_direct_outreach(*args, **kwargs)
        
        # Apply safety filter
        result = self.safety_filter.check_message(message.content)
        
        return result.safe_message, result
    
    def validate_message(self, message: str) -> SafetyResult:
        """
        Validate any message for safety.
        
        Args:
            message: Message text to validate
            
        Returns:
            SafetyResult with analysis
        """
        return self.safety_filter.check_message(message)


# ============================================================================
# UTILITY FUNCTIONS
# ============================================================================

def get_slai_definition() -> str:
    """Get the official SLAI definition."""
    return SLAI_DEFINITION


def get_safe_positioning() -> List[str]:
    """Get the list of safe positioning statements."""
    return POSITIONING_STATEMENTS.copy()


def is_phrase_blocked(phrase: str) -> bool:
    """
    Check if a phrase is in the block list.
    
    Args:
        phrase: Phrase to check
        
    Returns:
        True if phrase is blocked
    """
    phrase_lower = phrase.lower()
    return any(phrase_lower in bp for bp in BLOCK_PHRASES)


# ============================================================================
# EXPORTS
# ============================================================================

__all__ = [
    "RiskLevel",
    "SafetyResult",
    "SLAISafetyFilter",
    "MessageSafetyWrapper",
    "get_slai_definition",
    "get_safe_positioning",
    "is_phrase_blocked",
    "SLAI_DEFINITION",
    "POSITIONING_STATEMENTS",
    "BLOCK_PHRASES",
    "SAFE_REPLACEMENTS",
]


# Add random import at module level for positioning selection
import random
