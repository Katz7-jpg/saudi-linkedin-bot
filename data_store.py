"""
Data Store Module for Saudi LinkedIn Autonomous Intelligence System.

This module provides lightweight JSON-based storage for leads,
engagement history, and messages.
"""

import json
import logging
from pathlib import Path
from typing import Dict, List, Optional
from datetime import datetime
from dataclasses import asdict, dataclass, field

from config import (
    DATA_DIR,
    LEADS_FILE,
    ENGAGEMENT_LOG_FILE,
    MESSAGES_FILE,
)

logger = logging.getLogger(__name__)


# ============================================================================
# DATA CLASSES
# ============================================================================

@dataclass
class LeadRecord:
    """Represents a stored lead."""
    profile_id: str
    name: str
    headline: str
    company: str
    location: str
    industry: str
    connection_status: str  # not_connected, connected, pending
    connection_degree: str
    
    # Scores
    total_score: float = 0.0
    tier: str = "observe"
    mega_project_score: float = 0.0
    decision_influence_score: float = 0.0
    sector_alignment_score: float = 0.0
    
    # Sector info
    primary_sector: str = ""
    keywords_matched: List[str] = field(default_factory=list)
    
    # Engagement
    engagement_count: int = 0
    last_engaged: Optional[str] = None
    
    # Metadata
    discovered_at: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    updated_at: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    profile_url: str = ""


@dataclass
class EngagementRecord:
    """Represents an engagement action."""
    engagement_id: str
    profile_id: str
    action: str  # connect, like, comment, message
    timestamp: str
    success: bool
    details: str = ""


@dataclass
class MessageRecord:
    """Represents a sent message."""
    message_id: str
    profile_id: str
    profile_name: str
    content: str
    message_type: str
    tier: str
    sent_at: str
    status: str  # sent, failed, pending


# ============================================================================
# DATA STORE CLASS
# ============================================================================

class DataStore:
    """
    JSON-based data store for leads and engagement.
    
    Provides persistence using JSON files:
    - leads.json: All discovered leads
    - engagement_log.json: All engagement actions
    - messages.json: All sent messages
    """
    
    def __init__(
        self,
        data_dir: Path = DATA_DIR,
        leads_file: Path = LEADS_FILE,
        engagement_file: Path = ENGAGEMENT_LOG_FILE,
        messages_file: Path = MESSAGES_FILE,
    ):
        """
        Initialize the data store.
        
        Args:
            data_dir: Directory for data files
            leads_file: Leads data file
            engagement_file: Engagement log file
            messages_file: Messages file
        """
        self.data_dir = data_dir
        self.leads_file = leads_file
        self.engagement_file = engagement_file
        self.messages_file = messages_file
        
        # Ensure data directory exists
        self.data_dir.mkdir(exist_ok=True)
        
        # Initialize files if they don't exist
        self._init_file(self.leads_file, {"leads": []})
        self._init_file(self.engagement_file, {"engagements": []})
        self._init_file(self.messages_file, {"messages": []})
        
        logger.info(f"DataStore initialized at {data_dir}")
    
    def _init_file(self, filepath: Path, default_data: Dict):
        """Initialize a JSON file with default data if it doesn't exist."""
        if not filepath.exists():
            with open(filepath, "w") as f:
                json.dump(default_data, f, indent=2)
    
    def _read_json(self, filepath: Path) -> Dict:
        """Read JSON data from a file."""
        try:
            with open(filepath, "r") as f:
                return json.load(f)
        except json.JSONDecodeError as e:
            logger.error(f"Error reading {filepath}: {e}")
            return {}
        except FileNotFoundError:
            logger.warning(f"File not found: {filepath}")
            return {}
    
    def _write_json(self, filepath: Path, data: Dict):
        """Write JSON data to a file."""
        try:
            with open(filepath, "w") as f:
                json.dump(data, f, indent=2)
        except Exception as e:
            logger.error(f"Error writing to {filepath}: {e}")
    
    # ==========================================================================
    # LEAD OPERATIONS
    # ==========================================================================
    
    def save_lead(self, lead: LeadRecord) -> bool:
        """
        Save or update a lead.
        
        Args:
            lead: Lead record to save
            
        Returns:
            True if successful
        """
        data = self._read_json(self.leads_file)
        leads = data.get("leads", [])
        
        # Check if lead exists
        existing_index = None
        for i, existing in enumerate(leads):
            if existing.get("profile_id") == lead.profile_id:
                existing_index = i
                break
        
        # Update lead data
        lead.updated_at = datetime.utcnow().isoformat()
        lead_dict = asdict(lead)
        
        if existing_index is not None:
            leads[existing_index] = lead_dict
            logger.debug(f"Updated lead: {lead.profile_id}")
        else:
            leads.append(lead_dict)
            logger.debug(f"Added new lead: {lead.profile_id}")
        
        data["leads"] = leads
        self._write_json(self.leads_file, data)
        
        return True
    
    def get_lead(self, profile_id: str) -> Optional[LeadRecord]:
        """
        Get a lead by profile ID.
        
        Args:
            profile_id: Profile ID
            
        Returns:
            Lead record or None
        """
        data = self._read_json(self.leads_file)
        leads = data.get("leads", [])
        
        for lead_data in leads:
            if lead_data.get("profile_id") == profile_id:
                # Filter out None values for optional fields
                return LeadRecord(**{
                    k: v for k, v in lead_data.items()
                    if v is not None
                })
        
        return None
    
    def get_all_leads(self) -> List[LeadRecord]:
        """
        Get all stored leads.
        
        Returns:
            List of lead records
        """
        data = self._read_json(self.leads_file)
        leads = data.get("leads", [])
        
        return [
            LeadRecord(**{
                k: v for k, v in lead_data.items()
                if v is not None
            })
            for lead_data in leads
        ]
    
    def get_leads_by_tier(self, tier: str) -> List[LeadRecord]:
        """
        Get leads filtered by tier.
        
        Args:
            tier: Tier to filter by
            
        Returns:
            List of lead records
        """
        all_leads = self.get_all_leads()
        return [lead for lead in all_leads if lead.tier == tier]
    
    def get_leads_by_score(self, min_score: float = 0, max_score: float = 100) -> List[LeadRecord]:
        """
        Get leads within a score range.
        
        Args:
            min_score: Minimum score
            max_score: Maximum score
            
        Returns:
            List of lead records
        """
        all_leads = self.get_all_leads()
        return [
            lead for lead in all_leads
            if min_score <= lead.total_score <= max_score
        ]
    
    def delete_lead(self, profile_id: str) -> bool:
        """
        Delete a lead.
        
        Args:
            profile_id: Profile ID to delete
            
        Returns:
            True if successful
        """
        data = self._read_json(self.leads_file)
        leads = data.get("leads", [])
        
        original_count = len(leads)
        leads = [l for l in leads if l.get("profile_id") != profile_id]
        
        if len(leads) < original_count:
            data["leads"] = leads
            self._write_json(self.leads_file, data)
            logger.info(f"Deleted lead: {profile_id}")
            return True
        
        return False
    
    def update_engagement(self, profile_id: str) -> bool:
        """
        Update engagement count and timestamp for a lead.
        
        Args:
            profile_id: Profile ID
            
        Returns:
            True if successful
        """
        lead = self.get_lead(profile_id)
        if lead:
            lead.engagement_count += 1
            lead.last_engaged = datetime.utcnow().isoformat()
            return self.save_lead(lead)
        
        return False
    
    # ==========================================================================
    # ENGAGEMENT LOG OPERATIONS
    # ==========================================================================
    
    def log_engagement(
        self,
        profile_id: str,
        action: str,
        success: bool,
        details: str = "",
    ) -> bool:
        """
        Log an engagement action.
        
        Args:
            profile_id: Profile ID
            action: Action type
            success: Whether action was successful
            details: Additional details
            
        Returns:
            True if successful
        """
        data = self._read_json(self.engagement_file)
        engagements = data.get("engagements", [])
        
        engagement = EngagementRecord(
            engagement_id=f"eng_{datetime.utcnow().timestamp()}",
            profile_id=profile_id,
            action=action,
            timestamp=datetime.utcnow().isoformat(),
            success=success,
            details=details,
        )
        
        engagements.append(asdict(engagement))
        data["engagements"] = engagements
        self._write_json(self.engagement_file, data)
        
        return True
    
    def get_engagement_history(
        self,
        profile_id: Optional[str] = None,
        action: Optional[str] = None,
        limit: int = 100,
    ) -> List[EngagementRecord]:
        """
        Get engagement history.
        
        Args:
            profile_id: Optional profile filter
            action: Optional action filter
            limit: Maximum records to return
            
        Returns:
            List of engagement records
        """
        data = self._read_json(self.engagement_file)
        engagements = data.get("engagements", [])
        
        filtered = engagements
        
        if profile_id:
            filtered = [e for e in filtered if e.get("profile_id") == profile_id]
        
        if action:
            filtered = [e for e in filtered if e.get("action") == action]
        
        # Sort by timestamp descending and limit
        filtered = sorted(filtered, key=lambda x: x.get("timestamp", ""), reverse=True)
        filtered = filtered[:limit]
        
        return [EngagementRecord(**e) for e in filtered]
    
    # ==========================================================================
    # MESSAGE OPERATIONS
    # ==========================================================================
    
    def save_message(
        self,
        profile_id: str,
        profile_name: str,
        content: str,
        message_type: str,
        tier: str,
        status: str = "sent",
    ) -> bool:
        """
        Save a sent message.
        
        Args:
            profile_id: Profile ID
            profile_name: Profile name
            content: Message content
            message_type: Message type
            tier: Lead tier
            status: Message status
            
        Returns:
            True if successful
        """
        data = self._read_json(self.messages_file)
        messages = data.get("messages", [])
        
        message = MessageRecord(
            message_id=f"msg_{datetime.utcnow().timestamp()}",
            profile_id=profile_id,
            profile_name=profile_name,
            content=content,
            message_type=message_type,
            tier=tier,
            sent_at=datetime.utcnow().isoformat(),
            status=status,
        )
        
        messages.append(asdict(message))
        data["messages"] = messages
        self._write_json(self.messages_file, data)
        
        return True
    
    def get_messages(
        self,
        profile_id: Optional[str] = None,
        limit: int = 100,
    ) -> List[MessageRecord]:
        """
        Get message history.
        
        Args:
            profile_id: Optional profile filter
            limit: Maximum records to return
            
        Returns:
            List of message records
        """
        data = self._read_json(self.messages_file)
        messages = data.get("messages", [])
        
        if profile_id:
            messages = [m for m in messages if m.get("profile_id") == profile_id]
        
        # Sort by sent_at descending and limit
        messages = sorted(messages, key=lambda x: x.get("sent_at", ""), reverse=True)
        messages = messages[:limit]
        
        return [MessageRecord(**m) for m in messages]
    
    # ==========================================================================
    # STATISTICS
    # ==========================================================================
    
    def get_statistics(self) -> Dict:
        """
        Get storage statistics.
        
        Returns:
            Dictionary with statistics
        """
        leads = self.get_all_leads()
        
        stats = {
            "total_leads": len(leads),
            "leads_by_tier": {
                "strategic_elite": len([l for l in leads if l.tier == "strategic_elite"]),
                "high_value": len([l for l in leads if l.tier == "high_value"]),
                "observe": len([l for l in leads if l.tier == "observe"]),
            },
            "connection_status": {
                "connected": len([l for l in leads if l.connection_status == "connected"]),
                "pending": len([l for l in leads if l.connection_status == "pending"]),
                "not_connected": len([l for l in leads if l.connection_status == "not_connected"]),
            },
            "average_score": sum(l.total_score for l in leads) / len(leads) if leads else 0,
            "total_engagements": len(self.get_engagement_history(limit=10000)),
            "total_messages": len(self.get_messages(limit=10000)),
        }
        
        return stats
    
    def export_leads(self, filepath: Path, format: str = "json") -> bool:
        """
        Export leads to a file.
        
        Args:
            filepath: Output file path
            format: Export format (json or csv)
            
        Returns:
            True if successful
        """
        leads = self.get_all_leads()
        
        if format == "json":
            with open(filepath, "w") as f:
                json.dump([asdict(lead) for lead in leads], f, indent=2)
            return True
        
        elif format == "csv":
            import csv
            
            if not leads:
                return False
            
            # Get all fields
            fields = list(asdict(leads[0]).keys())
            
            with open(filepath, "w", newline="") as f:
                writer = csv.DictWriter(f, fieldnames=fields)
                writer.writeheader()
                for lead in leads:
                    writer.writerow(asdict(lead))
            
            return True
        
        return False


# ============================================================================
# DATA STORE INSTANCE
# ============================================================================

# Global data store instance
_datastore: Optional[DataStore] = None


def get_datastore() -> DataStore:
    """Get the global data store instance."""
    global _datastore
    if _datastore is None:
        _datastore = DataStore()
    return _datastore


# ============================================================================
# EXPORTS
# ============================================================================

__all__ = [
    "LeadRecord",
    "EngagementRecord",
    "MessageRecord",
    "DataStore",
    "get_datastore",
]
