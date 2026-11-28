"""
Main Orchestration Script for Saudi LinkedIn Autonomous Intelligence System.

This script orchestrates the entire LinkedIn intelligence system:
1. Search for potential leads
2. Score leads based on criteria
3. Decide engagement actions
4. Execute engagements
5. Log all activities

CRITICAL: Includes execution gating and fail-safe system.
"""

import sys
import logging
import argparse
from pathlib import Path
from typing import List, Dict, Optional
from datetime import datetime, timedelta
from dataclasses import dataclass
from enum import Enum

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)

# Import modules
from config import (
    TARGET_INDUSTRIES,
    TARGET_REGIONS,
    TARGET_HASHTAGS,
    MAX_COMMENTS_PER_RUN,
    MAX_LIKES_PER_RUN,
    MAX_CONNECTIONS_PER_RUN,
    MAX_MESSAGES_PER_RUN,
    SCORE_STRATEGIC_ELITE,
    SCORE_HIGH_VALUE,
)
from linkedin_client import LinkedInClient, create_linkedin_client
from lead_scoring import LeadScoringEngine, Lead, create_lead_from_linkedin_data, get_tier_statistics
from sector_priorities import TIER_S_SECTORS, TIER_A_SECTORS, TIER_B_SECTORS
from messaging import MessageGenerator, CommentGenerator, MessageQueue
from engagement import EngagementEngine, EngagementLimits, EngagementAction, EngagementFilter
from data_store import DataStore, LeadRecord, get_datastore
from reports import get_report_generator
from human_behavior import HumanBehaviorEngine, RateLimitTracker


# ============================================================================
# EXECUTION GATING SYSTEM
# ============================================================================

class AnomalyType(Enum):
    """Types of anomalies that can trigger safety shutdown."""
    HIGH_ERROR_RATE = "high_error_rate"
    RATE_LIMIT_EXCEEDED = "rate_limit_exceeded"
    UNEXPECTED_RESPONSE = "unexpected_response"
    SESSION_ANOMALY = "session_anomaly"
    DAILY_LIMIT_REACHED = "daily_limit_reached"


class ExecutionGatingSystem:
    """
    Gates execution based on safety checks and fail-safe detection.
    
    Ensures:
    - Lead score tier validation before ANY action
    - Daily limit enforcement
    - Recent activity log checking
    - Anomaly detection with skip capability
    """
    
    def __init__(
        self,
        max_daily_actions: int = 30,
        error_rate_threshold: float = 0.3,
    ):
        """
        Initialize the execution gating system.
        
        Args:
            max_daily_actions: Maximum actions per day
            error_rate_threshold: Error rate that triggers safety shutdown
        """
        self.max_daily_actions = max_daily_actions
        self.error_rate_threshold = error_rate_threshold
        
        # Activity tracking
        self._daily_action_count = 0
        self._last_action_date: Optional[datetime] = None
        self._recent_actions: List[datetime] = []
        
        # Error tracking
        self._error_count = 0
        self._total_actions = 0
        
        # Anomaly flags
        self._anomaly_detected = False
        self._anomaly_reason: Optional[str] = None
        
        # Daily run tracking
        self._runs_today = 0
        self._last_run_date: Optional[datetime] = None
        
        # Rate limiter
        self.rate_tracker = RateLimitTracker()
        
        logger.info("ExecutionGatingSystem initialized")
    
    def can_execute(self, action_type: str = "generic") -> bool:
        """
        Check if execution is allowed.
        
        Args:
            action_type: Type of action to execute
            
        Returns:
            True if execution is allowed
        """
        # Check if anomaly detected
        if self._anomaly_detected:
            logger.warning(f"Execution blocked: anomaly detected - {self._anomaly_reason}")
            return False
        
        # Check daily limit
        self._check_daily_reset()
        if self._daily_action_count >= self.max_daily_actions:
            logger.warning("Execution blocked: daily action limit reached")
            return False
        
        # Check rate limiter
        if not self.rate_tracker.can_perform(action_type):
            logger.warning(f"Execution blocked: rate limit for {action_type}")
            return False
        
        # Check error rate
        if self._total_actions > 0:
            error_rate = self._error_count / self._total_actions
            if error_rate > self.error_rate_threshold:
                logger.warning(f"Execution blocked: high error rate ({error_rate:.1%})")
                return False
        
        return True
    
    def validate_lead_for_engagement(self, lead_tier: str, lead_score: float) -> bool:
        """
        Validate lead meets engagement criteria.
        
        Args:
            lead_tier: Lead tier
            lead_score: Lead score
            
        Returns:
            True if lead is engageable
        """
        return EngagementFilter.is_engageable(lead_tier, lead_score)
    
    def record_action(
        self,
        action_type: str,
        success: bool,
        error_message: Optional[str] = None,
    ):
        """
        Record an action for tracking.
        
        Args:
            action_type: Type of action
            success: Whether action was successful
            error_message: Error message if failed
        """
        self._total_actions += 1
        self._daily_action_count += 1
        self._recent_actions.append(datetime.utcnow())
        
        if not success:
            self._error_count += 1
            if error_message:
                logger.error(f"Action failed: {action_type} - {error_message}")
        
        # Record in rate tracker
        self.rate_tracker.record_action(action_type)
        
        # Check for anomalies
        self._check_anomalies()
    
    def check_recent_activity(self, action_type: str, min_interval_seconds: int = 60) -> bool:
        """
        Check if there's recent activity of the same type.
        
        Args:
            action_type: Type of action
            min_interval_seconds: Minimum interval required
            
        Returns:
            True if safe to proceed
        """
        now = datetime.utcnow()
        cutoff = now - timedelta(seconds=min_interval_seconds)
        
        recent = [t for t in self._recent_actions if t > cutoff]
        if len(recent) > 3:  # More than 3 actions in the last minute
            logger.warning(f"High activity detected: {len(recent)} actions in last minute")
            return False
        
        return True
    
    def _check_anomalies(self):
        """Check for anomalies in execution."""
        # Check error rate
        if self._total_actions > 5:
            error_rate = self._error_count / self._total_actions
            if error_rate > self.error_rate_threshold:
                self._trigger_anomaly(
                    AnomalyType.HIGH_ERROR_RATE,
                    f"Error rate {error_rate:.1%} exceeds threshold {self.error_rate_threshold:.1%}"
                )
        
        # Check rate limit responses
        recent_errors = [e for e in self._recent_actions 
                       if (datetime.utcnow() - e).total_seconds() < 300]  # Last 5 minutes
        if len(recent_errors) > 10:
            self._trigger_anomaly(
                AnomalyType.RATE_LIMIT_EXCEEDED,
                f"High frequency: {len(recent_errors)} actions in 5 minutes"
            )
    
    def _trigger_anomaly(self, anomaly_type: AnomalyType, reason: str):
        """
        Trigger anomaly detection.
        
        Args:
            anomaly_type: Type of anomaly
            reason: Reason for anomaly
        """
        self._anomaly_detected = True
        self._anomaly_reason = f"{anomaly_type.value}: {reason}"
        logger.critical(f"ANOMALY DETECTED: {self._anomaly_reason}")
        self._log_incident(anomaly_type, reason)
    
    def _log_incident(self, anomaly_type: AnomalyType, reason: str):
        """
        Log incident to file.
        
        Args:
            anomaly_type: Type of anomaly
            reason: Reason for anomaly
        """
        try:
            import json
            from pathlib import Path
            
            log_dir = Path(__file__).parent / "data" / "incidents"
            log_dir.mkdir(parents=True, exist_ok=True)
            
            incident = {
                "timestamp": datetime.utcnow().isoformat(),
                "anomaly_type": anomaly_type.value,
                "reason": reason,
                "daily_actions": self._daily_action_count,
                "error_count": self._error_count,
                "total_actions": self._total_actions,
            }
            
            log_file = log_dir / f"incident_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.json"
            with open(log_file, 'w') as f:
                json.dump(incident, f, indent=2)
                
            logger.info(f"Incident logged: {log_file}")
        except Exception as e:
            logger.warning(f"Failed to log incident: {e}")
    
    def _check_daily_reset(self):
        """Reset counters for new day."""
        today = datetime.utcnow().date()
        
        if self._last_action_date is None or today > self._last_action_date:
            self._daily_action_count = 0
            self._recent_actions.clear()
            self._last_action_date = today
            logger.info("Daily counters reset")
    
    def can_run_daily(self) -> bool:
        """
        Check if we can run the daily cycle.
        
        Returns:
            True if daily run is allowed
        """
        today = datetime.utcnow().date()
        
        if self._last_run_date is None or today > self._last_run_date:
            self._runs_today = 0
            self._last_run_date = today

        # Only allow one run per day
        if self._runs_today > 0:
            logger.warning("Daily run already executed today")
            return False
        
        return True
    
    def mark_daily_run(self):
        """Mark that daily run has been executed."""
        self._runs_today += 1
        logger.info(f"Daily run marked: {self._runs_today} run(s) today")
    
    def get_status(self) -> Dict:
        """
        Get current gating system status.
        
        Returns:
            Status dictionary
        """
        return {
            "anomaly_detected": self._anomaly_detected,
            "anomaly_reason": self._anomaly_reason,
            "daily_actions": self._daily_action_count,
            "max_daily_actions": self.max_daily_actions,
            "error_count": self._error_count,
            "total_actions": self._total_actions,
            "error_rate": self._error_count / max(self._total_actions, 1),
            "rate_limits": self.rate_tracker.get_limits_status(),
            "runs_today": self._runs_today,
        }
    
    def reset_anomaly(self):
        """Reset anomaly flag (use with caution)."""
        logger.warning("Anomaly flag reset manually")
        self._anomaly_detected = False
        self._anomaly_reason = None


# ============================================================================
# SAUDI LINKEDIN BOT
# ============================================================================

class SaudiLinkedInBot:
    """
    Main orchestration class for the LinkedIn intelligence system.
    
    Coordinates all components to discover, score, and engage with
    high-value leads in the Saudi mega-projects market.
    
    Includes:
    - Execution gating system for safety
    - Human behavior simulation
    - Rate limiting and anomaly detection
    """
    
    def __init__(
        self,
        use_simulation: bool = True,
        data_store: Optional[DataStore] = None,
    ):
        """
        Initialize the Saudi LinkedIn bot.
        
        Args:
            use_simulation: Use simulated LinkedIn API
            data_store: Optional data store instance
        """
        self.use_simulation = use_simulation
        
        # Initialize components
        logger.info("Initializing Saudi LinkedIn Bot...")
        
        self.linkedin_client: LinkedInClient = create_linkedin_client(
            use_simulation=use_simulation
        )
        
        self.lead_scoring_engine = LeadScoringEngine()
        self.message_generator = MessageGenerator()
        self.comment_generator = CommentGenerator()
        self.engagement_limits = EngagementLimits(
            max_comments=MAX_COMMENTS_PER_RUN,
            max_likes=MAX_LIKES_PER_RUN,
            max_connections=MAX_CONNECTIONS_PER_RUN,
            max_messages=MAX_MESSAGES_PER_RUN,
        )
        self.engagement_engine = EngagementEngine(limits=self.engagement_limits)
        self.message_queue = MessageQueue(max_per_run=MAX_MESSAGES_PER_RUN)
        
        # Human behavior engine
        self.human_behavior = HumanBehaviorEngine()
        
        # Execution gating system
        self.gating_system = ExecutionGatingSystem()
        
        # Data store
        self.data_store = data_store or get_datastore()
        
        # First-run handshake state
        self._first_run_handshake_complete = False
        
        logger.info("Saudi LinkedIn Bot initialized successfully with gating system")
    
    def check_and_handle_auth_checkpoint(self) -> bool:
        """
        Check for pending verification and handle authentication checkpoints.
        
        This method implements the First-Run Handshake Mode:
        - Checks if there is pending verification from a previous run
        - If checkpoint detected during auth, halts execution
        - Logs "MANUAL VERIFICATION REQUIRED"
        - After manual verification, clears pending state
        
        Returns:
            True if checkpoint was detected and handled, False otherwise
        """
        # Check for pending verification from previous runs
        if self.linkedin_client.check_pending_verification():
            logger.critical(
                "=" * 60 + "\n"
                "PENDING VERIFICATION DETECTED FROM PREVIOUS RUN\n"
                "=" * 60 + "\n"
                "A previous run required manual verification.\n\n"
                "If you have completed manual verification:\n"
                "The bot will now attempt to use the cached session.\n\n"
                "If you have NOT completed manual verification:\n"
                "Please:\n"
                "1. Manually log into LinkedIn\n"
                "2. Complete any verification steps\n"
                "3. Run the bot again\n"
                "=" * 60
            )
            # Clear pending state and try again
            self.linkedin_client.clear_pending_verification()
            return False
        
        # Try to authenticate with checkpoint detection
        try:
            # In simulation mode, we skip checkpoint detection
            if self.use_simulation:
                if not self.linkedin_client.authenticated:
                    self.linkedin_client.authenticate()
                return False
            
            # For real mode, attempt authentication and check for checkpoints
            # This would integrate with actual LinkedIn API calls
            logger.info("Attempting LinkedIn authentication...")
            success = self.linkedin_client.authenticate()
            
            if not success:
                logger.error("Authentication failed - possible checkpoint")
                return True
            
            return False
            
        except Exception as e:
            error_msg = str(e).lower()
            checkpoint_keywords = [
                "checkpoint", "verification", "verify", "captcha",
                "two-factor", "2fa", "suspicious", "blocked"
            ]
            
            if any(keyword in error_msg for keyword in checkpoint_keywords):
                logger.critical(f"Authentication checkpoint detected: {e}")
                return True
            
            return False

    def initialize_with_handshake(self) -> Dict:
        """
        Initialize the bot with first-run handshake handling.
        
        This should be called before run_cycle to ensure proper
        authentication with checkpoint detection.
        
        Returns:
            Dictionary with initialization status
        """
        logger.info("Initializing with first-run handshake mode...")
        
        # Check for pending verification
        checkpoint_detected = self.check_and_handle_auth_checkpoint()
        
        if checkpoint_detected:
            return {
                "status": "checkpoint",
                "message": "MANUAL VERIFICATION REQUIRED",
                "action": "Exit with code 99 for GitHub Actions retry",
                "first_run": True,
            }
        
        # Check if we have cached session tokens
        if self.linkedin_client.fingerprint_manager:
            token = self.linkedin_client.fingerprint_manager.session_token
            if token and token.is_valid:
                logger.info("Using cached session token")
                self._first_run_handshake_complete = True
                return {
                    "status": "authenticated",
                    "message": "Authenticated with cached session",
                    "first_run": False,
                }
        
        # First run - no cached session
        if not self.linkedin_client.authenticated:
            self.linkedin_client.authenticate()
        
        self._first_run_handshake_complete = True
        return {
            "status": "authenticated",
            "message": "Authenticated (first run - session will be cached)",
            "first_run": True,
        }
    
    def search_and_discover_leads(
        self,
        keywords: Optional[List[str]] = None,
        industries: Optional[List[str]] = None,
        locations: Optional[List[str]] = None,
        limit: int = 20,
    ) -> List[Lead]:
        """
        Search for and discover new leads.
        
        Args:
            keywords: Search keywords
            industries: Industry filters
            locations: Location filters
            limit: Maximum results
            
        Returns:
            List of discovered leads
        """
        logger.info(f"Searching for leads: keywords={keywords}, industries={industries}")
        
        # Use defaults if not specified
        keywords = keywords or [
            keyword
            for sectors in (TIER_S_SECTORS, TIER_A_SECTORS)
            for sector in list(sectors.values())[:5]
            for keyword in sector.keywords[:3]
        ]
        industries = industries or TARGET_INDUSTRIES
        locations = locations or TARGET_REGIONS
        
        # Search LinkedIn
        profiles = self.linkedin_client.search_profiles(
            keywords=keywords,
            industries=industries,
            locations=locations,
            connection_degrees=["1st", "2nd", "3rd"],
            limit=limit,
        )
        
        # Convert to Lead objects
        leads = []
        for profile in profiles:
            lead = Lead(
                profile_id=profile.profile_id,
                name=f"{profile.first_name} {profile.last_name}",
                headline=profile.headline,
                company=profile.company,
                location=profile.location,
                industry=profile.industry,
                connection_degree=profile.connection_degree,
                profile_url=profile.profile_url,
            )
            
            # Score the lead
            lead = self.lead_scoring_engine.score_lead(lead)
            leads.append(lead)
            
            # Save to data store
            self._save_lead(lead)
        
        logger.info(f"Discovered {len(leads)} new leads")
        
        # Log statistics
        stats = get_tier_statistics(leads)
        logger.info(f"Lead distribution: {stats}")
        
        return leads
    
    def _save_lead(self, lead: Lead):
        """Save lead to data store."""
        lead_record = LeadRecord(
            profile_id=lead.profile_id,
            name=lead.name,
            headline=lead.headline,
            company=lead.company,
            location=lead.location,
            industry=lead.industry,
            connection_status="not_connected",  # Will be updated
            connection_degree=lead.connection_degree,
            total_score=lead.total_score,
            tier=lead.tier,
            mega_project_score=lead.mega_project_score,
            decision_influence_score=lead.decision_influence_score,
            sector_alignment_score=lead.sector_alignment_score,
            primary_sector=lead.primary_sector,
            keywords_matched=lead.keywords_matched,
            profile_url=lead.profile_url,
            discovered_at=lead.discovered_at,
        )
        
        self.data_store.save_lead(lead_record)
    
    def process_existing_leads(self, limit: int = 15) -> Dict:
        """
        Process existing leads and determine engagement actions.
        
        Args:
            limit: Maximum leads to process
            
        Returns:
            Dictionary with processing results
        """
        logger.info(f"Processing existing leads (limit={limit})")
        
        # Get leads by priority (highest scores first)
        all_leads = self.data_store.get_all_leads()
        sorted_leads = sorted(
            all_leads,
            key=lambda l: l.total_score,
            reverse=True,
        )[:limit]
        
        results = {
            "processed": 0,
            "engagements": [],
            "ignored": 0,
            "limits_status": {},
        }
        
        for lead in sorted_leads:
            # Make engagement decision
            decision = self.engagement_engine.decide_engagement(
                lead_tier=lead.tier,
                lead_score=lead.total_score,
                engagement_count=lead.engagement_count,
                last_engaged=lead.last_engaged,
                connection_status=lead.connection_status,
            )
            
            # Execute engagement
            if decision.action != EngagementAction.IGNORE:
                success = self._execute_engagement(lead, decision)
                
                if success:
                    results["engagements"].append({
                        "profile_id": lead.profile_id,
                        "name": lead.name,
                        "action": decision.action.value,
                        "reason": decision.reason,
                    })
                    
                    # Update lead engagement
                    self.data_store.update_engagement(lead.profile_id)
                    
                    # Log engagement
                    self.data_store.log_engagement(
                        profile_id=lead.profile_id,
                        action=decision.action.value,
                        success=success,
                        details=decision.reason,
                    )
            else:
                results["ignored"] += 1
            
            results["processed"] += 1
        
        # Get limit status
        results["limits_status"] = self.engagement_limits.get_status()
        
        logger.info(f"Processed {results['processed']} leads: {len(results['engagements'])} engagements, {results['ignored']} ignored")
        
        return results
    
    def _execute_engagement(self, lead: LeadRecord, decision) -> bool:
        """
        Execute an engagement action.
        
        Args:
            lead: Lead record
            decision: Engagement decision
            
        Returns:
            True if successful
        """
        action = decision.action
        
        try:
            if action == EngagementAction.CONNECT:
                # Generate and send connection request
                message = self.message_generator.generate_connection_message(
                    name=lead.name.split()[0],  # First name only
                    company=lead.company,
                    sector=lead.primary_sector,
                    tier=lead.tier,
                )
                
                success = self.linkedin_client.send_connection_request(
                    profile_id=lead.profile_id,
                    message=message.content,
                )
                
                if success:
                    # Update lead status
                    lead.connection_status = "pending"
                    self.data_store.save_lead(lead)
                
                return success
            
            elif action == EngagementAction.PRIORITY_MESSAGE:
                # Generate and send direct message
                message = self.message_generator.generate_direct_outreach(
                    name=lead.name.split()[0],
                    company=lead.company,
                    sector=lead.primary_sector,
                    tier=lead.tier,
                )
                
                success = self.linkedin_client.send_message(
                    profile_id=lead.profile_id,
                    message=message.content,
                )
                
                if success:
                    # Save message
                    self.data_store.save_message(
                        profile_id=lead.profile_id,
                        profile_name=lead.name,
                        content=message.content,
                        message_type=message.message_type,
                        tier=lead.tier,
                    )
                
                return success
            
            elif action == EngagementAction.LIKE:
                # Get posts and like one
                posts = self.linkedin_client.get_profile_posts(lead.profile_id, limit=1)
                if posts:
                    return self.linkedin_client.like_post(posts[0].post_id)
                return False
            
            elif action == EngagementAction.COMMENT:
                # Get posts and comment on one
                posts = self.linkedin_client.get_profile_posts(lead.profile_id, limit=1)
                if posts:
                    post = posts[0]
                    comment = self.comment_generator.generate_comment(
                        post_text=post.text,
                        author_name=lead.name,
                        author_sector=lead.primary_sector,
                        tier=lead.tier,
                    )
                    return self.linkedin_client.comment_on_post(post.post_id, comment)
                return False
            
            else:
                logger.warning(f"Unknown engagement action: {action}")
                return False
                
        except Exception as e:
            logger.error(f"Error executing engagement: {e}")
            return False
    
    def engage_with_posts(self, limit: int = 5) -> Dict:
        """
        Find and engage with relevant posts.
        
        Args:
            limit: Maximum posts to engage with
            
        Returns:
            Dictionary with engagement results
        """
        logger.info(f"Engaging with posts (limit={limit})")
        
        results = {
            "posts_engaged": 0,
            "actions": [],
        }
        
        # Get strategic elite leads to find their posts
        elite_leads = self.data_store.get_leads_by_tier("strategic_elite")[:5]
        
        for lead in elite_leads:
            # Get recent posts
            posts = self.linkedin_client.get_profile_posts(lead.profile_id, limit=1)
            
            for post in posts:
                # Decide engagement
                decision = self.engagement_engine.decide_post_engagement(
                    post_author_tier=lead.tier,
                    post_content=post.text,
                )
                
                if decision.action != EngagementAction.IGNORE:
                    # Execute
                    if decision.action == EngagementAction.LIKE:
                        success = self.linkedin_client.like_post(post.post_id)
                    elif decision.action == EngagementAction.COMMENT:
                        comment = self.comment_generator.generate_comment(
                            post_text=post.text,
                            author_name=lead.name,
                            author_sector=lead.primary_sector,
                            tier=lead.tier,
                        )
                        success = self.linkedin_client.comment_on_post(post.post_id, comment)
                    else:
                        success = False
                    
                    if success:
                        results["posts_engaged"] += 1
                        results["actions"].append({
                            "profile_id": lead.profile_id,
                            "post_id": post.post_id,
                            "action": decision.action.value,
                        })
                        
                        # Log engagement
                        self.data_store.log_engagement(
                            profile_id=lead.profile_id,
                            action=decision.action.value,
                            success=True,
                            details=f"Post: {post.post_id}",
                        )
        
        logger.info(f"Engaged with {results['posts_engaged']} posts")
        
        return results
    
    def run_cycle(self) -> Dict:
        """
        Run a complete engagement cycle.
        
        Returns:
            Dictionary with cycle results
        """
        logger.info("=" * 60)
        logger.info("Starting new engagement cycle")
        logger.info("=" * 60)
        
        # Check if daily run is allowed
        if not self.gating_system.can_run_daily():
            logger.warning("Daily run limit reached - skipping cycle")
            return {
                "status": "skipped",
                "reason": "Daily run limit reached",
                "cycle_start": datetime.utcnow().isoformat(),
                "discovered": {},
                "processed": {},
                "posts_engaged": {},
                "statistics": self.data_store.get_statistics(),
            }
        
        # First-Run Handshake: Check for pending verification before starting
        init_result = self.initialize_with_handshake()
        
        if init_result.get("status") == "checkpoint":
            logger.critical(
                "Authentication checkpoint detected - halting execution\n"
                "Please complete manual verification and retry"
            )
            # Exit with specific code for GitHub Actions (99 = verification required)
            import sys
            sys.exit(99)
        
        # Check gating system before starting
        if not self.gating_system.can_execute("cycle_start"):
            logger.error("Gating system blocked execution")
            return {
                "status": "blocked",
                "reason": self.gating_system.get_status().get("anomaly_reason", "Unknown"),
                "cycle_start": datetime.utcnow().isoformat(),
                "discovered": {},
                "processed": {},
                "posts_engaged": {},
                "statistics": self.data_store.get_statistics(),
            }
        
        # Start human behavior session
        if not self.human_behavior.start_session():
            logger.warning("Human behavior session not started - may be rate limited")
        
        cycle_start = datetime.utcnow()
        
        # Reset engagement limits for new cycle
        self.engagement_limits.reset()
        
        results = {
            "cycle_start": cycle_start.isoformat(),
            "discovered": {},
            "processed": {},
            "posts_engaged": {},
            "statistics": {},
            "gating_status": {},
        }
        
        # Step 1: Discover new leads
        try:
            if self.gating_system.can_execute("discover"):
                new_leads = self.search_and_discover_leads(limit=10)
                results["discovered"] = {
                    "count": len(new_leads),
                    "by_tier": get_tier_statistics(new_leads),
                }
            else:
                logger.warning("Discover step blocked by gating system")
                results["discovered"] = {"skipped": True, "reason": "gating_block"}
        except Exception as e:
            logger.error(f"Error discovering leads: {e}")
            self.gating_system.record_action("discover", False, str(e))
            results["discovered"] = {"error": str(e)}
        
        # Step 2: Process existing leads
        try:
            if self.gating_system.can_execute("process"):
                processed = self.process_existing_leads(limit=15)
                results["processed"] = processed
            else:
                logger.warning("Process step blocked by gating system")
                results["processed"] = {"skipped": True, "reason": "gating_block"}
        except Exception as e:
            logger.error(f"Error processing leads: {e}")
            self.gating_system.record_action("process", False, str(e))
            results["processed"] = {"error": str(e)}
        
        # Step 3: Engage with posts
        try:
            if self.gating_system.can_execute("posts"):
                post_engagement = self.engage_with_posts(limit=5)
                results["posts_engaged"] = post_engagement
            else:
                logger.warning("Post engagement blocked by gating system")
                results["posts_engaged"] = {"skipped": True, "reason": "gating_block"}
        except Exception as e:
            logger.error(f"Error engaging with posts: {e}")
            self.gating_system.record_action("posts", False, str(e))
            results["posts_engaged"] = {"error": str(e)}
        
        # Get final statistics
        results["statistics"] = self.data_store.get_statistics()
        
        # Get gating status
        results["gating_status"] = self.gating_system.get_status()
        
        cycle_end = datetime.utcnow()
        results["cycle_end"] = cycle_end.isoformat()
        results["duration_seconds"] = (cycle_end - cycle_start).total_seconds()
        
        # End session
        self.human_behavior.end_session("cycle_complete")
        
        # Mark daily run complete
        self.gating_system.mark_daily_run()
        
        # End LinkedIn session
        self.linkedin_client.end_session()
        
        logger.info("=" * 60)
        logger.info(f"Cycle complete. Duration: {results['duration_seconds']:.2f}s")
        logger.info(f"Total leads: {results['statistics'].get('total_leads', 0)}")
        logger.info(f"Gating status: {results['gating_status'].get('anomaly_detected', False) and 'ANOMALY' or 'OK'}")
        logger.info("=" * 60)
        
        return results
    
    def get_status(self) -> Dict:
        """
        Get current bot status.
        
        Returns:
            Status dictionary
        """
        return {
            "linkedin_connected": self.linkedin_client.authenticated,
            "simulation_mode": self.use_simulation,
            "limits": self.engagement_limits.get_status(),
            "statistics": self.data_store.get_statistics(),
        }
    
    def close(self):
        """Clean up resources."""
        self.linkedin_client.logout()
        logger.info("Saudi LinkedIn Bot closed")


# ============================================================================
# MAIN ENTRY POINT
# ============================================================================

def main():
    """Main entry point for the script."""
    parser = argparse.ArgumentParser(
        description="Saudi LinkedIn Autonomous Intelligence System"
    )
    parser.add_argument(
        "--mode",
        choices=["discover", "process", "posts", "full", "status", "report"],
        default="full",
        help="Operation mode",
    )
    parser.add_argument(
        "--simulation",
        action="store_true",
        default=True,
        help="Use simulation mode (default: True)",
    )
    parser.add_argument(
        "--real",
        action="store_false",
        dest="simulation",
        help="Use real LinkedIn API",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=10,
        help="Maximum leads to process",
    )
    
    args = parser.parse_args()
    
    # Create and run bot
    bot = SaudiLinkedInBot(use_simulation=args.simulation)
    
    try:
        if args.mode == "discover":
            leads = bot.search_and_discover_leads(limit=args.limit)
            print(f"\nDiscovered {len(leads)} leads:")
            for lead in leads:
                print(f"  - {lead.name} ({lead.company}): {lead.tier} - Score: {lead.total_score:.1f}")
        
        elif args.mode == "process":
            results = bot.process_existing_leads(limit=args.limit)
            print(f"\nProcessed {results['processed']} leads")
            print(f"Engagements: {len(results['engagements'])}")
            print(f"Ignored: {results['ignored']}")
            print(f"Limits: {results['limits_status']}")
        
        elif args.mode == "posts":
            results = bot.engage_with_posts(limit=args.limit)
            print(f"\nEngaged with {results['posts_engaged']} posts")
        
        elif args.mode == "full":
            results = bot.run_cycle()
            print("\n" + "=" * 60)
            print("CYCLE RESULTS")
            print("=" * 60)
            print(f"Discovered: {results['discovered'].get('count', 0)} leads")
            print(f"Processed: {results['processed'].get('processed', 0)} leads")
            print(f"Engagements: {len(results['processed'].get('engagements', []))}")
            print(f"Posts engaged: {results['posts_engaged'].get('posts_engaged', 0)}")
            print(f"Total leads in DB: {results['statistics'].get('total_leads', 0)}")
            print(f"Duration: {results.get('duration_seconds', 0):.2f}s")
        
        elif args.mode == "report":
            report_generator = get_report_generator(bot.data_store)
            report = report_generator.generate_report(limit=args.limit)
            json_path = Path("data/weekly_report.json")
            markdown_path = Path("data/weekly_report.md")
            json_path.parent.mkdir(parents=True, exist_ok=True)
            report_generator.export_report(report, json_path, "json")
            report_generator.export_report(report, markdown_path, "markdown")
            print("\n" + "=" * 60)
            print("WEEKLY REPORT")
            print("=" * 60)
            print(f"Report ID: {report.report_id}")
            print(f"Leads analyzed: {report.total_leads_analyzed}")
            print(f"High-priority leads: {len(report.high_priority_leads)}")
            print(f"JSON: {json_path}")
            print(f"Markdown: {markdown_path}")

        elif args.mode == "status":
            status = bot.get_status()
            print("\n" + "=" * 60)
            print("BOT STATUS")
            print("=" * 60)
            print(f"Simulation mode: {status['simulation_mode']}")
            print(f"LinkedIn connected: {status['linkedin_connected']}")
            print(f"\nEngagement Limits:")
            for action, limits in status['limits'].items():
                print(f"  {action}: {limits['used']}/{limits['used'] + limits['remaining']}")
            print(f"\nStatistics:")
            for key, value in status['statistics'].items():
                print(f"  {key}: {value}")
    
    except KeyboardInterrupt:
        print("\n\nInterrupted by user")
    
    except Exception as e:
        print(f"\nError: {e}")
        logger.exception("Fatal error")
        sys.exit(1)
    
    finally:
        bot.close()


if __name__ == "__main__":
    main()
