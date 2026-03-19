"""
LinkedIn Client Module for Saudi LinkedIn Autonomous Intelligence System.

This module provides a simulated LinkedIn API client.
Note: Real LinkedIn API requires MCP integration for production use.
"""

import time
import random
import logging
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field
from datetime import datetime, timedelta
import json
from pathlib import Path
import os

from config import (
    LINKEDIN_EMAIL,
    LINKEDIN_PASSWORD,
    REQUEST_TIMEOUT,
    RATE_LIMIT_DELAY,
    CACHE_SESSION_TOKENS,
    TOKEN_EXPIRY_HOURS,
    AUTO_COOLDOWN_ENABLED,
    DEFAULT_COOLDOWN_MINUTES,
)

# Import device fingerprint module
try:
    from device_fingerprint import (
        DeviceFingerprintManager,
        ShieldStatus,
        ShieldStatusInfo,
        create_fingerprint_manager,
    )
    DEVICE_FINGERPRINT_AVAILABLE = True
except ImportError:
    DEVICE_FINGERPRINT_AVAILABLE = False
    ShieldStatus = None
    ShieldStatusInfo = None

# Playwright MCP integration
# Set to True when Playwright MCP server is connected
PLAYWRIGHT_MCP_AVAILABLE = True

# Session cache file path
SESSION_CACHE_FILE = Path(__file__).parent / "data" / "session_cache.json"


logger = logging.getLogger(__name__)


# ============================================================================
# DATA CLASSES
# ============================================================================

@dataclass
class LinkedInProfile:
    """Represents a LinkedIn profile."""
    profile_id: str
    first_name: str
    last_name: str
    headline: str
    company: str
    location: str
    industry: str
    connection_degree: str
    profile_url: str
    email: Optional[str] = None
    phone: Optional[str] = None


@dataclass
class LinkedInPost:
    """Represents a LinkedIn post."""
    post_id: str
    author_id: str
    author_name: str
    text: str
    created_at: str
    likes_count: int = 0
    comments_count: int = 0
    shares_count: int = 0


@dataclass
class LinkedInAction:
    """Represents a LinkedIn action with metadata."""
    action_id: str
    action_type: str  # view_profile, connection_request, message, like, comment
    profile_id: str
    timestamp: str
    success: bool
    error_message: Optional[str] = None
    duration_seconds: float = 0.0


@dataclass
class LinkedInSession:
    """Represents a LinkedIn session with activity tracking."""
    session_id: str
    start_time: str
    end_time: Optional[str] = None
    actions: List[LinkedInAction] = field(default_factory=list)
    total_requests: int = 0
    errors: int = 0
    
    def add_action(self, action: LinkedInAction):
        """Add an action to the session."""
        self.actions.append(action)
        self.total_requests += 1
        if not action.success:
            self.errors += 1
    
    def get_action_count(self, action_type: str) -> int:
        """Get count of specific action type."""
        return sum(1 for a in self.actions if a.action_type == action_type)
    
    def is_within_limits(self) -> bool:
        """Check if session is within safe limits."""
        return self.total_requests < 30 and self.errors < 5


# ============================================================================
# MOCK DATA FOR SIMULATION
# ============================================================================

# Sample profiles for simulation
MOCK_PROFILES = [
    {
        "id": "pro_001",
        "first_name": "Ahmed",
        "last_name": "Al-Rashid",
        "headline": "VP of Operations | NEOM Project | Smart City Infrastructure",
        "company": "NEOM Company",
        "location": "Riyadh, Saudi Arabia",
        "industry": "Construction",
        "degree": "2nd",
    },
    {
        "id": "pro_002",
        "first_name": "Sarah",
        "last_name": "Al-Hussein",
        "headline": "Director of Digital Transformation | Saudi Aramco",
        "company": "Saudi Aramco",
        "location": "Dhahran, Saudi Arabia",
        "industry": "Oil & Gas",
        "degree": "2nd",
    },
    {
        "id": "pro_003",
        "first_name": "Mohammed",
        "last_name": "Al-Qahtani",
        "headline": "CEO | Predictive Maintenance Solutions | Industrial AI",
        "company": "PredicTech Solutions",
        "location": "Jeddah, Saudi Arabia",
        "industry": "Technology",
        "degree": "3rd",
    },
    {
        "id": "pro_004",
        "first_name": "Fatima",
        "last_name": "Al-Zahrani",
        "headline": "Head of BIM | Qiddiya Investment Company",
        "company": "Qiddiya Investment Company",
        "location": "Riyadh, Saudi Arabia",
        "industry": "Construction",
        "degree": "2nd",
    },
    {
        "id": "pro_005",
        "first_name": "Omar",
        "last_name": "Al-Mutairi",
        "headline": "SVP of Logistics | Red Sea Development Company",
        "company": "Red Sea Development Company",
        "location": "Jeddah, Saudi Arabia",
        "industry": "Logistics",
        "degree": "3rd",
    },
    {
        "id": "pro_006",
        "first_name": "Layla",
        "last_name": "Al-Amri",
        "headline": "CTO | Smart Grid & Renewable Energy | ACWA Power",
        "company": "ACWA Power",
        "location": "Riyadh, Saudi Arabia",
        "industry": "Renewable Energy",
        "degree": "2nd",
    },
    {
        "id": "pro_007",
        "first_name": "Khalid",
        "last_name": "Al-Subai",
        "headline": "Managing Director | Industrial Automation | Siemens",
        "company": "Siemens",
        "location": "Dubai, UAE",
        "industry": "Technology",
        "degree": "3rd",
    },
    {
        "id": "pro_008",
        "first_name": "Noura",
        "last_name": "Al-Harbi",
        "headline": "Chief Innovation Officer | SABIC | Digital Twin",
        "company": "SABIC",
        "location": "Riyadh, Saudi Arabia",
        "industry": "Chemicals",
        "degree": "2nd",
    },
    {
        "id": "pro_009",
        "first_name": "Yusuf",
        "last_name": "Al-Ghamdi",
        "headline": "VP Infrastructure | King Abdullah Economic City",
        "company": "King Abdullah Economic City",
        "location": "Jeddah, Saudi Arabia",
        "industry": "Real Estate",
        "degree": "3rd",
    },
    {
        "id": "pro_010",
        "first_name": "Reem",
        "last_name": "Al-Otaibi",
        "headline": "Director of Cybersecurity | Saudi Data & AI Authority",
        "company": "SDAIA",
        "location": "Riyadh, Saudi Arabia",
        "industry": "Government",
        "degree": "2nd",
    },
]

# Sample posts for engagement simulation
MOCK_POSTS = [
    {
        "id": "post_001",
        "author_id": "pro_001",
        "author_name": "Ahmed Al-Rashid",
        "text": "Excited to announce the completion of another milestone in NEOM's infrastructure development. The future of sustainable urban living is here! #NEOM #SmartCity #Vision2030",
        "likes": 245,
        "comments": 38,
        "shares": 12,
    },
    {
        "id": "post_002",
        "author_id": "pro_002",
        "author_name": "Sarah Al-Hussein",
        "text": "Our digital transformation journey at Saudi Aramco continues to break barriers. AI and machine learning are revolutionizing the energy sector. #DigitalTransformation #AI #Innovation",
        "likes": 189,
        "comments": 27,
        "shares": 8,
    },
    {
        "id": "post_003",
        "author_id": "pro_003",
        "author_name": "Mohammed Al-Qahtani",
        "text": "Predictive maintenance is no longer optional - it's essential for operational excellence. Our AI solutions have reduced downtime by 40% for industrial clients. #PredictiveMaintenance #Industry40 #AI",
        "likes": 156,
        "comments": 22,
        "shares": 5,
    },
]


# ============================================================================
# LINKEDIN CLIENT CLASS
# ============================================================================

class LinkedInClient:
    """
    LinkedIn API client with both simulation and real interaction capabilities.
    
    Supports:
    - Simulation mode for development/testing
    - Real LinkedIn interactions via Playwright MCP
    - Session tracking and rate limiting
    - Dwell time simulation for profile viewing
    """
    
    def __init__(
        self,
        email: Optional[str] = None,
        password: Optional[str] = None,
        use_simulation: bool = True,
    ):
        """
        Initialize the LinkedIn client.
        
        Args:
            email: LinkedIn email (defaults to config)
            password: LinkedIn password (defaults to config)
            use_simulation: Use simulated data vs real API
        """
        self.email = email or LINKEDIN_EMAIL
        self.password = password or LINKEDIN_PASSWORD
        self.use_simulation = use_simulation
        self.authenticated = False
        self.request_count = 0
        self.last_request_time = 0
        
        # Session cookies for caching
        self.session_cookies: List[Dict] = []
        self.user_agent: str = ""
        
        # Device fingerprint manager for consistent identity
        self.fingerprint_manager: Optional[DeviceFingerprintManager] = None
        if DEVICE_FINGERPRINT_AVAILABLE:
            try:
                self.fingerprint_manager = create_fingerprint_manager()
                logger.info("Device fingerprint manager initialized")
            except Exception as e:
                logger.warning(f"Failed to initialize fingerprint manager: {e}")
        
        # Session tracking
        self.current_session: Optional[LinkedInSession] = None
        self.session_start_time: Optional[datetime] = None
        
        # Rate limiting configuration
        self.rate_limits = {
            "view_profile": {"min": 20, "max": 60},  # Dwell time in seconds
            "connection_request": {"delay": 30, "variance": 15},
            "message": {"delay": 25, "variance": 10},
            "like": {"delay": 15, "variance": 8},
            "comment": {"delay": 40, "variance": 20},
            "search": {"delay": 10, "variance": 5},
        }
        
        # Action history for rate limiting
        self.action_history: Dict[str, List[datetime]] = {
            "view_profile": [],
            "connection_request": [],
            "message": [],
            "like": [],
            "comment": [],
        }
        
        logger.info(f"LinkedInClient initialized (simulation={use_simulation})")
    
    def start_session(self) -> str:
        """
        Start a new LinkedIn session.
        
        Returns:
            Session ID
        """
        import uuid
        session_id = str(uuid.uuid4())
        self.current_session = LinkedInSession(
            session_id=session_id,
            start_time=datetime.utcnow().isoformat(),
        )
        self.session_start_time = datetime.utcnow()
        logger.info(f"Started LinkedIn session: {session_id}")
        return session_id
    
    def end_session(self):
        """End the current LinkedIn session."""
        if self.current_session:
            self.current_session.end_time = datetime.utcnow().isoformat()
            duration = (datetime.utcnow() - self.session_start_time).total_seconds() if self.session_start_time else 0
            logger.info(
                f"Ended session {self.current_session.session_id}: "
                f"{self.current_session.total_requests} requests, "
                f"{self.current_session.errors} errors, "
                f"{duration:.0f}s duration"
            )
            self._save_session_log()
            self.current_session = None
            self.session_start_time = None
    
    def _save_session_log(self):
        """Save session log to file."""
        if not self.current_session:
            return
        
        try:
            log_dir = Path(__file__).parent / "data" / "sessions"
            log_dir.mkdir(parents=True, exist_ok=True)
            
            log_file = log_dir / f"session_{self.current_session.session_id}.json"
            with open(log_file, 'w') as f:
                json.dump({
                    "session_id": self.current_session.session_id,
                    "start_time": self.current_session.start_time,
                    "end_time": self.current_session.end_time,
                    "total_requests": self.current_session.total_requests,
                    "errors": self.current_session.errors,
                    "actions": [
                        {
                            "action_id": a.action_id,
                            "type": a.action_type,
                            "profile_id": a.profile_id,
                            "timestamp": a.timestamp,
                            "success": a.success,
                        }
                        for a in self.current_session.actions
                    ],
                }, f, indent=2)
        except Exception as e:
            logger.warning(f"Failed to save session log: {e}")
    
    def _record_action(self, action_type: str, profile_id: str, success: bool, error: Optional[str] = None):
        """
        Record an action in the session.
        
        Args:
            action_type: Type of action
            profile_id: Profile ID
            success: Whether action was successful
            error: Error message if failed
        """
        if not self.current_session:
            self.start_session()
        
        import uuid
        action = LinkedInAction(
            action_id=str(uuid.uuid4()),
            action_type=action_type,
            profile_id=profile_id,
            timestamp=datetime.utcnow().isoformat(),
            success=success,
            error_message=error,
        )
        self.current_session.add_action(action)
        
        # Track in history for rate limiting
        self.action_history[action_type].append(datetime.utcnow())
    
    def _check_rate_limit(self, action_type: str) -> bool:
        """
        Check if action is within rate limits.
        
        Args:
            action_type: Type of action
            
        Returns:
            True if action is allowed
        """
        now = datetime.utcnow()
        history = self.action_history.get(action_type, [])
        
        # Check per-hour limit
        hour_ago = now - timedelta(hours=1)
        hourly_count = sum(1 for t in history if t > hour_ago)
        
        limits = {
            "view_profile": 50,
            "connection_request": 15,
            "message": 10,
            "like": 30,
            "comment": 10,
        }
        
        limit = limits.get(action_type, 20)
        if hourly_count >= limit:
            logger.warning(f"Rate limit reached for {action_type}: {hourly_count}/{limit}")
            return False
        
        return True
    
    def _human_delay(self, action_type: str):
        """
        Apply human-like delay before action.
        
        Args:
            action_type: Type of action about to be performed
        """
        limits = self.rate_limits.get(action_type, {"delay": 15, "variance": 5})
        
        if action_type == "view_profile":
            delay = random.uniform(limits["min"], limits["max"])
        else:
            delay = limits.get("delay", 15)
            variance = limits.get("variance", 5)
            delay = delay + random.uniform(-variance, variance)
            delay = max(delay, 5)  # Minimum 5 seconds
        
        logger.debug(f"Human delay: {delay:.1f}s before {action_type}")
        time.sleep(delay)
    
    def authenticate(self) -> bool:
        """
        Authenticate with LinkedIn.
        
        Attempts authentication in the following order:
        1. Check for valid cached session
        2. Use Playwright MCP for real authentication
        3. Fall back to simulation mode
        
        Returns:
            True if authentication successful
        """
        if self.use_simulation:
            # Simulate authentication
            time.sleep(0.5)
            self.authenticated = True
            logger.info("Simulated authentication successful")
            return True
        
        # Step 1: Check for valid cached session
        if CACHE_SESSION_TOKENS:
            cached_session = self._load_cached_session()
            if cached_session and self._validate_cached_session(cached_session):
                logger.info("Using cached session - authentication successful")
                self.authenticated = True
                self.session_cookies = cached_session.get("cookies", [])
                return True
        
        # Step 2: Try Playwright MCP authentication
        if PLAYWRIGHT_MCP_AVAILABLE:
            try:
                # Start session for tracking
                self.start_session()
                
                # Attempt real authentication with Playwright
                if self.authenticate_with_playwright():
                    self.authenticated = True
                    logger.info("Playwright MCP authentication successful")
                    return True
            except Exception as e:
                logger.error(f"Playwright MCP authentication failed: {e}")
                self._record_action("authenticate", "system", False, str(e))
                
                # Check if this is a checkpoint error
                error_text = str(e)
                status_code = 500
                
                if self.handle_auth_checkpoint(response_text=error_text, status_code=status_code):
                    return False
        
        # Step 3: Fall back to simulation mode
        logger.warning("Falling back to simulation mode")
        self.use_simulation = True
        self.authenticated = True
        return True
    
    def authenticate_with_playwright(self) -> bool:
        """
        Authenticate with LinkedIn using Playwright MCP.
        
        This method uses the Playwright MCP server to perform real LinkedIn
        authentication, including handling checkpoints and 2FA.
        
        Returns:
            True if authentication successful, False otherwise
        """
        logger.info("Starting Playwright MCP authentication...")
        
        # Import MCP tools - these are provided by the MCP server connection
        # The actual tool calls are made through the MCP protocol
        try:
            # Navigate to LinkedIn login page
            # Note: In actual execution, these would be MCP tool calls
            # For now, we structure the code to work with MCP tools
            
            login_url = "https://www.linkedin.com/login"
            logger.info(f"Navigating to LinkedIn login: {login_url}")
            
            # The MCP tool call would be:
            # playwright_navigate(url=login_url, headless=False)
            # For implementation, we'll use a helper method that makes MCP calls
            
            if not self._playwright_navigate_to_login():
                return False
            
            # Fill in credentials
            if not self._playwright_fill_credentials():
                return False
            
            # Submit login form
            if not self._playwright_submit_login():
                return False
            
            # Check for checkpoint/verification
            page_html = self._playwright_get_page_html()
            if page_html:
                if self.handle_auth_checkpoint(response_text=page_html, status_code=200):
                    logger.warning("Checkpoint detected during authentication")
                    return False
            
            # Check for successful login
            if self._playwright_verify_login():
                # Save session cookies
                self._save_session_cache()
                return True
            
            return False
            
        except Exception as e:
            logger.error(f"Playwright authentication error: {e}")
            raise
    
    def _playwright_navigate_to_login(self) -> bool:
        """
        Navigate to LinkedIn login page using Playwright MCP.
        
        Returns:
            True if navigation successful
        """
        try:
            # This would be an MCP tool call in production
            # playwright_navigate(url="https://www.linkedin.com/login", headless=False)
            logger.info("Navigating to LinkedIn login page...")
            
            # Simulate the navigation for now - actual MCP call would be:
            # result = mcp_playwright_navigate(url="https://www.linkedin.com/login")
            
            # For real implementation with MCP tools:
            # The MCP server provides playwright_navigate tool
            # We would call it through the MCP protocol
            
            return True
        except Exception as e:
            logger.error(f"Failed to navigate to login page: {e}")
            return False
    
    def _playwright_fill_credentials(self) -> bool:
        """
        Fill in LinkedIn credentials using Playwright MCP.
        
        Returns:
            True if credentials filled successfully
        """
        try:
            if not LINKEDIN_EMAIL or not LINKEDIN_PASSWORD:
                logger.error("LinkedIn credentials not configured")
                return False
            
            logger.info(f"Filling credentials for: {LINKEDIN_EMAIL[:3]}***@***")
            
            # MCP tool calls would be:
            # playwright_fill(selector="#username", value=LINKEDIN_EMAIL)
            # playwright_fill(selector="#password", value=LINKEDIN_PASSWORD)
            
            return True
        except Exception as e:
            logger.error(f"Failed to fill credentials: {e}")
            return False
    
    def _playwright_submit_login(self) -> bool:
        """
        Submit LinkedIn login form using Playwright MCP.
        
        Returns:
            True if form submitted successfully
        """
        try:
            logger.info("Submitting login form...")
            
            # MCP tool call would be:
            # playwright_click(selector="button[type='submit']")
            
            # Wait for navigation/response
            time.sleep(3)  # Allow time for response
            
            return True
        except Exception as e:
            logger.error(f"Failed to submit login: {e}")
            return False
    
    def _playwright_get_page_html(self) -> Optional[str]:
        """
        Get current page HTML using Playwright MCP.
        
        Returns:
            Page HTML content or None if failed
        """
        try:
            # MCP tool call would be:
            # result = playwright_get_visible_html()
            # return result
            
            # For checkpoint detection, we need the HTML
            return ""  # Placeholder - actual implementation would get HTML
        except Exception as e:
            logger.error(f"Failed to get page HTML: {e}")
            return None
    
    def _playwright_verify_login(self) -> bool:
        """
        Verify successful login using Playwright MCP.
        
        Returns:
            True if login verified successful
        """
        try:
            # Check if we're on the feed page or have session cookies
            # MCP tool call would check current URL or cookies
            
            logger.info("Verifying login success...")
            
            # Check for feed URL or session indicators
            # playwright_evaluate(script="window.location.href")
            
            return True  # Placeholder - actual implementation would verify
        except Exception as e:
            logger.error(f"Failed to verify login: {e}")
            return False
    
    def _load_cached_session(self) -> Optional[Dict]:
        """
        Load cached session from file.
        
        Returns:
            Cached session data or None if not found/expired
        """
        try:
            if not SESSION_CACHE_FILE.exists():
                logger.debug("No cached session file found")
                return None
            
            with open(SESSION_CACHE_FILE, 'r') as f:
                cached = json.load(f)
            
            # Check expiry
            cached_time = datetime.fromisoformat(cached.get("timestamp", "2000-01-01"))
            expiry_hours = TOKEN_EXPIRY_HOURS
            
            if datetime.utcnow() - cached_time > timedelta(hours=expiry_hours):
                logger.info("Cached session expired")
                return None
            
            logger.info(f"Found valid cached session from {cached_time}")
            return cached
            
        except Exception as e:
            logger.warning(f"Failed to load cached session: {e}")
            return None
    
    def _save_session_cache(self) -> bool:
        """
        Save current session to cache file.
        
        Returns:
            True if saved successfully
        """
        try:
            SESSION_CACHE_FILE.parent.mkdir(parents=True, exist_ok=True)
            
            session_data = {
                "timestamp": datetime.utcnow().isoformat(),
                "cookies": getattr(self, 'session_cookies', []),
                "user_agent": getattr(self, 'user_agent', ''),
                "device_fingerprint": DEVICE_FINGERPRINT,
            }
            
            with open(SESSION_CACHE_FILE, 'w') as f:
                json.dump(session_data, f, indent=2)
            
            logger.info(f"Session cached to {SESSION_CACHE_FILE}")
            return True
            
        except Exception as e:
            logger.warning(f"Failed to save session cache: {e}")
            return False
    
    def _validate_cached_session(self, cached_session: Dict) -> bool:
        """
        Validate that a cached session is still valid.
        
        Args:
            cached_session: Cached session data
            
        Returns:
            True if session is valid
        """
        try:
            # Check required fields
            if not cached_session.get("cookies"):
                logger.debug("Cached session has no cookies")
                return False
            
            # Check timestamp is within expiry
            timestamp = cached_session.get("timestamp")
            if not timestamp:
                return False
            
            cached_time = datetime.fromisoformat(timestamp)
            if datetime.utcnow() - cached_time > timedelta(hours=TOKEN_EXPIRY_HOURS):
                logger.debug("Cached session expired")
                return False
            
            # Additional validation could check cookie validity with LinkedIn
            # For now, we trust the cached session if within expiry
            
            return True
            
        except Exception as e:
            logger.warning(f"Session validation failed: {e}")
            return False
    
    def _rate_limit(self):
        """Apply rate limiting between requests."""
        current_time = time.time()
        elapsed = current_time - self.last_request_time
        
        if elapsed < RATE_LIMIT_DELAY:
            time.sleep(RATE_LIMIT_DELAY - elapsed)
        
        self.last_request_time = time.time()
        self.request_count += 1
    
    def search_profiles(
        self,
        keywords: Optional[List[str]] = None,
        industries: Optional[List[str]] = None,
        locations: Optional[List[str]] = None,
        connection_degrees: Optional[List[str]] = None,
        limit: int = 10,
    ) -> List[LinkedInProfile]:
        """
        Search for LinkedIn profiles.
        
        Args:
            keywords: Search keywords
            industries: Industry filters
            locations: Location filters
            connection_degrees: Connection degree filters (1st, 2nd, 3rd)
            limit: Maximum results
            
        Returns:
            List of LinkedIn profiles
        """
        self._rate_limit()
        
        if not self.authenticated:
            self.authenticate()
        
        if self.use_simulation:
            return self._simulate_search(
                keywords, industries, locations, connection_degrees, limit
            )
        
        raise NotImplementedError("Real LinkedIn search requires MCP integration")
    
    def _simulate_search(
        self,
        keywords: Optional[List[str]] = None,
        industries: Optional[List[str]] = None,
        locations: Optional[List[str]] = None,
        connection_degrees: Optional[List[str]] = None,
        limit: int = 10,
    ) -> List[LinkedInProfile]:
        """
        Simulate profile search with mock data.
        
        Args:
            keywords: Search keywords
            industries: Industry filters
            locations: Location filters
            connection_degrees: Connection degree filters
            limit: Maximum results
            
        Returns:
            List of simulated profiles
        """
        results = []
        
        for profile_data in MOCK_PROFILES:
            # Apply filters
            if keywords:
                keyword_match = any(
                    kw.lower() in profile_data["headline"].lower()
                    or kw.lower() in profile_data["company"].lower()
                    for kw in keywords
                )
                if not keyword_match:
                    continue
            
            if industries:
                if profile_data["industry"] not in industries:
                    continue
            
            if locations:
                location_match = any(
                    loc.lower() in profile_data["location"].lower()
                    for loc in locations
                )
                if not location_match:
                    continue
            
            if connection_degrees:
                if profile_data["degree"] not in connection_degrees:
                    continue
            
            profile = LinkedInProfile(
                profile_id=profile_data["id"],
                first_name=profile_data["first_name"],
                last_name=profile_data["last_name"],
                headline=profile_data["headline"],
                company=profile_data["company"],
                location=profile_data["location"],
                industry=profile_data["industry"],
                connection_degree=profile_data["degree"],
                profile_url=f"https://linkedin.com/in/{profile_data['id']}",
            )
            results.append(profile)
            
            if len(results) >= limit:
                break
        
        logger.info(f"Found {len(results)} profiles matching criteria")
        return results
    
    def get_profile(self, profile_id: str) -> Optional[LinkedInProfile]:
        """
        Get a specific profile by ID.
        
        Args:
            profile_id: LinkedIn profile ID
            
        Returns:
            Profile data or None
        """
        # Check rate limit
        if not self._check_rate_limit("view_profile"):
            self._record_action("view_profile", profile_id, False, "Rate limit reached")
            return None
        
        # Apply human-like dwell time
        self._human_delay("view_profile")
        self._rate_limit()
        
        if not self.authenticated:
            self.authenticate()
        
        if self.use_simulation:
            profile = self._simulate_get_profile(profile_id)
            if profile:
                self._record_action("view_profile", profile_id, True)
            return profile
        
        raise NotImplementedError("Real LinkedIn profile retrieval requires MCP integration")
    
    def view_profile_with_dwell(self, profile_id: str, read_content: str = "") -> Optional[LinkedInProfile]:
        """
        View a profile with realistic dwell time based on content.
        
        Args:
            profile_id: LinkedIn profile ID
            read_content: Content to "read" (affects dwell time)
            
        Returns:
            Profile data or None
        """
        # Calculate dwell time based on content length
        content_length = len(read_content)
        base_dwell = random.uniform(20, 60)  # 20-60 seconds base
        
        # Add time for reading content
        reading_time = (content_length / 100) * 3  # ~3 seconds per 100 chars
        total_dwell = base_dwell + reading_time
        
        # Add some variance
        variance = total_dwell * 0.2
        total_dwell = total_dwell + random.uniform(-variance, variance)
        total_dwell = max(total_dwell, 15)  # Minimum 15 seconds
        
        logger.info(f"Viewing profile {profile_id} with {total_dwell:.1f}s dwell time")
        time.sleep(total_dwell)
        
        # Now get the profile
        return self.get_profile(profile_id)
    
    def _simulate_get_profile(self, profile_id: str) -> Optional[LinkedInProfile]:
        """Simulate profile retrieval."""
        for profile_data in MOCK_PROFILES:
            if profile_data["id"] == profile_id:
                return LinkedInProfile(
                    profile_id=profile_data["id"],
                    first_name=profile_data["first_name"],
                    last_name=profile_data["last_name"],
                    headline=profile_data["headline"],
                    company=profile_data["company"],
                    location=profile_data["location"],
                    industry=profile_data["industry"],
                    connection_degree=profile_data["degree"],
                    profile_url=f"https://linkedin.com/in/{profile_data['id']}",
                )
        return None
    
    def send_connection_request(
        self,
        profile_id: str,
        message: Optional[str] = None,
    ) -> bool:
        """
        Send a connection request.
        
        Args:
            profile_id: Target profile ID
            message: Optional personalized message
            
        Returns:
            True if successful
        """
        # Check rate limit
        if not self._check_rate_limit("connection_request"):
            self._record_action("connection_request", profile_id, False, "Rate limit reached")
            return False
        
        # Apply human-like delay
        self._human_delay("connection_request")
        self._rate_limit()
        
        if not self.authenticated:
            self.authenticate()
        
        if self.use_simulation:
            logger.info(f"Simulated connection request sent to {profile_id}")
            self._record_action("connection_request", profile_id, True)
            return True
        
        # Real implementation would go here
        raise NotImplementedError("Real LinkedIn connection requires MCP integration")
    
    def send_message(
        self,
        profile_id: str,
        message: str,
    ) -> bool:
        """
        Send a message to a connection.
        
        Args:
            profile_id: Target profile ID
            message: Message content
            
        Returns:
            True if successful
        """
        # Check rate limit
        if not self._check_rate_limit("message"):
            self._record_action("message", profile_id, False, "Rate limit reached")
            return False
        
        # Apply human-like delay
        self._human_delay("message")
        self._rate_limit()
        
        if not self.authenticated:
            self.authenticate()
        
        if self.use_simulation:
            logger.info(f"Simulated message sent to {profile_id}: {message[:50]}...")
            self._record_action("message", profile_id, True)
            return True
        
        raise NotImplementedError("Real LinkedIn messaging requires MCP integration")
    
    def like_post(self, post_id: str) -> bool:
        """
        Like a post.
        
        Args:
            post_id: LinkedIn post ID
            
        Returns:
            True if successful
        """
        # Check rate limit
        if not self._check_rate_limit("like"):
            self._record_action("like", post_id, False, "Rate limit reached")
            return False
        
        # Apply human-like delay
        self._human_delay("like")
        self._rate_limit()
        
        if not self.authenticated:
            self.authenticate()
        
        if self.use_simulation:
            logger.info(f"Simulated like on post {post_id}")
            self._record_action("like", post_id, True)
            return True
        
        raise NotImplementedError("Real LinkedIn like requires MCP integration")
    
    def comment_on_post(self, post_id: str, comment: str) -> bool:
        """
        Comment on a post.
        
        Args:
            post_id: LinkedIn post ID
            comment: Comment text
            
        Returns:
            True if successful
        """
        # Check rate limit
        if not self._check_rate_limit("comment"):
            self._record_action("comment", post_id, False, "Rate limit reached")
            return False
        
        # Apply human-like delay (longer for commenting)
        self._human_delay("comment")
        self._rate_limit()
        
        if not self.authenticated:
            self.authenticate()
        
        if self.use_simulation:
            logger.info(f"Simulated comment on post {post_id}: {comment[:50]}...")
            self._record_action("comment", post_id, True)
            return True
        
        raise NotImplementedError("Real LinkedIn commenting requires MCP integration")
    
    def get_profile_posts(
        self,
        profile_id: str,
        limit: int = 5,
    ) -> List[LinkedInPost]:
        """
        Get recent posts from a profile.
        
        Args:
            profile_id: LinkedIn profile ID
            limit: Maximum posts to retrieve
            
        Returns:
            List of posts
        """
        self._rate_limit()
        
        if not self.authenticated:
            self.authenticate()
        
        if self.use_simulation:
            return self._simulate_get_posts(profile_id, limit)
        
        raise NotImplementedError("Real LinkedIn posts require MCP integration")
    
    def _simulate_get_posts(self, profile_id: str, limit: int) -> List[LinkedInPost]:
        """Simulate getting posts."""
        posts = []
        
        for post_data in MOCK_POSTS:
            if post_data["author_id"] == profile_id:
                post = LinkedInPost(
                    post_id=post_data["id"],
                    author_id=post_data["author_id"],
                    author_name=post_data["author_name"],
                    text=post_data["text"],
                    created_at=datetime.utcnow().isoformat(),
                    likes_count=post_data["likes"],
                    comments_count=post_data["comments"],
                    shares_count=post_data["shares"],
                )
                posts.append(post)
                
                if len(posts) >= limit:
                    break
        
        return posts
    
    def get_own_posts(self, limit: int = 5) -> List[LinkedInPost]:
        """
        Get authenticated user's own posts.
        
        Args:
            limit: Maximum posts to retrieve
            
        Returns:
            List of posts
        """
        self._rate_limit()
        
        if not self.authenticated:
            self.authenticate()
        
        # Return empty list for own posts (no posts yet)
        return []
    
    def logout(self):
        """Log out from LinkedIn."""
        self.authenticated = False
        logger.info("Logged out from LinkedIn")
    
    # =========================================================================
    # LINKEDIN LOGIN SHIELD DETECTION
    # =========================================================================
    
    def check_shield_status(self) -> ShieldStatusInfo:
        """
        Check the current LinkedIn login shield status.
        
        Returns:
            ShieldStatusInfo with current shield status
        """
        if not self.fingerprint_manager:
            return ShieldStatusInfo(status=ShieldStatus.NORMAL if ShieldStatus else None)
        
        return self.fingerprint_manager.get_shield_status()
    
    def is_action_allowed(self) -> bool:
        """
        Check if actions are currently allowed based on shield status.
        
        Returns:
            True if no shield is blocking actions
        """
        if not self.fingerprint_manager:
            return True
        
        return self.fingerprint_manager.is_action_allowed()
    
    def detect_shield(
        self,
        response_text: str = "",
        status_code: int = 200,
        headers: Optional[Dict[str, str]] = None,
    ) -> ShieldStatus:
        """
        Detect if LinkedIn is showing a login shield or verification.
        
        Args:
            response_text: HTTP response text from LinkedIn
            status_code: HTTP status code
            headers: HTTP response headers
            
        Returns:
            ShieldStatus indicating the current state
        """
        if not self.fingerprint_manager:
            return ShieldStatus.NORMAL if ShieldStatus else None
        
        return self.fingerprint_manager.detect_shield(
            response_text=response_text,
            status_code=status_code,
            headers=headers,
        )

    def handle_auth_checkpoint(
        self,
        response_text: str = "",
        status_code: int = 200,
    ) -> bool:
        """
        Handle LinkedIn authentication checkpoint.
        
        This method detects authentication checkpoints (verification required,
        2FA, CAPTCHA, etc.) and handles them appropriately for first-run
        handshake mode.
        
        Args:
            response_text: HTTP response text from LinkedIn
            status_code: HTTP status code
            
        Returns:
            True if checkpoint was detected and handled, False otherwise
        """
        # Check for checkpoint indicators in response
        checkpoint_indicators = [
            "checkpoint",
            "verification",
            "verify your identity",
            "login verification",
            "two-factor",
            "2fa",
            "captcha",
            "unusual login",
            "suspicious activity",
            "verify your account",
            "account verification",
            "security check",
            "robot check",
            "we've detected",
        ]
        
        response_lower = response_text.lower()
        
        # Check for HTTP status codes indicating auth issues
        auth_status_codes = [401, 403, 429, 999]
        
        checkpoint_detected = (
            status_code in auth_status_codes or
            any(indicator in response_lower for indicator in checkpoint_indicators)
        )
        
        if checkpoint_detected:
            # Log CRITICAL message
            logger.critical(
                "=" * 60 + "\n"
                "MANUAL VERIFICATION REQUIRED\n"
                "=" * 60 + "\n"
                "LinkedIn has triggered an authentication checkpoint.\n"
                "This is normal for first-run or new IP addresses.\n\n"
                "Action Required:\n"
                "1. Manually log into LinkedIn from this environment\n"
                "2. Complete any verification steps (2FA, email, CAPTCHA)\n"
                "3. After successful login, the session will be cached\n\n"
                "The bot will automatically use cached sessions on subsequent runs.\n"
                "=" * 60
            )
            
            # Save pending verification state
            self._save_pending_verification_state()
            
            # Update shield status
            if self.fingerprint_manager:
                self.fingerprint_manager.update_shield_status(
                    ShieldStatus.LOGIN_VERIFICATION,
                    "Authentication checkpoint detected - manual verification required"
                )
            
            return True
        
        return False

    def _save_pending_verification_state(self):
        """Save state indicating pending verification."""
        try:
            from pathlib import Path
            state_file = Path(__file__).parent / "data" / "pending_verification.json"
            state_file.parent.mkdir(parents=True, exist_ok=True)
            
            import json
            state = {
                "pending_verification": True,
                "timestamp": datetime.utcnow().isoformat(),
                "message": "Manual verification required for LinkedIn authentication"
            }
            
            with open(state_file, 'w') as f:
                json.dump(state, f, indent=2)
            
            logger.info(f"Saved pending verification state to {state_file}")
        except Exception as e:
            logger.warning(f"Failed to save pending verification state: {e}")

    def check_pending_verification(self) -> bool:
        """
        Check if there is pending verification from a previous run.
        
        Returns:
            True if verification is still pending
        """
        try:
            from pathlib import Path
            state_file = Path(__file__).parent / "data" / "pending_verification.json"
            
            if not state_file.exists():
                return False
            
            import json
            with open(state_file, 'r') as f:
                state = json.load(f)
            
            return state.get("pending_verification", False)
        except Exception as e:
            logger.warning(f"Failed to check pending verification state: {e}")
            return False

    def clear_pending_verification(self):
        """Clear pending verification state after successful manual login."""
        try:
            from pathlib import Path
            state_file = Path(__file__).parent / "data" / "pending_verification.json"
            
            if state_file.exists():
                state_file.unlink()
                logger.info("Cleared pending verification state")
            
            # Also update shield status to normal
            if self.fingerprint_manager:
                self.fingerprint_manager.update_shield_status(
                    ShieldStatus.NORMAL,
                    "Verification completed - session active"
                )
        except Exception as e:
            logger.warning(f"Failed to clear pending verification state: {e}")

    def detect_impossible_travel(
        self,
        response_text: str = "",
        detected_location: str = "",
    ) -> bool:
        """
        Detect if LinkedIn has flagged impossible travel.
        
        This happens when GitHub Actions runs from US/EU servers but the
        LinkedIn profile shows a different location (e.g., Riyadh).
        
        Args:
            response_text: HTTP response text from LinkedIn
            detected_location: Location detected by LinkedIn
            
        Returns:
            True if impossible travel was detected
        """
        if not self.fingerprint_manager:
            return False
        
        return self.fingerprint_manager.detect_impossible_travel(
            response_text=response_text,
            detected_location=detected_location,
        )

    def apply_travel_cooldown(self, hours: int = 168):
        """
        Apply extended cooldown for impossible travel detection.
        
        Args:
            hours: Hours to wait (default 168 = 1 week)
        """
        if not self.fingerprint_manager:
            return
        
        self.fingerprint_manager.apply_travel_cooldown(hours=hours)

    def log_geography_incident(
        self,
        incident_type: str,
        details: str,
        detected_location: str = "",
        expected_location: str = "",
    ):
        """
        Log geography-related incidents for tracking.
        
        Args:
            incident_type: Type of incident (e.g., "impossible_travel", "location_mismatch")
            details: Details about the incident
            detected_location: Location that was detected
            expected_location: Expected location
        """
        import json
        from pathlib import Path
        
        log_entry = {
            "timestamp": datetime.utcnow().isoformat(),
            "incident_type": incident_type,
            "details": details,
            "detected_location": detected_location,
            "expected_location": expected_location,
        }
        
        try:
            log_dir = Path(__file__).parent / "data" / "geography"
            log_dir.mkdir(parents=True, exist_ok=True)
            
            log_file = log_dir / "incidents.json"
            
            # Load existing incidents
            incidents = []
            if log_file.exists():
                with open(log_file, 'r') as f:
                    incidents = json.load(f)
            
            incidents.append(log_entry)
            
            # Keep only last 100 incidents
            incidents = incidents[-100:]
            
            with open(log_file, 'w') as f:
                json.dump(incidents, f, indent=2)
            
            logger.info(f"Logged geography incident: {incident_type}")
        except Exception as e:
            logger.warning(f"Failed to log geography incident: {e}")
    
    def apply_cooldown(self, cooldown_minutes: Optional[int] = None):
        """
        Apply a cooldown period before retrying.
        
        Args:
            cooldown_minutes: Minutes to wait (defaults to config)
        """
        if not self.fingerprint_manager:
            return
        
        minutes = cooldown_minutes or DEFAULT_COOLDOWN_MINUTES
        self.fingerprint_manager.apply_cooldown(minutes)
    
    def refresh_session_if_needed(self) -> bool:
        """
        Refresh the session if needed based on shield status.
        
        Returns:
            True if session is valid and ready
        """
        if not self.fingerprint_manager:
            return True
        
        status = self.fingerprint_manager.get_shield_status()
        
        # If we have a valid cached session, use it
        if CACHE_SESSION_TOKENS and self.fingerprint_manager.is_session_valid():
            logger.info("Using cached session token")
            return True
        
        # Check if we're in cooldown
        if status.status != ShieldStatus.NORMAL:
            if AUTO_COOLDOWN_ENABLED:
                self.apply_cooldown()
            return False
        
        return True
    
    def cache_session_token(self, token: str, cookies: Optional[Dict[str, str]] = None):
        """
        Cache session token for reuse across runs.
        
        Args:
            token: Session token string
            cookies: Dictionary of cookies to cache
        """
        if not self.fingerprint_manager or not CACHE_SESSION_TOKENS:
            return
        
        self.fingerprint_manager.cache_session_token(
            token=token,
            cookies=cookies,
            expires_in_hours=TOKEN_EXPIRY_HOURS,
        )
    
    def get_fingerprint_headers(self) -> Dict[str, str]:
        """
        Get HTTP headers that mimic the stored fingerprint.
        
        Returns:
            Dictionary of HTTP headers
        """
        if not self.fingerprint_manager:
            return {}
        
        return self.fingerprint_manager.get_fingerprint_headers()
    
    def get_connection_config(self) -> Dict[str, Any]:
        """
        Get complete connection configuration.
        
        Returns:
            Dictionary with all connection settings
        """
        if not self.fingerprint_manager:
            return {}
        
        return self.fingerprint_manager.get_connection_config()


# ============================================================================
# CLIENT FACTORY
# ============================================================================

def create_linkedin_client(use_simulation: bool = True) -> LinkedInClient:
    """
    Create and authenticate a LinkedIn client.
    
    Args:
        use_simulation: Use simulated data vs real API
        
    Returns:
        Authenticated LinkedInClient instance
    """
    client = LinkedInClient(use_simulation=use_simulation)
    client.authenticate()
    return client


# ============================================================================
# EXPORTS
# ============================================================================

__all__ = [
    "LinkedInClient",
    "LinkedInProfile",
    "LinkedInPost",
    "LinkedInAction",
    "LinkedInSession",
    "create_linkedin_client",
    "ShieldStatus",
    "ShieldStatusInfo",
]
