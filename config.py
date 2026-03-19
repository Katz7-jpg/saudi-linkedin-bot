"""
Configuration module for Saudi LinkedIn Autonomous Intelligence System.

This module contains all configuration settings including LinkedIn credentials,
sector priorities, engagement limits, and scoring parameters.
"""

import os
from pathlib import Path
from typing import Dict, List

# Base directory
BASE_DIR = Path(__file__).parent

# =============================================================================
# LINKEDIN CREDENTIALS
# =============================================================================
# IMPORTANT: These should be set as environment variables or GitHub Secrets!
# Never commit actual credentials to version control.

LINKEDIN_EMAIL = os.getenv("LINKEDIN_EMAIL", "")
LINKEDIN_PASSWORD = os.getenv("LINKEDIN_PASSWORD", "")
GITHUB_TOKEN = os.getenv("GITHUB_TOKEN", "")

# Validate credentials are set
if not LINKEDIN_EMAIL or not LINKEDIN_PASSWORD:
    import warnings
    warnings.warn(
        "LinkedIn credentials not configured. "
        "Set LINKEDIN_EMAIL and LINKEDIN_PASSWORD environment variables."
    )

# =============================================================================
# FINAL CONFIGURATION - $0 AUTONOMOUS MODE
# =============================================================================
# This configuration is optimized for:
# - $0 cost (GitHub Actions only, no local PC)
# - Fully autonomous execution
# - Targeting Riyadh market from anywhere in the world
# - Slow & stealthy approach to avoid detection
#
# DO NOT CHANGE THESE VALUES - System is now optimized
# =============================================================================

# IP Strategy: accept_risk (only option for $0 autonomous)
# - self_hosted: Requires runner in Riyadh (not $0)
# - accept_risk: Accept impossible travel with extended cooldowns
IP_STRATEGY = os.getenv("LINKEDIN_IP_STRATEGY", "accept_risk")

# Risk Acceptance Mode - Always True for $0 autonomous
# When True: Accept impossible travel risk with extended cooldowns
# LinkedIn will see US/EU IP but profile shows Riyadh location
ACCEPT_IMPOSSIBLE_TRAVEL_RISK = os.getenv("LINKEDIN_ACCEPT_TRAVEL_RISK", "true").lower() == "true"

# Travel Risk Cooldown (hours) - 168 hours = 1 week
# Extended cooldown between runs to appear natural
# If LinkedIn flags anything, this gives time to resolve
TRAVEL_RISK_COOLDOWN_HOURS = int(os.getenv("LINKEDIN_TRAVEL_COOLDOWN", "168"))

# Target geography (for profile and targeting)
LINKEDIN_PROFILE_LOCATION = os.getenv("LINKEDIN_PROFILE_LOCATION", "Riyadh")

# Run frequency - weekly to avoid rapid location changes
RUN_FREQUENCY = os.getenv("LINKEDIN_RUN_FREQUENCY", "weekly")

# ============================================================================
# DEVICE FINGERPRINT CONFIGURATION
# ============================================================================
# Configuration for consistent device identity across GitHub Actions runs.
# This helps avoid triggering LinkedIn's login verification and account locks.

# Persistent device fingerprint (generated once and reused)
# Can be set manually or will be auto-generated on first run
DEVICE_FINGERPRINT = os.getenv("LINKEDIN_DEVICE_FINGERPRINT", "")

# Proxy configuration for IP consistency
USE_PROXY = os.getenv("LINKEDIN_USE_PROXY", "false").lower() == "true"
PROXY_URL = os.getenv("LINKEDIN_PROXY_URL", "")

# Session token caching (reuse auth tokens across runs)
CACHE_SESSION_TOKENS = os.getenv("LINKEDIN_CACHE_TOKENS", "true").lower() == "true"
TOKEN_EXPIRY_HOURS = int(os.getenv("LINKEDIN_TOKEN_EXPIRY_HOURS", "24"))

# Shield/cooldown configuration
# Automatic cooldown when LinkedIn shows verification prompts
AUTO_COOLDOWN_ENABLED = os.getenv("LINKEDIN_AUTO_COOLDOWN", "true").lower() == "true"
DEFAULT_COOLDOWN_MINUTES = int(os.getenv("LINKEDIN_COOLDOWN_MINUTES", "30"))

# Target geography (for self-hosted runner in Riyadh)
TARGET_GEOGRAPHY = os.getenv("LINKEDIN_TARGET_GEOGRAPHY", "Riyadh,Saudi Arabia")

# Expected IP location (for self-hosted runner validation)
EXPECTED_IP_LOCATION = os.getenv("LINKEDIN_EXPECTED_IP_LOCATION", "Riyadh")

# ============================================================================
# ENGAGEMENT LIMITS (per run)
# ============================================================================

MAX_COMMENTS_PER_RUN = 1  # One comment every 3 days
MAX_LIKES_PER_RUN = 3  # Three likes per day
MAX_CONNECTIONS_PER_RUN = 15
MAX_MESSAGES_PER_RUN = 8

# Time windows (in days)
COMMENT_COOLDOWN_DAYS = 3
LIKE_COOLDOWN_DAYS = 1

# ============================================================================
# LEAD SCORING THRESHOLDS
# ============================================================================

SCORE_STRATEGIC_ELITE = 85  # Priority: Immediate engagement
SCORE_HIGH_VALUE = 70  # Priority: Standard engagement
SCORE_OBSERVE = 0  # Priority: Monitor only

# ============================================================================
# SAUDI MEGA-PROJECTS LIST
# ============================================================================

SAUDI_MEGA_PROJECTS = [
    "NEOM",
    "The Line",
    "Oxagon",
    "Trojena",
    "Sindalah",
    "Qiddiya",
    "Red Sea Project",
    "Riyadh Metro",
    "King Abdullah Economic City",
    "King Salman Energy Park",
    "Abu Dhabi",
    "Masdar City",
    "Dubai Expo",
    "Qatar World Cup Infrastructure",
    "Kuwait Silk City",
    "Oman Duqm",
]

# ============================================================================
# SAUDI ARABIA REGION CONFIGURATION
# ============================================================================

TARGET_REGIONS = [
    "Saudi Arabia",
    "Riyadh",
    "Jeddah",
    "Dammam",
    "Khobar",
    "Mecca",
    "Medina",
    "NEOM",
    "Abu Dhabi",
    "Dubai",
    "Qatar",
]

# ============================================================================
# LANGUAGE PREFERENCES
# ============================================================================

PRIMARY_LANGUAGE = "English"
SECONDARY_LANGUAGE = "Arabic"

# ============================================================================
# DATA STORAGE CONFIGURATION
# ============================================================================

DATA_DIR = BASE_DIR / "data"
LEADS_FILE = DATA_DIR / "leads.json"
ENGAGEMENT_LOG_FILE = DATA_DIR / "engagement_log.json"
MESSAGES_FILE = DATA_DIR / "messages.json"

# Ensure data directory exists
DATA_DIR.mkdir(exist_ok=True)

# ============================================================================
# API CONFIGURATION
# ============================================================================

LINKEDIN_API_VERSION = "v2"
REQUEST_TIMEOUT = 30
RATE_LIMIT_DELAY = 1.0  # seconds between requests

# ============================================================================
# LOGGING CONFIGURATION
# ============================================================================

LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
LOG_FILE = BASE_DIR / "logs" / "linkedin_bot.log"

# Create logs directory
LOG_FILE.parent.mkdir(exist_ok=True)

# ============================================================================
# SCORING WEIGHTS
# ============================================================================

SCORING_WEIGHTS = {
    "mega_project_relevance": 0.40,  # 40% - Connection to Saudi mega-projects
    "decision_influence": 0.35,  # 35% - Role/title influence
    "sector_alignment": 0.25,  # 25% - Sector priority match
}

# ============================================================================
# MESSAGE TEMPLATE CONFIGURATION
# ============================================================================

INITIAL_MESSAGE_TEMPLATES = {
    "strategic_elite": [
        "Dear {name}, your leadership in {sector} at {company} is truly impressive. I'd love to connect and explore potential synergies in the Saudi market.",
        "Hello {name}, your work at {company} in {sector} aligns with some exciting initiatives we're pursuing. Let's connect.",
    ],
    "high_value": [
        "Hi {name}, I'm impressed by your profile and would welcome the opportunity to connect.",
        "Hello {name}, I'd like to connect with professionals in your space.",
    ],
    "observe": [
        "Hi {name}, I'd like to add you to my professional network.",
    ],
}

FOLLOWUP_MESSAGE_TEMPLATES = {
    "strategic_elite": [
        "Dear {name}, I wanted to follow up on my previous message. Given your expertise in {sector}, I believe there's significant opportunity for collaboration.",
        "Hello {name}, following up on my connection request. Your insights on {topic} would be invaluable.",
    ],
    "high_value": [
        "Hi {name}, just following up on my connection request.",
    ],
}

# ============================================================================
# COMMENT TEMPLATES (for engagement)
# ============================================================================

COMMENT_TEMPLATES = {
    "tier_s": [
        "This is exactly the kind of innovation Saudi Arabia needs. Exciting times ahead!",
        "Your insights on {topic} are invaluable. Great perspective!",
    ],
    "tier_a": [
        "Interesting perspective on {topic}. Thanks for sharing!",
        "Great points! This is relevant to the region's transformation.",
    ],
    "tier_b": [
        "Thank you for sharing this.",
        "Agreed on this point.",
    ],
}

# ============================================================================
# HASHTAG PRIORITIES
# ============================================================================

TARGET_HASHTAGS = [
    "#SaudiArabia",
    "#NEOM",
    "#Vision2030",
    "#Gulf",
    "#Infrastructure",
    "#Construction",
    "#AI",
    "#Innovation",
    "#SmartCity",
    "#DigitalTransformation",
]

# ============================================================================
# INDUSTRY TARGETS
# ============================================================================

TARGET_INDUSTRIES = [
    "Construction",
    "Technology",
    "Oil & Gas",
    "Finance",
    "Infrastructure",
    "Real Estate",
    "Manufacturing",
    "Logistics",
    "Defense",
    "Healthcare",
    "Education",
    "Tourism",
    "Renewable Energy",
]

# ============================================================================
# COMPANY TARGETS (Key Saudi/Regional Entities)
# ============================================================================

TARGET_COMPANIES = [
    "Saudi Aramco",
    "Saudi Basic Industries Corporation",
    "Sabic",
    "ACWA Power",
    "Almarai",
    "STC Group",
    "Saudi Arabian Mining Company",
    "Saudi Arabian Oil Company",
    "King Abdullah University of Science and Technology",
    "Saudi Arabian General Investment Authority",
    "Public Investment Fund",
    "Saudi Railway Company",
    "Saudi Airlines",
    "King Faisal Specialist Hospital",
    "NEOM Company",
    "Qiddiya Investment Company",
    "Red Sea Development Company",
]

# ============================================================================
# CONFIGURATION EXPORTS
# ============================================================================

def get_config() -> Dict:
    """Return complete configuration as a dictionary."""
    return {
        "linkedin_email": LINKEDIN_EMAIL,
        "max_comments": MAX_COMMENTS_PER_RUN,
        "max_likes": MAX_LIKES_PER_RUN,
        "max_connections": MAX_CONNECTIONS_PER_RUN,
        "max_messages": MAX_MESSAGES_PER_RUN,
        "score_thresholds": {
            "strategic_elite": SCORE_STRATEGIC_ELITE,
            "high_value": SCORE_HIGH_VALUE,
            "observe": SCORE_OBSERVE,
        },
        "scoring_weights": SCORING_WEIGHTS,
        "mega_projects": SAUDI_MEGA_PROJECTS,
        "target_regions": TARGET_REGIONS,
        "target_industries": TARGET_INDUSTRIES,
        "target_companies": TARGET_COMPANIES,
        # Zero-Cost IP Strategy Settings
        "ip_strategy": IP_STRATEGY,
        "zero_cost_strategy": ZERO_COST_IP_STRATEGY,
        "accept_impossible_travel_risk": ACCEPT_IMPOSSIBLE_TRAVEL_RISK,
        "travel_risk_cooldown_hours": TRAVEL_RISK_COOLDOWN_HOURS,
        "target_geography": TARGET_GEOGRAPHY,
        "expected_ip_location": EXPECTED_IP_LOCATION,
    }
