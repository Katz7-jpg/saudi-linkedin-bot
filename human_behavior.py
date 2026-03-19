"""
Human Behavior Engine for Saudi LinkedIn Autonomous Intelligence System.

This module provides human-like behavior simulation to ensure the bot operates
indistinguishably from a real human operator. All actions include realistic
delays, dwell times, and natural action intervals.

Key Features:
- Randomized delays between actions (15-45 seconds minimum)
- Session duration limits (max 20 minutes)
- No batch execution patterns
- Profile reading time simulation
- Natural action intervals
"""

import random
import time
import logging
from typing import Optional, Dict, Any
from datetime import datetime, timedelta, date
from dataclasses import dataclass, field
from enum import Enum

logger = logging.getLogger(__name__)


# ============================================================================
# BEHAVIOR CONFIGURATION
# ============================================================================

class BehaviorConfig:
    """Configuration for human-like behavior patterns."""

    # Minimum delay between actions (seconds)
    MIN_ACTION_DELAY = 15
    MAX_ACTION_DELAY = 45

    # Profile viewing dwell time (seconds)
    MIN_DWELL_TIME = 20
    MAX_DWELL_TIME = 60

    # Session limits
    MAX_SESSION_DURATION_MINUTES = 20
    MAX_ACTIONS_PER_SESSION = 25

    # Daily limits (enforced across all sessions)
    MAX_DAILY_ACTIONS = 30

    # Profile reading time (based on content length)
    READING_TIME_PER_100_CHARS = 3  # seconds per 100 characters

    # Natural variance factors
    DELAY_VARIANCE_FACTOR = 0.3  # 30% variance in delays


# ============================================================================
# SESSION STATE
# ============================================================================

class SessionState(Enum):
    """Session lifecycle states."""
    IDLE = "idle"
    ACTIVE = "active"
    PAUSED = "paused"
    COMPLETED = "completed"
    TERMINATED = "terminated"


@dataclass
class SessionMetrics:
    """Metrics for tracking session behavior."""
    session_start: datetime = field(default_factory=datetime.utcnow)
    session_end: Optional[datetime] = None
    actions_count: int = 0
    total_delay_seconds: float = 0.0
    profile_views: int = 0
    connection_requests: int = 0
    messages_sent: int = 0
    likes_given: int = 0
    comments_made: int = 0
    errors_encountered: int = 0

    def duration_minutes(self) -> float:
        """Get session duration in minutes."""
        end = self.session_end or datetime.utcnow()
        return (end - self.session_start).total_seconds() / 60

    def is_within_limits(self) -> bool:
        """Check if session is within allowed limits."""
        return (
            self.actions_count < BehaviorConfig.MAX_ACTIONS_PER_SESSION
            and self.duration_minutes() < BehaviorConfig.MAX_SESSION_DURATION_MINUTES
        )


# ============================================================================
# HUMAN BEHAVIOR ENGINE
# ============================================================================

class HumanBehaviorEngine:
    """
    Manages human-like behavior patterns for the bot.

    Ensures all actions appear natural and human-like by:
    - Adding randomized delays between actions
    - Simulating profile reading/dwell times
    - Enforcing session limits
    - Tracking daily activity
    """

    def __init__(self):
        """Initialize the human behavior engine."""
        self.session_state = SessionState.IDLE
        self.current_session = SessionMetrics()
        self._daily_action_count = 0
        self._last_action_time: Optional[datetime] = None
        self._last_date: Optional[date] = None

        logger.info("HumanBehaviorEngine initialized")

    def start_session(self) -> bool:
        """
        Start a new session.

        Returns:
            True if session started successfully
        """
        # Reset daily count if new day
        self._check_daily_reset()

        # Check daily limits
        if self._daily_action_count >= BehaviorConfig.MAX_DAILY_ACTIONS:
            logger.warning("Daily action limit reached")
            return False

        # Start session
        self.session_state = SessionState.ACTIVE
        self.current_session = SessionMetrics()
        logger.info(f"Session started at {self.current_session.session_start.isoformat()}")

        return True

    def end_session(self, reason: str = "completed"):
        """
        End the current session.

        Args:
            reason: Reason for ending the session
        """
        self.session_state = SessionState.COMPLETED
        self.current_session.session_end = datetime.utcnow()

        logger.info(
            f"Session ended: {reason}. "
            f"Duration: {self.current_session.duration_minutes():.1f} min, "
            f"Actions: {self.current_session.actions_count}"
        )

    def can_perform_action(self, action_type: str) -> bool:
        """
        Check if an action can be performed.

        Args:
            action_type: Type of action to perform

        Returns:
            True if action is allowed
        """
        # Check session state
        if self.session_state != SessionState.ACTIVE:
            logger.warning(f"Session not active, state: {self.session_state}")
            return False

        # Check session limits
        if not self.current_session.is_within_limits():
            logger.warning("Session limits reached")
            return False

        # Check daily limits
        self._check_daily_reset()
        if self._daily_action_count >= BehaviorConfig.MAX_DAILY_ACTIONS:
            logger.warning("Daily action limit reached")
            return False

        return True

    def wait_before_action(self, action_type: str = "generic") -> float:
        """
        Wait before performing an action to simulate human behavior.

        Args:
            action_type: Type of action about to be performed

        Returns:
            Actual wait time in seconds
        """
        # Calculate base delay based on action type
        if action_type == "view_profile":
            delay = random.uniform(
                BehaviorConfig.MIN_DWELL_TIME,
                BehaviorConfig.MAX_DWELL_TIME
            )
        elif action_type == "connection_request":
            delay = random.uniform(30, 60)  # Longer for connection requests
        elif action_type == "message":
            delay = random.uniform(25, 50)  # Compose time
        elif action_type == "like":
            delay = random.uniform(15, 35)  # Quick like
        elif action_type == "comment":
            delay = random.uniform(40, 90)  # Longer for commenting
        else:
            delay = random.uniform(
                BehaviorConfig.MIN_ACTION_DELAY,
                BehaviorConfig.MAX_ACTION_DELAY
            )

        # Add some variance
        variance = delay * BehaviorConfig.DELAY_VARIANCE_FACTOR
        delay = delay + random.uniform(-variance, variance)

        # Ensure minimum delay
        delay = max(delay, BehaviorConfig.MIN_ACTION_DELAY)

        logger.debug(f"Waiting {delay:.1f}s before {action_type}")
        time.sleep(delay)

        # Update metrics
        self.current_session.total_delay_seconds += delay
        self._last_action_time = datetime.utcnow()

        return delay

    def simulate_profile_reading(self, profile_text: str = "") -> float:
        """
        Simulate time spent reading a profile.

        Args:
            profile_text: Profile content to estimate reading time

        Returns:
            Time spent reading in seconds
        """
        # Calculate reading time based on content length
        content_length = len(profile_text)
        reading_time = (content_length / 100) * BehaviorConfig.READING_TIME_PER_100_CHARS

        # Add minimum dwell time
        reading_time = max(reading_time, BehaviorConfig.MIN_DWELL_TIME)

        # Add random variance
        variance = reading_time * 0.2
        reading_time = reading_time + random.uniform(-variance, variance)

        logger.debug(f"Simulating profile reading: {reading_time:.1f}s")
        time.sleep(reading_time)

        self.current_session.profile_views += 1

        return reading_time

    def record_action(self, action_type: str, success: bool = True):
        """
        Record an action that was performed.

        Args:
            action_type: Type of action performed
            success: Whether the action was successful
        """
        self.current_session.actions_count += 1
        self._daily_action_count += 1

        # Track specific action types
        if action_type == "connection_request":
            self.current_session.connection_requests += 1
        elif action_type == "message":
            self.current_session.messages_sent += 1
        elif action_type == "like":
            self.current_session.likes_given += 1
        elif action_type == "comment":
            self.current_session.comments_made += 1
        elif action_type == "error":
            self.current_session.errors_encountered += 1

        if not success:
            self.current_session.errors_encountered += 1

        logger.debug(f"Action recorded: {action_type}, Total: {self.current_session.actions_count}")

    def get_session_status(self) -> Dict[str, Any]:
        """
        Get current session status.

        Returns:
            Dictionary with session metrics
        """
        return {
            "state": self.session_state.value,
            "duration_minutes": self.current_session.duration_minutes(),
            "actions_count": self.current_session.actions_count,
            "remaining_actions": (
                BehaviorConfig.MAX_ACTIONS_PER_SESSION
                - self.current_session.actions_count
            ),
            "daily_actions": self._daily_action_count,
            "remaining_daily": BehaviorConfig.MAX_DAILY_ACTIONS - self._daily_action_count,
            "profile_views": self.current_session.profile_views,
            "connections_sent": self.current_session.connection_requests,
            "messages_sent": self.current_session.messages_sent,
            "likes_given": self.current_session.likes_given,
            "comments_made": self.current_session.comments_made,
            "errors": self.current_session.errors_encountered,
        }

    def _check_daily_reset(self):
        """Check and reset daily counters if needed."""
        today = datetime.utcnow().date()

        if self._last_date is None or today > self._last_date:
            self._daily_action_count = 0
            self._last_date = today
            logger.info("Daily action counter reset")

    def should_continue_session(self) -> bool:
        """
        Determine if the session should continue.

        Returns:
            True if session should continue
        """
        if self.session_state != SessionState.ACTIVE:
            return False

        # Check error rate
        if self.current_session.actions_count > 0:
            error_rate = (
                self.current_session.errors_encountered
                / self.current_session.actions_count
            )
            if error_rate > 0.3:  # More than 30% errors
                logger.warning(f"High error rate: {error_rate:.1%}")
                return False

        # Check if within limits
        return self.current_session.is_within_limits()


# ============================================================================
# ACTION RANDOMIZER
# ============================================================================

class ActionRandomizer:
    """
    Adds randomness to action selection to avoid patterns.
    """

    def __init__(self):
        """Initialize the action randomizer."""
        self.action_weights = {
            "view_profile": 0.3,
            "connection_request": 0.2,
            "message": 0.15,
            "like": 0.2,
            "comment": 0.1,
            "search": 0.05,
        }
        logger.info("ActionRandomizer initialized")

    def get_next_action(self, available_actions: list) -> Optional[str]:
        """
        Get the next action with weighted randomness.

        Args:
            available_actions: List of available action types

        Returns:
            Selected action or None
        """
        if not available_actions:
            return None

        # Filter weights to available actions
        weights = {
            action: self.action_weights.get(action, 0.1)
            for action in available_actions
        }

        # Normalize weights
        total = sum(weights.values())
        if total == 0:
            return random.choice(available_actions)

        weights = {k: v / total for k, v in weights.items()}

        # Select action
        actions = list(weights.keys())
        probabilities = list(weights.values())

        return random.choices(actions, weights=probabilities, k=1)[0]

    def add_jitter(self, value: float, jitter_percent: float = 0.2) -> float:
        """
        Add random jitter to a value.

        Args:
            value: Original value
            jitter_percent: Percentage of jitter to add

        Returns:
            Value with jitter added
        """
        jitter = value * jitter_percent
        return value + random.uniform(-jitter, jitter)


# ============================================================================
# RATE LIMIT TRACKER
# ============================================================================

class RateLimitTracker:
    """
    Tracks and enforces rate limits across multiple time windows.
    """

    def __init__(self):
        """Initialize the rate limit tracker."""
        self._action_history: Dict[str, list] = {
            "connection": [],
            "message": [],
            "like": [],
            "comment": [],
        }

        # Rate limits
        self.limits = {
            "connection": {"per_hour": 15, "per_day": 50},
            "message": {"per_hour": 10, "per_day": 25},
            "like": {"per_hour": 20, "per_day": 50},
            "comment": {"per_hour": 5, "per_day": 10},
        }

        logger.info("RateLimitTracker initialized")

    def can_perform(self, action_type: str) -> bool:
        """
        Check if action is within rate limits.

        Args:
            action_type: Type of action

        Returns:
            True if action is allowed
        """
        if action_type not in self._action_history:
            return False

        now = datetime.utcnow()
        history = self._action_history[action_type]

        # Check per-hour limit
        hour_ago = now - timedelta(hours=1)
        hourly_count = sum(1 for t in history if t > hour_ago)

        if hourly_count >= self.limits[action_type]["per_hour"]:
            logger.warning(f"Hourly limit reached for {action_type}")
            return False

        # Check per-day limit
        day_ago = now - timedelta(days=1)
        daily_count = sum(1 for t in history if t > day_ago)

        if daily_count >= self.limits[action_type]["per_day"]:
            logger.warning(f"Daily limit reached for {action_type}")
            return False

        return True

    def record_action(self, action_type: str):
        """
        Record an action for rate limiting.

        Args:
            action_type: Type of action performed
        """
        if action_type in self._action_history:
            self._action_history[action_type].append(datetime.utcnow())

            # Clean old history (older than 24 hours)
            cutoff = datetime.utcnow() - timedelta(days=1)
            self._action_history[action_type] = [
                t for t in self._action_history[action_type]
                if t > cutoff
            ]

    def get_limits_status(self) -> Dict[str, Dict]:
        """
        Get current limits status.

        Returns:
            Dictionary with limit status for each action type
        """
        now = datetime.utcnow()
        status = {}

        for action_type, history in self._action_history.items():
            hour_ago = now - timedelta(hours=1)
            daily_cutoff = now - timedelta(days=1)

            hourly_count = sum(1 for t in history if t > hour_ago)
            daily_count = sum(1 for t in history if t > daily_cutoff)

            status[action_type] = {
                "hourly": {
                    "used": hourly_count,
                    "limit": self.limits[action_type]["per_hour"],
                    "remaining": self.limits[action_type]["per_hour"] - hourly_count,
                },
                "daily": {
                    "used": daily_count,
                    "limit": self.limits[action_type]["per_day"],
                    "remaining": self.limits[action_type]["per_day"] - daily_count,
                },
            }

        return status


# ============================================================================
# EXPORTS
# ============================================================================

__all__ = [
    "BehaviorConfig",
    "SessionState",
    "SessionMetrics",
    "HumanBehaviorEngine",
    "ActionRandomizer",
    "RateLimitTracker",
]
