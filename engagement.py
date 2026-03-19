"""
Engagement Decision Engine for Saudi LinkedIn Autonomous Intelligence System.

This module determines what actions to take on leads based on:
- Lead tier and score
- Engagement history
- Rate limits (comments, likes, connections, messages)

CRITICAL: Only acts on Strategic Elite (85+) and High Value (70-84) profiles.
"""

import logging
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import Enum

from config import (
    MAX_COMMENTS_PER_RUN,
    MAX_LIKES_PER_RUN,
    MAX_CONNECTIONS_PER_RUN,
    MAX_MESSAGES_PER_RUN,
    COMMENT_COOLDOWN_DAYS,
    LIKE_COOLDOWN_DAYS,
    SCORE_STRATEGIC_ELITE,
    SCORE_HIGH_VALUE,
)

logger = logging.getLogger(__name__)


# ============================================================================
# ENGAGEMENT FILTERS
# ============================================================================

class EngagementFilter:
    """
    Filters engagement based on lead score tier.
    
    Only allows engagement with:
    - Strategic Elite: Score >= 85
    - High Value: Score 70-84
    
    Ignores observe tier (score < 70)
    """
    
    @staticmethod
    def is_engageable(lead_tier: str, lead_score: float) -> bool:
        """
        Check if a lead is engageable based on tier and score.
        
        Args:
            lead_tier: Lead tier (strategic_elite, high_value, observe)
            lead_score: Lead score (0-100)
            
        Returns:
            True if lead should be engaged
        """
        if lead_tier == "strategic_elite" or lead_score >= SCORE_STRATEGIC_ELITE:
            return True
        if lead_tier == "high_value" or lead_score >= SCORE_HIGH_VALUE:
            return True
        return False
    
    @staticmethod
    def get_engagement_priority(lead_tier: str) -> int:
        """
        Get engagement priority for a tier.
        
        Args:
            lead_tier: Lead tier
            
        Returns:
            Priority (higher = more important)
        """
        priorities = {
            "strategic_elite": 10,
            "high_value": 5,
            "observe": 0,
        }
        return priorities.get(lead_tier, 0)


# ============================================================================
# ENGAGEMENT ACTIONS
# ============================================================================

class EngagementAction(Enum):
    """Types of engagement actions."""
    IGNORE = "ignore"
    LIKE = "like"
    COMMENT = "comment"
    CONNECT = "connect"
    MESSAGE = "message"
    PRIORITY_CONNECT = "priority_connect"
    PRIORITY_MESSAGE = "priority_message"


@dataclass
class EngagementDecision:
    """Represents an engagement decision."""
    action: EngagementAction
    reason: str
    priority: int  # 1-10, higher = more important
    target_id: str
    target_type: str  # profile, post
    details: Optional[Dict] = None


# ============================================================================
# ENGAGEMENT LIMITS TRACKER
# ============================================================================

class EngagementLimits:
    """
    Tracks engagement limits and enforces them.
    
    Strict limits enforced:
    - Comments: 1 every 3 days (MAX_COMMENTS_PER_RUN = 1)
    - Likes: 3 per day (MAX_LIKES_PER_RUN = 3)
    - Connections: 15 per run
    - Messages: 8 per run
    
    Only Strategic Elite (85+) and High Value (70-84) leads are engaged.
    """
    
    # Comment quality threshold
    COMMENT_QUALITY_THRESHOLD = 0.7
    
    def __init__(
        self,
        max_comments: int = MAX_COMMENTS_PER_RUN,
        max_likes: int = MAX_LIKES_PER_RUN,
        max_connections: int = MAX_CONNECTIONS_PER_RUN,
        max_messages: int = MAX_MESSAGES_PER_RUN,
        comment_cooldown_days: int = COMMENT_COOLDOWN_DAYS,
        like_cooldown_days: int = LIKE_COOLDOWN_DAYS,
    ):
        """
        Initialize engagement limits.
        
        Args:
            max_comments: Max comments per run (default: 1)
            max_likes: Max likes per run (default: 3)
            max_connections: Max connections per run
            max_messages: Max messages per run
            comment_cooldown_days: Days between comments (default: 3)
            like_cooldown_days: Days between likes (default: 1)
        """
        self.max_comments = max_comments
        self.max_likes = max_likes
        self.max_connections = max_connections
        self.max_messages = max_messages
        self.comment_cooldown_days = comment_cooldown_days
        self.like_cooldown_days = like_cooldown_days
        
        # Current run counters
        self.comments_used: int = 0
        self.likes_used: int = 0
        self.connections_used: int = 0
        self.messages_used: int = 0
        
        # Last engagement timestamps
        self.last_comment: Optional[datetime] = None
        self.last_like: Optional[datetime] = None
        
        # Track daily likes
        self._daily_likes: List[datetime] = []
        self._daily_comments: List[datetime] = []
        
        logger.info("EngagementLimits initialized with strict limits:")
        logger.info(f"  - Max likes per run: {max_likes}")
        logger.info(f"  - Max comments per run: {max_comments} (every {comment_cooldown_days} days)")
    
    def can_comment(self) -> bool:
        """Check if we can still comment."""
        # Check run limit
        if self.comments_used >= self.max_comments:
            return False
        
        # Check cooldown
        if self.last_comment:
            days_since = (datetime.utcnow() - self.last_comment).days
            if days_since < self.comment_cooldown_days:
                return False
        
        return True
    
    def can_like(self) -> bool:
        """Check if we can still like."""
        # Check run limit
        if self.likes_used >= self.max_likes:
            return False
        
        # Check daily limit (3 per day)
        today = datetime.utcnow().date()
        daily_likes = [d for d in self._daily_likes if d.date() == today]
        if len(daily_likes) >= 3:
            logger.info(f"Daily like limit reached: {len(daily_likes)}/3")
            return False
        
        return True
    
    def can_connect(self) -> bool:
        """Check if we can still send connections."""
        return self.connections_used < self.max_connections
    
    def can_message(self) -> bool:
        """Check if we can still send messages."""
        return self.messages_used < self.max_messages
    
    def use_comment(self):
        """Record a comment action."""
        self.comments_used += 1
        self.last_comment = datetime.utcnow()
        self._daily_comments.append(datetime.utcnow())
    
    def use_like(self):
        """Record a like action."""
        self.likes_used += 1
        self.last_like = datetime.utcnow()
        self._daily_likes.append(datetime.utcnow())
    
    def use_connection(self):
        """Record a connection action."""
        self.connections_used += 1
    
    def use_message(self):
        """Record a message action."""
        self.messages_used += 1
    
    def get_status(self) -> Dict:
        """Get current limit status."""
        today = datetime.utcnow().date()
        daily_likes = len([d for d in self._daily_likes if d.date() == today])
        daily_comments = len([d for d in self._daily_comments if d.date() == today])
        
        return {
            "comments": {
                "used": self.comments_used,
                "remaining": self.max_comments - self.comments_used,
                "can_comment": self.can_comment(),
                "daily_used": daily_comments,
            },
            "likes": {
                "used": self.likes_used,
                "remaining": self.max_likes - self.likes_used,
                "can_like": self.can_like(),
                "daily_used": daily_likes,
                "daily_limit": 3,
            },
            "connections": {
                "used": self.connections_used,
                "remaining": self.max_connections - self.connections_used,
                "can_connect": self.can_connect(),
            },
            "messages": {
                "used": self.messages_used,
                "remaining": self.max_messages - self.messages_used,
                "can_message": self.can_message(),
            },
        }
    
    def reset(self):
        """Reset counters for a new run."""
        self.comments_used = 0
        self.likes_used = 0
        self.connections_used = 0
        self.messages_used = 0
        logger.info("Engagement limits reset for new run")
    
    def should_fallback_to_like(self, comment_quality: float) -> bool:
        """
        Check if we should fallback to a like instead of commenting.
        
        Args:
            comment_quality: Quality score of the comment (0-1)
            
        Returns:
            True if should fallback to like
        """
        return comment_quality < self.COMMENT_QUALITY_THRESHOLD


# ============================================================================
# ENGAGEMENT DECISION ENGINE
# ============================================================================

class EngagementEngine:
    """
    Determines what engagement actions to take on leads.
    
    Makes decisions based on:
    - Lead tier (strategic_elite, high_value, observe)
    - Engagement history
    - Current rate limits
    """
    
    def __init__(self, limits: Optional[EngagementLimits] = None):
        """
        Initialize the engagement engine.
        
        Args:
            limits: Engagement limits tracker
        """
        self.limits = limits or EngagementLimits()
        
        logger.info("EngagementEngine initialized")
    
    def decide_engagement(
        self,
        lead_tier: str,
        lead_score: float,
        engagement_count: int,
        last_engaged: Optional[str] = None,
        connection_status: str = "not_connected",
    ) -> EngagementDecision:
        """
        Decide what engagement action to take for a lead.
        
        Args:
            lead_tier: Lead tier (strategic_elite, high_value, observe)
            lead_score: Lead score (0-100)
            engagement_count: Number of previous engagements
            last_engaged: ISO timestamp of last engagement
            connection_status: Connection status (not_connected, connected, pending)
            
        Returns:
            EngagementDecision object
        """
        # Parse last engaged
        last_engaged_dt = None
        if last_engaged:
            try:
                last_engaged_dt = datetime.fromisoformat(last_engaged.replace("Z", "+00:00"))
            except ValueError:
                pass
        
        # STRATEGIC ELITE - Highest priority
        if lead_tier == "strategic_elite":
            return self._handle_strategic_elite(
                lead_score,
                engagement_count,
                last_engaged_dt,
                connection_status,
            )
        
        # HIGH VALUE - Standard priority
        elif lead_tier == "high_value":
            return self._handle_high_value(
                lead_score,
                engagement_count,
                last_engaged_dt,
                connection_status,
            )
        
        # OBSERVE - Lowest priority
        else:
            return self._handle_observe(
                lead_score,
                engagement_count,
                connection_status,
            )
    
    def _handle_strategic_elite(
        self,
        score: float,
        engagement_count: int,
        last_engaged: Optional[datetime],
        connection_status: str,
    ) -> EngagementDecision:
        """Handle engagement for strategic elite leads."""
        
        # Not connected yet - prioritize connection
        if connection_status == "not_connected":
            if self.limits.can_connect():
                self.limits.use_connection()
                return EngagementDecision(
                    action=EngagementAction.CONNECT,
                    reason="Strategic elite lead - priority connection",
                    priority=10,
                    target_id="",
                    target_type="profile",
                    details={"tier": "strategic_elite", "score": score},
                )
            elif self.limits.can_message():
                self.limits.use_message()
                return EngagementDecision(
                    action=EngagementAction.PRIORITY_MESSAGE,
                    reason="Strategic elite lead - send message since can't connect",
                    priority=9,
                    target_id="",
                    target_type="profile",
                )
        
        # Already connected - send message
        if connection_status == "connected":
            # Check if we should follow up
            if last_engaged:
                days_since = (datetime.utcnow() - last_engaged.replace(tzinfo=None)).days
                if days_since > 7 and self.limits.can_message():
                    self.limits.use_message()
                    return EngagementDecision(
                        action=EngagementAction.PRIORITY_MESSAGE,
                        reason=f"Strategic elite - followup after {days_since} days",
                        priority=8,
                        target_id="",
                        target_type="profile",
                    )
            
            # No recent engagement, just connect
            if engagement_count == 0 and self.limits.can_message():
                self.limits.use_message()
                return EngagementDecision(
                    action=EngagementAction.PRIORITY_MESSAGE,
                    reason="Strategic elite - direct message after connection",
                    priority=8,
                    target_id="",
                    target_type="profile",
                )
        
        # Rate limited
        return EngagementDecision(
            action=EngagementAction.IGNORE,
            reason="Rate limited for strategic elite lead",
            priority=1,
            target_id="",
            target_type="profile",
        )
    
    def _handle_high_value(
        self,
        score: float,
        engagement_count: int,
        last_engaged: Optional[datetime],
        connection_status: str,
    ) -> EngagementDecision:
        """Handle engagement for high value leads."""
        
        # Not connected - try to connect
        if connection_status == "not_connected":
            if self.limits.can_connect():
                self.limits.use_connection()
                return EngagementDecision(
                    action=EngagementAction.CONNECT,
                    reason="High value lead - send connection",
                    priority=6,
                    target_id="",
                    target_type="profile",
                    details={"tier": "high_value", "score": score},
                )
        
        # Connected - maybe engage more
        if connection_status == "connected" and engagement_count > 2:
            # Consider commenting on posts
            if self.limits.can_comment():
                self.limits.use_comment()
                return EngagementDecision(
                    action=EngagementAction.COMMENT,
                    reason="High value lead - engage with comment",
                    priority=5,
                    target_id="",
                    target_type="post",
                )
        
        # Default to ignore for high value if rate limited
        return EngagementDecision(
            action=EngagementAction.IGNORE,
            reason="High value lead - waiting for next cycle",
            priority=2,
            target_id="",
            target_type="profile",
        )
    
    def _handle_observe(
        self,
        score: float,
        engagement_count: int,
        connection_status: str,
    ) -> EngagementDecision:
        """Handle engagement for observe tier leads."""
        
        # Only engage if not connected and have capacity
        if connection_status == "not_connected" and engagement_count == 0:
            if self.limits.can_connect():
                self.limits.use_connection()
                return EngagementDecision(
                    action=EngagementAction.CONNECT,
                    reason="Observe tier - standard connection",
                    priority=3,
                    target_id="",
                    target_type="profile",
                    details={"tier": "observe", "score": score},
                )
        
        # Otherwise ignore observe tier leads
        return EngagementDecision(
            action=EngagementAction.IGNORE,
            reason="Observe tier - not a priority",
            priority=0,
            target_id="",
            target_type="profile",
        )
    
    def decide_post_engagement(
        self,
        post_author_tier: str,
        post_content: str,
    ) -> EngagementDecision:
        """
        Decide engagement action for a post.
        
        Args:
            post_author_tier: Author's lead tier
            post_content: Post text content
            
        Returns:
            EngagementDecision for post
        """
        # Strategic elite posts - prioritize engagement
        if post_author_tier == "strategic_elite":
            if self.limits.can_comment():
                self.limits.use_comment()
                return EngagementDecision(
                    action=EngagementAction.COMMENT,
                    reason="Comment on strategic elite post",
                    priority=8,
                    target_id="",
                    target_type="post",
                )
            elif self.limits.can_like():
                self.limits.use_like()
                return EngagementDecision(
                    action=EngagementAction.LIKE,
                    reason="Like strategic elite post",
                    priority=7,
                    target_id="",
                    target_type="post",
                )
        
        # High value posts
        elif post_author_tier == "high_value":
            if self.limits.can_like():
                self.limits.use_like()
                return EngagementDecision(
                    action=EngagementAction.LIKE,
                    reason="Like high value post",
                    priority=5,
                    target_id="",
                    target_type="post",
                )
        
        # Observe tier - ignore
        return EngagementDecision(
            action=EngagementAction.IGNORE,
            reason="Ignore observe tier post",
            priority=0,
            target_id="",
            target_type="post",
        )
    
    def batch_decide(
        self,
        leads: List[Dict],
    ) -> List[EngagementDecision]:
        """
        Make engagement decisions for a batch of leads.
        
        Args:
            leads: List of lead dictionaries
            
        Returns:
            List of engagement decisions
        """
        decisions = []
        
        for lead in leads:
            decision = self.decide_engagement(
                lead_tier=lead.get("tier", "observe"),
                lead_score=lead.get("total_score", 0),
                engagement_count=lead.get("engagement_count", 0),
                last_engaged=lead.get("last_engaged"),
                connection_status=lead.get("connection_status", "not_connected"),
            )
            decisions.append(decision)
        
        return decisions


# ============================================================================
# EXPORTS
# ============================================================================

__all__ = [
    "EngagementAction",
    "EngagementDecision",
    "EngagementLimits",
    "EngagementFilter",
    "EngagementEngine",
]
