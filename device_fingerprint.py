"""
Device Fingerprint Module for Saudi LinkedIn Autonomous Intelligence System.

This module provides:
- Consistent browser fingerprint generation and caching
- Session token persistence across GitHub Actions runs
- IP consistency management
- LinkedIn login shield detection and handling

The key insight is that automation risk is NOT about action count or speed -
it's about "Do you look like the same human every time?"
"""

import os
import json
import hashlib
import logging
import time
from pathlib import Path
from typing import Optional, Dict, Any
from dataclasses import dataclass, field, asdict
from datetime import datetime, timedelta
from enum import Enum

logger = logging.getLogger(__name__)


# =============================================================================
# DATA CLASSES
# =============================================================================


class IPStrategy(Enum):
    """IP Consistency Strategy Options."""
    GITHUB_ACTIONS = "github_actions"  # Default - using GitHub's shared IPs
    SELF_HOSTED_RUNNER = "self_hosted"  # Self-hosted runner with fixed IP
    PROXY_ROTATING = "proxy_rotating"  # Proxy with rotating IPs
    LOCAL_TRIGGER = "local_trigger"  # Local machine trigger via webhook


class ShieldStatus(Enum):
    """LinkedIn shield/warning status."""
    NORMAL = "normal"
    LOGIN_VERIFICATION = "login_verification"  # Email/phone verification required
    TEMPORARY_LOCK = "temporary_lock"  # Account temporarily locked
    RESTRICTED = "restricted"  # Account restricted
    SUSPICIOUS = "suspicious"  # Suspicious activity detected
    IMPOSSIBLE_TRAVEL = "impossible_travel"  # Geographic inconsistency detected


@dataclass
class DeviceFingerprint:
    """Persistent device fingerprint for LinkedIn."""
    fingerprint_id: str
    user_agent: str
    screen_resolution: str
    timezone: str
    language: str
    platform: str
    created_at: str
    last_used_at: str
    use_count: int = 0
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return asdict(self)
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "DeviceFingerprint":
        """Create from dictionary."""
        return cls(**data)


@dataclass
class SessionToken:
    """Cached session token for LinkedIn."""
    token: str
    cookies: Dict[str, str]
    created_at: str
    expires_at: str
    is_valid: bool = True
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return asdict(self)
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "SessionToken":
        """Create from dictionary."""
        return cls(**data)


@dataclass
class ShieldStatusInfo:
    """LinkedIn shield/warning status information."""
    status: ShieldStatus
    detected_at: Optional[str] = None
    cooldown_until: Optional[str] = None
    retry_count: int = 0
    message: str = ""
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return asdict(self)
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ShieldStatusInfo":
        """Create from dictionary."""
        return cls(**data)


# =============================================================================
# FINGERPRINT GENERATOR
# =============================================================================


class DeviceFingerprintManager:
    """
    Manages device fingerprint persistence and session tokens.
    
    Key Features:
    - Generate consistent browser fingerprints
    - Cache and reuse session tokens
    - Detect and handle LinkedIn login shields
    - Support multiple IP strategies
    """
    
    # Default consistent fingerprint values for GitHub Actions
    DEFAULT_USER_AGENT = (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    )
    
    DEFAULT_SCREEN_RESOLUTION = "1920x1080"
    DEFAULT_TIMEZONE = "Asia/Riyadh"
    DEFAULT_LANGUAGE = "en-US"
    DEFAULT_PLATFORM = "Win32"
    
    # Session token cache file
    TOKEN_CACHE_FILE = "data/session_token.json"
    FINGERPRINT_FILE = "data/device_fingerprint.json"
    SHIELD_STATUS_FILE = "data/shield_status.json"
    
    def __init__(
        self,
        base_dir: Optional[Path] = None,
        use_proxy: bool = False,
        proxy_url: str = "",
    ):
        """
        Initialize the device fingerprint manager.
        
        Args:
            base_dir: Base directory for the bot (defaults to module location)
            use_proxy: Whether to use a proxy for requests
            proxy_url: Proxy URL if use_proxy is True
        """
        self.base_dir = base_dir or Path(__file__).parent
        self.use_proxy = use_proxy
        self.proxy_url = proxy_url
        
        # Ensure data directory exists
        self.data_dir = self.base_dir / "data"
        self.data_dir.mkdir(exist_ok=True)
        
        # Load existing fingerprint and tokens
        self.fingerprint: Optional[DeviceFingerprint] = self._load_fingerprint()
        self.session_token: Optional[SessionToken] = self._load_session_token()
        self.shield_status: ShieldStatusInfo = self._load_shield_status()
        
        logger.info(
            f"DeviceFingerprintManager initialized "
            f"(fingerprint_exists={self.fingerprint is not None}, "
            f"token_valid={self.session_token is not None and self.session_token.is_valid}, "
            f"shield={self.shield_status.status.value})"
        )
    
    def _get_storage_path(self, filename: str) -> Path:
        """Get the full path for a storage file."""
        return self.data_dir / filename
    
    def _load_fingerprint(self) -> Optional[DeviceFingerprint]:
        """Load existing device fingerprint or return None."""
        try:
            filepath = self._get_storage_path(self.FINGERPRINT_FILE)
            if filepath.exists():
                with open(filepath, 'r') as f:
                    data = json.load(f)
                logger.info(f"Loaded existing fingerprint: {data.get('fingerprint_id', 'unknown')}")
                return DeviceFingerprint.from_dict(data)
        except Exception as e:
            logger.warning(f"Failed to load fingerprint: {e}")
        return None
    
    def _save_fingerprint(self):
        """Save device fingerprint to disk."""
        try:
            filepath = self._get_storage_path(self.FINGERPRINT_FILE)
            with open(filepath, 'w') as f:
                json.dump(self.fingerprint.to_dict(), f, indent=2)
            logger.info(f"Saved fingerprint to {filepath}")
        except Exception as e:
            logger.error(f"Failed to save fingerprint: {e}")
    
    def _load_session_token(self) -> Optional[SessionToken]:
        """Load existing session token or return None."""
        try:
            filepath = self._get_storage_path(self.TOKEN_CACHE_FILE)
            if filepath.exists():
                with open(filepath, 'r') as f:
                    data = json.load(f)
                
                # Check if token is still valid
                token = SessionToken.from_dict(data)
                if token.is_valid:
                    # Check expiration
                    expires_at = datetime.fromisoformat(token.expires_at.replace('Z', '+00:00'))
                    if datetime.now(expires_at.tzinfo) > expires_at:
                        logger.warning("Session token has expired")
                        token.is_valid = False
                        self._save_session_token(token)
                return token
        except Exception as e:
            logger.warning(f"Failed to load session token: {e}")
        return None
    
    def _save_session_token(self, token: SessionToken):
        """Save session token to disk."""
        try:
            filepath = self._get_storage_path(self.TOKEN_CACHE_FILE)
            with open(filepath, 'w') as f:
                json.dump(token.to_dict(), f, indent=2)
            logger.info(f"Saved session token (expires: {token.expires_at})")
        except Exception as e:
            logger.error(f"Failed to save session token: {e}")
    
    def _load_shield_status(self) -> ShieldStatusInfo:
        """Load existing shield status or return normal."""
        try:
            filepath = self._get_storage_path(self.SHIELD_STATUS_FILE)
            if filepath.exists():
                with open(filepath, 'r') as f:
                    data = json.load(f)
                return ShieldStatusInfo.from_dict(data)
        except Exception as e:
            logger.warning(f"Failed to load shield status: {e}")
        return ShieldStatusInfo(status=ShieldStatus.NORMAL)
    
    def _save_shield_status(self, status: ShieldStatusInfo):
        """Save shield status to disk."""
        try:
            filepath = self._get_storage_path(self.SHIELD_STATUS_FILE)
            with open(filepath, 'w') as f:
                json.dump(status.to_dict(), f, indent=2)
            logger.info(f"Saved shield status: {status.status.value}")
        except Exception as e:
            logger.error(f"Failed to save shield status: {e}")
    
    def generate_fingerprint(
        self,
        user_agent: Optional[str] = None,
        screen_resolution: Optional[str] = None,
        timezone: Optional[str] = None,
        language: Optional[str] = None,
        platform: Optional[str] = None,
    ) -> DeviceFingerprint:
        """
        Generate a persistent device fingerprint.
        
        If a fingerprint already exists, it will be reused.
        This ensures consistent identity across GitHub Actions runs.
        
        Args:
            user_agent: Browser user agent string
            screen_resolution: Screen resolution (e.g., "1920x1080")
            timezone: Timezone (e.g., "Asia/Riyadh")
            language: Browser language (e.g., "en-US")
            platform: Platform string (e.g., "Win32")
            
        Returns:
            DeviceFingerprint instance
        """
        # Check if we already have a fingerprint
        if self.fingerprint:
            # Update last used time and count
            self.fingerprint.last_used_at = datetime.utcnow().isoformat()
            self.fingerprint.use_count += 1
            self._save_fingerprint()
            logger.info(f"Reusing existing fingerprint: {self.fingerprint.fingerprint_id}")
            return self.fingerprint
        
        # Generate new fingerprint
        now = datetime.utcnow().isoformat()
        
        # Use provided values or defaults
        ua = user_agent or self.DEFAULT_USER_AGENT
        sr = screen_resolution or self.DEFAULT_SCREEN_RESOLUTION
        tz = timezone or self.DEFAULT_TIMEZONE
        lang = language or self.DEFAULT_LANGUAGE
        plat = platform or self.DEFAULT_PLATFORM
        
        # Create a consistent fingerprint ID based on these values
        fingerprint_input = f"{ua}|{sr}|{tz}|{lang}|{plat}|linkedin-bot-v1"
        fingerprint_id = hashlib.sha256(fingerprint_input.encode()).hexdigest()[:16]
        
        self.fingerprint = DeviceFingerprint(
            fingerprint_id=fingerprint_id,
            user_agent=ua,
            screen_resolution=sr,
            timezone=tz,
            language=lang,
            platform=plat,
            created_at=now,
            last_used_at=now,
            use_count=1,
        )
        
        self._save_fingerprint()
        logger.info(f"Generated new fingerprint: {self.fingerprint.fingerprint_id}")
        
        return self.fingerprint
    
    def get_fingerprint(self) -> DeviceFingerprint:
        """
        Get the current device fingerprint, generating one if needed.
        
        Returns:
            DeviceFingerprint instance
        """
        if not self.fingerprint:
            return self.generate_fingerprint()
        return self.fingerprint
    
    def get_fingerprint_headers(self) -> Dict[str, str]:
        """
        Get HTTP headers that mimic the stored fingerprint.
        
        Returns:
            Dictionary of HTTP headers
        """
        fp = self.get_fingerprint()
        return {
            "User-Agent": fp.user_agent,
            "Accept-Language": fp.language,
            # LinkedIn-specific headers
            "X-LinkedIn-ClientType": "BROWSER",
            "X-LinkedIn-ClientVersion": "5.0.0",
        }
    
    def get_proxy_config(self) -> Optional[Dict[str, str]]:
        """
        Get proxy configuration if enabled.
        
        Returns:
            Proxy configuration dict or None
        """
        if not self.use_proxy or not self.proxy_url:
            return None
        
        return {
            "http": self.proxy_url,
            "https": self.proxy_url,
        }
    
    # =========================================================================
    # SESSION TOKEN MANAGEMENT
    # =========================================================================
    
    def cache_session_token(
        self,
        token: str,
        cookies: Optional[Dict[str, str]] = None,
        expires_in_hours: int = 24,
    ):
        """
        Cache a session token for reuse across runs.
        
        Args:
            token: Session token string
            cookies: Dictionary of cookies to cache
            expires_in_hours: Hours until token expires
        """
        now = datetime.utcnow()
        expires_at = now + timedelta(hours=expires_in_hours)
        
        self.session_token = SessionToken(
            token=token,
            cookies=cookies or {},
            created_at=now.isoformat(),
            expires_at=expires_at.isoformat(),
            is_valid=True,
        )
        
        self._save_session_token(self.session_token)
        logger.info(f"Cached session token (expires: {expires_at.isoformat()})")
    
    def get_session_token(self) -> Optional[SessionToken]:
        """
        Get cached session token if valid.
        
        Returns:
            SessionToken if valid, None otherwise
        """
        if not self.session_token:
            logger.info("No cached session token found")
            return None
        
        if not self.session_token.is_valid:
            logger.warning("Cached session token is marked invalid")
            return None
        
        # Check expiration
        expires_at = datetime.fromisoformat(
            self.session_token.expires_at.replace('Z', '+00:00')
        )
        if datetime.now(expires_at.tzinfo) > expires_at:
            logger.warning("Cached session token has expired")
            self.session_token.is_valid = False
            self._save_session_token(self.session_token)
            return None
        
        logger.info("Using cached session token")
        return self.session_token
    
    def invalidate_session_token(self):
        """Invalidate the cached session token."""
        if self.session_token:
            self.session_token.is_valid = False
            self._save_session_token(self.session_token)
            logger.info("Session token invalidated")
    
    def is_session_valid(self) -> bool:
        """
        Check if current session is valid.
        
        Returns:
            True if session token is valid
        """
        return self.get_session_token() is not None
    
    # =========================================================================
    # LINKEDIN LOGIN SHIELD DETECTION
    # =========================================================================
    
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
        response_lower = response_text.lower()
        
        # Check for login verification
        verification_indicators = [
            "verify your identity",
            "login verification",
            "email verification",
            "phone verification",
            "two-step verification",
            "enter the code",
            "security check",
        ]
        
        # Check for account lock
        lock_indicators = [
            "account temporarily locked",
            "too many failed attempts",
            "account locked",
            "try again later",
            "restricted account",
        ]
        
        # Check for suspicious activity
        suspicious_indicators = [
            "suspicious activity",
            "unusual login",
            "new device",
            "we noticed a new login",
        ]
        
        # Determine status
        if any(indicator in response_lower for indicator in lock_indicators):
            new_status = ShieldStatus.TEMPORARY_LOCK
        elif any(indicator in response_lower for indicator in verification_indicators):
            new_status = ShieldStatus.LOGIN_VERIFICATION
        elif any(indicator in response_lower for indicator in suspicious_indicators):
            new_status = ShieldStatus.SUSPICIOUS
        elif status_code == 403 or status_code == 429:
            # Rate limited or forbidden
            new_status = ShieldStatus.RESTRICTED
        else:
            new_status = ShieldStatus.NORMAL
        
        # Update status if changed
        if new_status != self.shield_status.status:
            logger.warning(f"Shield status changed: {self.shield_status.status.value} -> {new_status.value}")
            self.shield_status = ShieldStatusInfo(
                status=new_status,
                detected_at=datetime.utcnow().isoformat(),
                cooldown_until=None,
                retry_count=self.shield_status.retry_count,
                message=self._get_shield_message(new_status),
            )
            self._save_shield_status(self.shield_status)
        
        return new_status
    
    def _get_shield_message(self, status: ShieldStatus) -> str:
        """Get descriptive message for shield status."""
        messages = {
            ShieldStatus.NORMAL: "No issues detected",
            ShieldStatus.LOGIN_VERIFICATION: "LinkedIn requires identity verification",
            ShieldStatus.TEMPORARY_LOCK: "Account is temporarily locked due to suspicious activity",
            ShieldStatus.RESTRICTED: "Account has been rate limited or restricted",
            ShieldStatus.SUSPICIOUS: "LinkedIn detected unusual login pattern",
            ShieldStatus.IMPOSSIBLE_TRAVEL: "LinkedIn detected impossible travel - geographic inconsistency",
        }
        return messages.get(status, "Unknown status")
    
    def get_shield_status(self) -> ShieldStatusInfo:
        """
        Get current shield status.
        
        Returns:
            ShieldStatusInfo with current status details
        """
        # Check if we're in cooldown period
        if self.shield_status.cooldown_until:
            cooldown_end = datetime.fromisoformat(
                self.shield_status.cooldown_until.replace('Z', '+00:00')
            )
            if datetime.now(cooldown_end.tzinfo) < cooldown_end:
                remaining = (cooldown_end - datetime.now(cooldown_end.tzinfo)).total_seconds()
                logger.info(f"In cooldown period: {remaining:.0f}s remaining")
                return self.shield_status
            else:
                # Cooldown period ended, reset to normal
                logger.info("Cooldown period ended, resetting status")
                self.shield_status = ShieldStatusInfo(status=ShieldStatus.NORMAL)
                self._save_shield_status(self.shield_status)
        
        return self.shield_status
    
    def apply_cooldown(self, cooldown_minutes: int = 30):
        """
        Apply a cooldown period before retrying.
        
        Args:
            cooldown_minutes: Minutes to wait before retry
        """
        cooldown_until = datetime.utcnow() + timedelta(minutes=cooldown_minutes)
        self.shield_status.cooldown_until = cooldown_until.isoformat()
        self.shield_status.retry_count += 1
        self._save_shield_status(self.shield_status)
        logger.warning(
            f"Applied {cooldown_minutes} minute cooldown "
            f"(retry #{self.shield_status.retry_count})"
        )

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
        response_lower = response_text.lower()
        
        # Indicators of impossible travel warning
        travel_indicators = [
            "unusual login location",
            "new location detected",
            "login from a new location",
            "suspicious location",
            "impossible travel",
            "we noticed a login from",
            "unusual activity",
            "unrecognized location",
        ]
        
        detected = False
        
        # Check response text
        if any(indicator in response_lower for indicator in travel_indicators):
            logger.warning("Impossible travel detected in response")
            detected = True
        
        # Check if detected location differs significantly
        if detected_location:
            expected_location = os.getenv("LINKEDIN_EXPECTED_IP_LOCATION", "Riyadh")
            if detected_location.lower() != expected_location.lower():
                logger.warning(
                    f"Location mismatch detected: expected {expected_location}, "
                    f"got {detected_location}"
                )
                detected = True
        
        if detected:
            # Update shield status
            self.shield_status = ShieldStatusInfo(
                status=ShieldStatus.IMPOSSIBLE_TRAVEL,
                detected_at=datetime.utcnow().isoformat(),
                cooldown_until=None,
                retry_count=self.shield_status.retry_count,
                message=f"Impossible travel detected: {detected_location}",
            )
            self._save_shield_status(self.shield_status)
            
            # Apply extended cooldown (1 week by default)
            travel_cooldown_hours = int(os.getenv("LINKEDIN_TRAVEL_COOLDOWN", "168"))
            self.apply_travel_cooldown(hours=travel_cooldown_hours)
            
            return True
        
        return False

    def apply_travel_cooldown(self, hours: int = 168):
        """
        Apply extended cooldown for impossible travel detection.
        
        Args:
            hours: Hours to wait (default 168 = 1 week)
        """
        cooldown_until = datetime.utcnow() + timedelta(hours=hours)
        self.shield_status.cooldown_until = cooldown_until.isoformat()
        self.shield_status.retry_count += 1
        self._save_shield_status(self.shield_status)
        logger.warning(
            f"Applied {hours}-hour travel cooldown "
            f"(retry #{self.shield_status.retry_count})"
        )
    
    def is_action_allowed(self) -> bool:
        """
        Check if actions are currently allowed.
        
        Returns:
            True if no shield is blocking actions
        """
        status = self.get_shield_status()
        
        if status.status == ShieldStatus.NORMAL:
            return True
        
        if status.status == ShieldStatus.TEMPORARY_LOCK:
            logger.error("Action blocked: Account temporarily locked")
            return False
        
        if status.status == ShieldStatus.RESTRICTED:
            logger.error("Action blocked: Account restricted")
            return False
        
        if status.status == ShieldStatus.LOGIN_VERIFICATION:
            logger.error("Action blocked: Login verification required")
            return False
        
        if status.status == ShieldStatus.SUSPICIOUS:
            # Allow but warn
            logger.warning("Action allowed with suspicious status warning")
            return True
        
        if status.status == ShieldStatus.IMPOSSIBLE_TRAVEL:
            # Block and log
            logger.error(
                f"Action blocked: Impossible travel detected. "
                f"Cooldown until: {status.cooldown_until}"
            )
            return False
        
        return True
    
    def reset_shield_status(self):
        """Reset shield status to normal."""
        self.shield_status = ShieldStatusInfo(status=ShieldStatus.NORMAL)
        self._save_shield_status(self.shield_status)

    def update_shield_status(self, status: ShieldStatus, message: str = ""):
        """
        Update shield status with custom message.
        
        Args:
            status: New shield status
            message: Optional message describing the status
        """
        if message:
            shield_message = message
        else:
            shield_message = self._get_shield_message(status)
        
        self.shield_status = ShieldStatusInfo(
            status=status,
            detected_at=datetime.utcnow().isoformat(),
            cooldown_until=None,
            retry_count=self.shield_status.retry_count,
            message=shield_message,
        )
        self._save_shield_status(self.shield_status)
        logger.info(f"Shield status updated to: {status.value}")
        logger.info("Shield status reset to normal")
    
    # =========================================================================
    # IP STRATEGY MANAGEMENT
    # =========================================================================
    
    def get_ip_strategy(self) -> IPStrategy:
        """
        Determine the best IP strategy based on configuration.
        
        Returns:
            IPStrategy to use
        """
        if self.use_proxy:
            return IPStrategy.PROXY_ROTATING
        
        # Check for self-hosted runner environment
        if os.getenv("RUNNER_NAME") or os.getenv("RUNNER_ID"):
            # Likely a self-hosted runner
            return IPStrategy.SELF_HOSTED_RUNNER
        
        # Default to GitHub Actions (shared IPs)
        return IPStrategy.GITHUB_ACTIONS
    
    def get_connection_config(self) -> Dict[str, Any]:
        """
        Get complete connection configuration.
        
        Returns:
            Dictionary with all connection settings
        """
        fp = self.get_fingerprint()
        strategy = self.get_ip_strategy()
        
        config = {
            "fingerprint": fp.to_dict(),
            "ip_strategy": strategy.value,
            "headers": self.get_fingerprint_headers(),
            "proxy": self.get_proxy_config(),
            "shield_status": self.get_shield_status().to_dict(),
        }
        
        return config


# =============================================================================
# FACTORY FUNCTIONS
# =============================================================================


def create_fingerprint_manager(
    base_dir: Optional[Path] = None,
    use_proxy: bool = False,
    proxy_url: str = "",
) -> DeviceFingerprintManager:
    """
    Create a device fingerprint manager with configuration from environment.
    
    Args:
        base_dir: Base directory for the bot
        use_proxy: Whether to use proxy
        proxy_url: Proxy URL
        
    Returns:
        Configured DeviceFingerprintManager
    """
    # Get configuration from environment
    use_proxy = use_proxy or os.getenv("LINKEDIN_USE_PROXY", "false").lower() == "true"
    proxy_url = proxy_url or os.getenv("LINKEDIN_PROXY_URL", "")
    
    return DeviceFingerprintManager(
        base_dir=base_dir,
        use_proxy=use_proxy,
        proxy_url=proxy_url,
    )


# =============================================================================
# EXPORTS
# =============================================================================


__all__ = [
    "DeviceFingerprint",
    "SessionToken",
    "ShieldStatus",
    "ShieldStatusInfo",
    "IPStrategy",
    "DeviceFingerprintManager",
    "create_fingerprint_manager",
]
