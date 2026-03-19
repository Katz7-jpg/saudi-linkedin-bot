"""
Lead Scoring Engine for Saudi LinkedIn Autonomous Intelligence System.

This module implements the lead scoring algorithm with tiers:
- Strategic Elite: 85+ points (Immediate engagement)
- High Value: 70-84 points (Standard engagement)
- Observe: <70 points (Monitor only)
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple
from datetime import datetime
import re

from config import (
    SCORE_STRATEGIC_ELITE,
    SCORE_HIGH_VALUE,
    SCORE_OBSERVE,
    SCORING_WEIGHTS,
    SAUDI_MEGA_PROJECTS,
    TARGET_REGIONS,
    TARGET_COMPANIES,
    TARGET_INDUSTRIES,
)
from sector_priorities import (
    match_sector,
    get_tier_score,
    SectorTier,
)


@dataclass
class Lead:
    """Represents a potential lead from LinkedIn."""
    profile_id: str
    name: str
    headline: str
    company: str
    location: str
    industry: str = ""
    connection_degree: str = ""  # 1st, 2nd, 3rd
    profile_url: str = ""
    
    # Scoring breakdown
    mega_project_score: float = 0.0
    decision_influence_score: float = 0.0
    sector_alignment_score: float = 0.0
    total_score: float = 0.0
    
    # Classification
    tier: str = "observe"  # strategic_elite, high_value, observe
    
    # Metadata
    discovered_at: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    last_engaged: Optional[str] = None
    engagement_count: int = 0
    
    # Content for engagement
    recent_posts: List[str] = field(default_factory=list)
    primary_sector: str = ""
    keywords_matched: List[str] = field(default_factory=list)


@dataclass
class ScoringWeights:
    """Weights for different scoring components."""
    mega_project_relevance: float = SCORING_WEIGHTS["mega_project_relevance"]
    decision_influence: float = SCORING_WEIGHTS["decision_influence"]
    sector_alignment: float = SCORING_WEIGHTS["sector_alignment"]


# ============================================================================
# DECISION INFLUENCE PATTERNS
# ============================================================================

# C-level executives (highest influence)
EXECUTIVE_TITLES = [
    r"\bCEO\b",
    r"\bCOO\b",
    r"\bCFO\b",
    r"\bCTO\b",
    r"\bCMO\b",
    r"\bCIO\b",
    r"\bChief\b",
    r"\bPresident\b",
    r"\bVice Chairman\b",
    r"\bChairman\b",
    r"\bBoard Member\b",
    r"\bManaging Director\b",
    r"\bExecutive Director\b",
]

# Senior Management (high influence)
SENIOR_MANAGER_TITLES = [
    r"\bVP\b",
    r"\bVice President\b",
    r"\bSVP\b",
    r"\bEVP\b",
    r"\bExecutive Vice President\b",
    r"\bSenior Vice President\b",
    r"\bDirector\b",
    r"\bHead of\b",
    r"\bChief\b",
    r"\bGeneral Manager\b",
    r"\bRegional Manager\b",
    r"\bArea Manager\b",
]

# Mid-level Management (medium influence)
MID_MANAGER_TITLES = [
    r"\bManager\b",
    r"\bSupervisor\b",
    r"\bLead\b",
    r"\bTeam Lead\b",
    r"\bCoordinator\b",
    r"\bSenior\b",
    r"\bPrincipal\b",
]

# Technical roles (medium-low influence)
TECHNICAL_TITLES = [
    r"\bEngineer\b",
    r"\bArchitect\b",
    r"\bDeveloper\b",
    r"\bAnalyst\b",
    r"\bConsultant\b",
    r"\bSpecialist\b",
    r"\bTechnician\b",
    r"\bOperator\b",
]


# ============================================================================
# SCORING FUNCTIONS
# ============================================================================

def calculate_mega_project_score(profile_text: str) -> float:
    """
    Calculate score based on mega-project relevance.
    
    Args:
        profile_text: Combined text from headline, company, description
        
    Returns:
        Score from 0-100 based on mega-project relevance
    """
    text_lower = profile_text.lower()
    score = 0.0
    
    # Check for Saudi mega-projects (highest weight)
    for project in SAUDI_MEGA_PROJECTS:
        if project.lower() in text_lower:
            score += 25
    
    # Check for target regions
    for region in TARGET_REGIONS:
        if region.lower() in text_lower:
            score += 15
    
    # Check for target companies
    for company in TARGET_COMPANIES:
        if company.lower() in text_lower:
            score += 20
    
    # Check for target industries
    for industry in TARGET_INDUSTRIES:
        if industry.lower() in text_lower:
            score += 10
    
    # Cap at 100
    return min(score, 100.0)


def calculate_decision_influence_score(headline: str, company: str) -> float:
    """
    Calculate score based on decision influence (role/title).
    
    Args:
        headline: LinkedIn headline/title
        company: Company name
        
    Returns:
        Score from 0-100 based on decision influence
    """
    combined_text = f"{headline} {company}".lower()
    score = 0.0
    
    # Check executive titles
    for pattern in EXECUTIVE_TITLES:
        if re.search(pattern, combined_text, re.IGNORECASE):
            score += 40
            break
    
    # Check senior manager titles
    if score == 0:
        for pattern in SENIOR_MANAGER_TITLES:
            if re.search(pattern, combined_text, re.IGNORECASE):
                score += 30
                break
    
    # Check mid-level titles
    if score == 0:
        for pattern in MID_MANAGER_TITLES:
            if re.search(pattern, combined_text, re.IGNORECASE):
                score += 15
                break
    
    # Check technical titles (base score)
    if score == 0:
        for pattern in TECHNICAL_TITLES:
            if re.search(pattern, combined_text, re.IGNORECASE):
                score += 8
                break
    
    # Boost for large companies (proxy for larger budget authority)
    large_company_indicators = [
        "corporation", "corp", "inc", "llc", "group", "holding",
        "authority", "ministry", "fund", "investment"
    ]
    for indicator in large_company_indicators:
        if indicator in combined_text:
            score += 10
            break
    
    # Cap at 100
    return min(score, 100.0)


def calculate_sector_alignment_score(headline: str, company: str, industry: str) -> float:
    """
    Calculate score based on sector alignment with priority sectors.
    
    Args:
        headline: LinkedIn headline
        company: Company name
        industry: Industry field
        
    Returns:
        Score from 0-100 based on sector alignment
    """
    combined_text = f"{headline} {company} {industry}"
    
    # Match against sector keywords
    matches = match_sector(combined_text)
    
    if not matches:
        return 0.0
    
    # Get the best match
    best_match = matches[0]
    sector_key, sector_def, match_score = best_match
    
    # Base score from tier
    tier_score = get_tier_score(sector_def.tier)
    
    # Multiply by match confidence (0-1)
    final_score = tier_score * (0.5 + match_score * 0.5)
    
    return min(final_score, 100.0)


def classify_tier(score: float) -> str:
    """
    Classify a lead into a tier based on total score.
    
    Args:
        score: Total lead score
        
    Returns:
        Tier classification string
    """
    if score >= SCORE_STRATEGIC_ELITE:
        return "strategic_elite"
    elif score >= SCORE_HIGH_VALUE:
        return "high_value"
    else:
        return "observe"


# ============================================================================
# LEAD SCORING ENGINE
# ============================================================================

class LeadScoringEngine:
    """
    Main scoring engine for evaluating LinkedIn leads.
    
    Combines multiple scoring factors to generate a comprehensive
    lead score and tier classification.
    """
    
    def __init__(self, weights: Optional[ScoringWeights] = None):
        """
        Initialize the scoring engine.
        
        Args:
            weights: Optional custom weights for scoring components
        """
        self.weights = weights or ScoringWeights()
    
    def score_lead(self, lead: Lead) -> Lead:
        """
        Calculate complete score for a lead.
        
        Args:
            lead: Lead object to score
            
        Returns:
            Lead with populated scores and tier
        """
        # Combine profile text for analysis
        profile_text = f"{lead.headline} {lead.company} {lead.industry} {lead.location}"
        
        # Calculate individual scores
        lead.mega_project_score = calculate_mega_project_score(profile_text)
        lead.decision_influence_score = calculate_decision_influence_score(
            lead.headline, lead.company
        )
        lead.sector_alignment_score = calculate_sector_alignment_score(
            lead.headline, lead.company, lead.industry
        )
        
        # Calculate weighted total
        lead.total_score = (
            lead.mega_project_score * self.weights.mega_project_relevance +
            lead.decision_influence_score * self.weights.decision_influence +
            lead.sector_alignment_score * self.weights.sector_alignment
        )
        
        # Classify tier
        lead.tier = classify_tier(lead.total_score)
        
        # Extract sector and keywords
        matches = match_sector(profile_text)
        if matches:
            lead.primary_sector = matches[0][1].name
            lead.keywords_matched = [
                kw for kw in matches[0][1].keywords
                if kw.lower() in profile_text.lower()
            ]
        
        return lead
    
    def score_batch(self, leads: List[Lead]) -> List[Lead]:
        """
        Score multiple leads.
        
        Args:
            leads: List of leads to score
            
        Returns:
            List of scored leads
        """
        return [self.score_lead(lead) for lead in leads]
    
    def get_top_leads(self, leads: List[Lead], tier: str = None, limit: int = 10) -> List[Lead]:
        """
        Get top leads by score, optionally filtered by tier.
        
        Args:
            leads: List of scored leads
            tier: Optional tier filter
            limit: Maximum number of leads to return
            
        Returns:
            List of top leads
        """
        # Filter by tier if specified
        if tier:
            filtered = [l for l in leads if l.tier == tier]
        else:
            filtered = leads
        
        # Sort by score descending
        sorted_leads = sorted(filtered, key=lambda l: l.total_score, reverse=True)
        
        return sorted_leads[:limit]
    
    def get_lead_summary(self, lead: Lead) -> Dict:
        """
        Get a summary dictionary for a lead.
        
        Args:
            lead: Scored lead
            
        Returns:
            Dictionary with lead summary
        """
        return {
            "profile_id": lead.profile_id,
            "name": lead.name,
            "headline": lead.headline,
            "company": lead.company,
            "location": lead.location,
            "total_score": round(lead.total_score, 2),
            "tier": lead.tier,
            "scores": {
                "mega_project_relevance": round(lead.mega_project_score, 2),
                "decision_influence": round(lead.decision_influence_score, 2),
                "sector_alignment": round(lead.sector_alignment_score, 2),
            },
            "primary_sector": lead.primary_sector,
            "keywords_matched": lead.keywords_matched,
            "discovered_at": lead.discovered_at,
        }


# ============================================================================
# UTILITY FUNCTIONS
# ============================================================================

def create_lead_from_linkedin_data(data: Dict) -> Lead:
    """
    Create a Lead object from LinkedIn API data.
    
    Args:
        data: Dictionary from LinkedIn API
        
    Returns:
        Lead object
    """
    return Lead(
        profile_id=data.get("id", ""),
        name=data.get("name", ""),
        headline=data.get("headline", ""),
        company=data.get("company", ""),
        location=data.get("location", ""),
        industry=data.get("industry", ""),
        connection_degree=data.get("degree", ""),
        profile_url=data.get("profile_url", ""),
    )


def get_tier_statistics(leads: List[Lead]) -> Dict:
    """
    Get statistics about lead tier distribution.
    
    Args:
        leads: List of scored leads
        
    Returns:
        Dictionary with tier statistics
    """
    stats = {
        "total": len(leads),
        "strategic_elite": 0,
        "high_value": 0,
        "observe": 0,
        "average_score": 0.0,
    }
    
    for lead in leads:
        stats[lead.tier] = stats.get(lead.tier, 0) + 1
    
    if leads:
        stats["average_score"] = sum(l.total_score for l in leads) / len(leads)
    
    return stats


# ============================================================================
# SCORING EXPORTS
# ============================================================================

__all__ = [
    "Lead",
    "LeadScoringEngine",
    "ScoringWeights",
    "score_lead",
    "score_batch",
    "classify_tier",
    "create_lead_from_linkedin_data",
    "get_tier_statistics",
    "calculate_mega_project_score",
    "calculate_decision_influence_score",
    "calculate_sector_alignment_score",
]
