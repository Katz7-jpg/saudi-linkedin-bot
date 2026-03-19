"""
Adaptive Messaging Module for Saudi LinkedIn Autonomous Intelligence System.

This module handles message generation and delivery for lead engagement,
with templates optimized for Saudi mega-projects market.

SLAI Safety Positioning Protocol: All outgoing messages are filtered through
the SLAI Safety Filter to ensure compliance with insider trading and
confidentiality guidelines.
"""

import random
import logging
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from datetime import datetime

from config import (
    INITIAL_MESSAGE_TEMPLATES,
    FOLLOWUP_MESSAGE_TEMPLATES,
    COMMENT_TEMPLATES,
)
from slai_safety_filter import (
    SLAISafetyFilter,
    MessageSafetyWrapper,
    SafetyResult,
    RiskLevel,
)

logger = logging.getLogger(__name__)


# ============================================================================
# MESSAGE TYPES
# ============================================================================

@dataclass
class Message:
    """Represents a message to be sent."""
    recipient_id: str
    recipient_name: str
    content: str
    message_type: str  # connection_request, followup, outreach
    tier: str  # strategic_elite, high_value, observe
    sent_at: str
    template_used: Optional[str] = None


# ============================================================================
# MESSAGE GENERATOR
# ============================================================================

class MessageGenerator:
    """
    Generates personalized messages for lead engagement.
    
    Uses templates and personalization to create contextually
    appropriate messages for each tier of lead.
    
    SLAI Safety Integration: All generated messages are filtered through
    the SLAI Safety Filter to ensure compliance with safety guidelines.
    """
    
    def __init__(
        self,
        initial_templates: Optional[Dict[str, List[str]]] = None,
        followup_templates: Optional[Dict[str, List[str]]] = None,
        enable_safety_filter: bool = True,
    ):
        """
        Initialize the message generator.
        
        Args:
            initial_templates: Custom initial message templates
            followup_templates: Custom followup message templates
            enable_safety_filter: Enable SLAI safety filtering (default: True)
        """
        self.initial_templates = initial_templates or INITIAL_MESSAGE_TEMPLATES
        self.followup_templates = followup_templates or FOLLOWUP_MESSAGE_TEMPLATES
        self.enable_safety_filter = enable_safety_filter
        
        # Initialize safety filter
        self.safety_filter = SLAISafetyFilter() if enable_safety_filter else None
        
        logger.info(f"MessageGenerator initialized (safety_filter={enable_safety_filter})")
    
    def _apply_safety_filter(self, content: str) -> Tuple[str, SafetyResult]:
        """
        Apply SLAI safety filter to message content.
        
        Args:
            content: Original message content
            
        Returns:
            Tuple of (safe_content, SafetyResult)
        """
        if not self.safety_filter:
            # No safety filter, return original content
            result = SafetyResult(
                is_safe=True,
                risk_level=RiskLevel.LOW,
                original_message=content,
                safe_message=content,
                detected_phrases=[],
                action_taken="sent"
            )
            return content, result
        
        # Apply safety filter
        result = self.safety_filter.check_message(content)
        
        if not result.is_safe:
            logger.warning(f"Message blocked by safety filter: {result.detected_phrases}")
            return "", result
        
        if result.action_taken == "rewritten":
            logger.info(f"Message rewritten by safety filter: {result.detected_phrases}")
        
        return result.safe_message, result
    
    def generate_connection_message(
        self,
        name: str,
        company: str,
        sector: str,
        tier: str,
        custom_variables: Optional[Dict[str, str]] = None,
    ) -> Message:
        """
        Generate a connection request message.
        
        Args:
            name: Recipient's first name
            company: Recipient's company
            sector: Primary sector
            tier: Lead tier
            custom_variables: Additional variables for personalization
            
        Returns:
            Message object
        """
        # Get templates for tier
        templates = self.initial_templates.get(tier, self.initial_templates.get("observe", []))
        
        if not templates:
            templates = self.initial_templates.get("observe", [])
        
        # Select random template
        template = random.choice(templates)
        
        # Prepare variables
        variables = {
            "name": name,
            "company": company,
            "sector": sector,
            "topic": sector,  # Default topic to sector
        }
        
        # Add custom variables
        if custom_variables:
            variables.update(custom_variables)
        
        # Format message
        try:
            content = template.format(**variables)
        except KeyError as e:
            # Fallback if template has unknown variable
            logger.warning(f"Template variable error: {e}, using template as-is")
            content = template
        
        # Apply SLAI safety filter
        safe_content, safety_result = self._apply_safety_filter(content)
        
        # If message was blocked, return empty message
        if not safety_result.is_safe:
            logger.warning(f"Connection message blocked for {name} due to safety concerns")
            message = Message(
                recipient_id="",
                recipient_name=name,
                content="",
                message_type="connection_request",
                tier=tier,
                sent_at=datetime.utcnow().isoformat(),
                template_used=template[:50],
            )
            return message
        
        message = Message(
            recipient_id="",
            recipient_name=name,
            content=safe_content,
            message_type="connection_request",
            tier=tier,
            sent_at=datetime.utcnow().isoformat(),
            template_used=template[:50],
        )
        
        return message
    
    def generate_followup_message(
        self,
        name: str,
        company: str,
        sector: str,
        tier: str,
        topic: Optional[str] = None,
    ) -> Message:
        """
        Generate a followup message.
        
        Args:
            name: Recipient's first name
            company: Recipient's company
            sector: Primary sector
            tier: Lead tier
            topic: Specific topic for followup
            
        Returns:
            Message object
        """
        # Get templates for tier
        templates = self.followup_templates.get(tier, self.followup_templates.get("high_value", []))
        
        if not templates:
            templates = self.followup_templates.get("high_value", [])
        
        # Select random template
        template = random.choice(templates)
        
        # Prepare variables
        variables = {
            "name": name,
            "company": company,
            "sector": sector,
            "topic": topic or sector,
        }
        
        # Format message
        try:
            content = template.format(**variables)
        except KeyError as e:
            logger.warning(f"Template variable error: {e}, using template as-is")
            content = template
        
        # Apply SLAI safety filter
        safe_content, safety_result = self._apply_safety_filter(content)
        
        # If message was blocked, return empty message
        if not safety_result.is_safe:
            logger.warning(f"Followup message blocked for {name} due to safety concerns")
            message = Message(
                recipient_id="",
                recipient_name=name,
                content="",
                message_type="followup",
                tier=tier,
                sent_at=datetime.utcnow().isoformat(),
                template_used=template[:50],
            )
            return message
        
        message = Message(
            recipient_id="",
            recipient_name=name,
            content=safe_content,
            message_type="followup",
            tier=tier,
            sent_at=datetime.utcnow().isoformat(),
            template_used=template[:50],
        )
        
        return message
    
    def generate_direct_outreach(
        self,
        name: str,
        company: str,
        sector: str,
        tier: str,
        context: Optional[str] = None,
    ) -> Message:
        """
        Generate a direct outreach message (for established connections).
        
        Args:
            name: Recipient's first name
            company: Recipient's company
            sector: Primary sector
            tier: Lead tier
            context: Context for the outreach
            
        Returns:
            Message object
        """
        # Create context-specific message
        if tier == "strategic_elite":
            template = (
                f"Dear {name},\n\n"
                f"I noticed your impressive work at {company} in {sector}. "
                f"I'd love to connect and discuss potential synergies in the Saudi market, "
                f"particularly around Vision 2030 initiatives.\n\n"
                f"Would you be open to a brief conversation?"
            )
        elif tier == "high_value":
            template = (
                f"Hi {name},\n\n"
                f"Your work at {company} caught my attention. "
                f"I'm building connections with industry leaders in {sector} "
                f"and would welcome the opportunity to connect.\n\n"
                f"Best regards"
            )
        else:
            template = (
                f"Hi {name},\n\n"
                f"I'd like to connect with you to expand my professional network "
                f"in the {sector} space.\n\n"
                f"Best"
            )
        
        if context:
            template += f"\n\n{context}"
        
        # Apply SLAI safety filter
        safe_content, safety_result = self._apply_safety_filter(template)
        
        # If message was blocked, return empty message
        if not safety_result.is_safe:
            logger.warning(f"Direct outreach blocked for {name} due to safety concerns")
            message = Message(
                recipient_id="",
                recipient_name=name,
                content="",
                message_type="direct_outreach",
                tier=tier,
                sent_at=datetime.utcnow().isoformat(),
                template_used="custom_outreach",
            )
            return message
        
        message = Message(
            recipient_id="",
            recipient_name=name,
            content=safe_content,
            message_type="direct_outreach",
            tier=tier,
            sent_at=datetime.utcnow().isoformat(),
            template_used="custom_outreach",
        )
        
        return message


# ============================================================================
# COMMENT GENERATOR
# ============================================================================

class CommentGenerator:
    """
    Generates contextual comments for post engagement.
    
    SLAI Safety Integration: All generated comments are filtered through
    the SLAI Safety Filter to ensure compliance with safety guidelines.
    """
    
    def __init__(self, templates: Optional[Dict[str, List[str]]] = None, enable_safety_filter: bool = True):
        """
        Initialize the comment generator.
        
        Args:
            templates: Custom comment templates
            enable_safety_filter: Enable SLAI safety filtering (default: True)
        """
        self.templates = templates or COMMENT_TEMPLATES
        self.enable_safety_filter = enable_safety_filter
        self.safety_filter = SLAISafetyFilter() if enable_safety_filter else None
        
        logger.info(f"CommentGenerator initialized (safety_filter={enable_safety_filter})")
    
    def generate_comment(
        self,
        post_text: str,
        author_name: str,
        author_sector: str,
        tier: str,
    ) -> str:
        """
        Generate a contextual comment for a post.
        
        Args:
            post_text: The post content
            author_name: Post author's name
            author_sector: Author's primary sector
            tier: Lead tier of the author
            
        Returns:
            Generated comment text
        """
        # Determine template tier
        template_tier = tier
        if tier not in self.templates:
            template_tier = "tier_a"  # Default fallback
        
        templates = self.templates.get(template_tier, self.templates.get("tier_a", []))
        
        if not templates:
            templates = ["Great insight! Thank you for sharing."]
        
        # Select random template
        template = random.choice(templates)
        
        # Extract topic from post (simple keyword extraction)
        topic = self._extract_topic(post_text, author_sector)
        
        # Format comment
        try:
            comment = template.format(topic=topic)
        except KeyError:
            comment = template
        
        # Apply SLAI safety filter if enabled
        if self.safety_filter:
            result = self.safety_filter.check_message(comment)
            if result.is_safe:
                comment = result.safe_message
            else:
                logger.warning(f"Comment blocked by safety filter: {result.detected_phrases}")
                comment = ""
        
        return comment
    
    def _extract_topic(self, post_text: str, default_topic: str) -> str:
        """
        Extract the main topic from a post.
        
        Args:
            post_text: Post content
            default_topic: Default topic if extraction fails
            
        Returns:
            Extracted topic
        """
        post_lower = post_text.lower()
        
        # Keywords to topic mapping
        topic_keywords = {
            "AI": ["ai", "artificial intelligence", "machine learning", "ml"],
            "digital transformation": ["digital", "transformation", "digital transformation"],
            "sustainability": ["sustainable", "sustainability", "green", "esg"],
            "innovation": ["innovation", "innovative", "innovating"],
            "infrastructure": ["infrastructure", "construction", "development"],
            "automation": ["automation", "automated", "robotics"],
            "smart city": ["smart city", "urban", "city"],
            "energy": ["energy", "renewable", "solar", "power"],
        }
        
        for topic, keywords in topic_keywords.items():
            if any(kw in post_lower for kw in keywords):
                return topic
        
        return default_topic


# ============================================================================
# MESSAGE QUEUE
# ============================================================================

class MessageQueue:
    """
    Manages a queue of messages to be sent.
    
    Tracks message history and enforces sending limits.
    """
    
    def __init__(self, max_per_run: int = 8):
        """
        Initialize the message queue.
        
        Args:
            max_per_run: Maximum messages per run
        """
        self.max_per_run = max_per_run
        self.queue: List[Message] = []
        self.sent_today: int = 0
        
        logger.info(f"MessageQueue initialized with max={max_per_run}")
    
    def add_message(self, message: Message) -> bool:
        """
        Add a message to the queue.
        
        Args:
            message: Message to add
            
        Returns:
            True if added successfully
        """
        if self.sent_today >= self.max_per_run:
            logger.warning("Message queue full for today")
            return False
        
        self.queue.append(message)
        return True
    
    def get_next_message(self) -> Optional[Message]:
        """
        Get the next message from the queue.
        
        Returns:
            Next message or None if queue is empty
        """
        if not self.queue:
            return None
        
        message = self.queue.pop(0)
        self.sent_today += 1
        return message
    
    def queue_size(self) -> int:
        """Get current queue size."""
        return len(self.queue)
    
    def clear_queue(self):
        """Clear all queued messages."""
        self.queue.clear()
    
    def reset_daily_count(self):
        """Reset daily message count."""
        self.sent_today = 0


# ============================================================================
# SAFETY VALIDATION FUNCTIONS
# ============================================================================

def validate_message_safety(message: str) -> SafetyResult:
    """
    Validate a message for safety compliance.
    
    Args:
        message: Message text to validate
        
    Returns:
        SafetyResult with analysis
    """
    filter = SLAISafetyFilter()
    return filter.check_message(message)


def get_slai_definition() -> str:
    """Get the official SLAI definition."""
    from slai_safety_filter import SLAI_DEFINITION
    return SLAI_DEFINITION


# ============================================================================
# EXPORTS
# ============================================================================

__all__ = [
    "Message",
    "MessageGenerator",
    "CommentGenerator",
    "MessageQueue",
    # SLAI Safety exports
    "SLAISafetyFilter",
    "SafetyResult",
    "RiskLevel",
]
