"""
SKILL Integration Module for Saudi LinkedIn Autonomous Intelligence System.

This module provides SKILL cross-checks for profiles scoring 70+ using:
- Operation-Peanut skills: sovereign_infrastructure_intelligence, black_swan_contract_acquisition,
  industrial_ai_arbitrage, regulatory_fortress, infrastructure_wealth_extraction
- PHASE0 skills: NETWORK_INTELLIGENCE_MAPPING, HIDDEN_PATTERN_RECOGNITION,
  OPPORTUNITY_GAP_DETECTION, SIGNAL_EXTRACTION
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set
from datetime import datetime
import re
import logging

from lead_scoring import Lead, LeadRecord
from contractor_mapper import ContractorMapper, LeadContractorMapping

logger = logging.getLogger(__name__)


# ============================================================================
# OPERATION-PEANUT SKILL DEFINITIONS
# ============================================================================

# Operation-Peanut skills available for integration
OPERATION_PEANUT_SKILLS = {
    "sovereign_infrastructure_intelligence": {
        "description": "Analyze sovereign wealth fund infrastructure projects and opportunities",
        "key_capabilities": [
            "Mega-project tracking (NEOM, PIF, Aramco)",
            "Infrastructure investment patterns",
            "Government relationship mapping",
            "Project phase identification",
        ],
        "relevance_keywords": [
            "infrastructure", "construction", "project", "mega", "vision2030",
            "investment", "fund", "government", "authority", "development",
        ],
        "score_boost": 15,
    },
    "black_swan_contract_acquisition": {
        "description": "Identify high-value contract opportunities through anomaly detection",
        "key_capabilities": [
            "Anomaly detection in procurement",
            "Emergency procurement signals",
            "Contract timing analysis",
            "Competitive intelligence",
        ],
        "relevance_keywords": [
            "contract", "procurement", "tender", "bid", "emergency", "rush",
            "urgent", "short_notice", "opportunity", "win", "capture",
        ],
        "score_boost": 20,
    },
    "industrial_ai_arbitrage": {
        "description": "Find AI/automation opportunities in industrial settings",
        "key_capabilities": [
            "Industrial AI opportunity mapping",
            "Automation gap analysis",
            "ROI identification for AI projects",
            "Technology adoption patterns",
        ],
        "relevance_keywords": [
            "ai", "artificial intelligence", "automation", "machine learning",
            "digital", "transformation", "robotics", "industry4", "smart",
            "iot", "data", "analytics", "optimization",
        ],
        "score_boost": 18,
    },
    "regulatory_fortress": {
        "description": "Navigate regulatory and compliance landscapes",
        "key_capabilities": [
            "Regulatory change tracking",
            "Compliance requirement mapping",
            "Policy impact analysis",
            "Risk assessment",
        ],
        "relevance_keywords": [
            "regulatory", "compliance", "legal", "policy", "government",
            "approval", "permit", "license", "certification", "standard",
            "iso", "saudi", "saso", "mci",
        ],
        "score_boost": 12,
    },
    "infrastructure_wealth_extraction": {
        "description": "Identify revenue-generating infrastructure opportunities",
        "key_capabilities": [
            "PPP model analysis",
            "Concession opportunities",
            "Revenue stream identification",
            "Investment return modeling",
        ],
        "relevance_keywords": [
            "ppp", "concession", "bot", "BOOT", "franchise", "revenue",
            "investment", "return", "roi", "finance", "banking", "capital",
        ],
        "score_boost": 14,
    },
}


# ============================================================================
# PHASE0 SKILL DEFINITIONS
# ============================================================================

PHASE0_SKILLS = {
    "NETWORK_INTELLIGENCE_MAPPING": {
        "description": "Map professional networks and connection patterns",
        "key_capabilities": [
            "Network topology analysis",
            "Key influencer identification",
            "Connection pathway mapping",
            "Influence chain tracking",
        ],
        "patterns": [
            "connects", "network", "board", "member", "advisory",
            "association", "society", "committee", "council",
        ],
        "score_multiplier": 1.1,
    },
    "HIDDEN_PATTERN_RECOGNITION": {
        "description": "Identify non-obvious patterns in profile data",
        "key_capabilities": [
            "Keyword clustering",
            "Career trajectory analysis",
            "Succession pattern detection",
            "Hidden connection discovery",
        ],
        "patterns": [
            "previously", "former", "ex-", "joined", "transitioned",
            "promoted", "expanded", "launched", "founded", "established",
        ],
        "score_multiplier": 1.15,
    },
    "OPPORTUNITY_GAP_DETECTION": {
        "description": "Find gaps between needs and solutions",
        "key_capabilities": [
            "Market gap identification",
            "Unmet need analysis",
            "Solution positioning",
            "Gap timing analysis",
        ],
        "patterns": [
            "need", "require", "seeking", "looking for", "gap", "missing",
            "lack", "shortage", "challenge", "problem", "issue", "pain",
        ],
        "score_multiplier": 1.2,
    },
    "SIGNAL_EXTRACTION": {
        "description": "Extract actionable signals from noise",
        "key_capabilities": [
            "Signal vs noise differentiation",
            "Trend early detection",
            "Weak signal amplification",
            "Actionable insight generation",
        ],
        "patterns": [
            "trend", "emerging", "growing", "increasing", "surge",
            "forecast", "predict", "future", "outlook", "growth",
        ],
        "score_multiplier": 1.12,
    },
}


# ============================================================================
# NICHE EXPERTISE DEFINITIONS
# ============================================================================

NICHE_EXPERTISE_AREAS = {
    "renewable_energy": {
        "keywords": ["solar", "wind", "photovoltaic", "renewable", "clean energy", "green hydrogen"],
        "related_skills": ["industrial_ai_arbitrage", "sovereign_infrastructure_intelligence"],
        "market_value": "high",
    },
    "oil_gas_downstream": {
        "keywords": ["refinery", "petrochemical", "downstream", "chemical", "polymers"],
        "related_skills": ["sovereign_infrastructure_intelligence", "black_swan_contract_acquisition"],
        "market_value": "high",
    },
    "urban_development": {
        "keywords": ["urban", "city", "masterplan", "real estate", "mixed-use", "development"],
        "related_skills": ["sovereign_infrastructure_intelligence", "infrastructure_wealth_extraction"],
        "market_value": "high",
    },
    "transportation_infrastructure": {
        "keywords": ["metro", "rail", "highway", "port", "airport", "logistics"],
        "related_skills": ["sovereign_infrastructure_intelligence", "infrastructure_wealth_extraction"],
        "market_value": "high",
    },
    "water_desalination": {
        "keywords": ["desalination", "water", "swro", "ro", "water security"],
        "related_skills": ["industrial_ai_arbitrage", "sovereign_infrastructure_intelligence"],
        "market_value": "medium",
    },
    "digital_transformation": {
        "keywords": ["digital", "cloud", "cybersecurity", "iot", "smart city", "ict"],
        "related_skills": ["industrial_ai_arbitrage", "regulatory_fortress"],
        "market_value": "high",
    },
    "healthcare_infrastructure": {
        "keywords": ["hospital", "healthcare", "medical", "pharma", "biotech"],
        "related_skills": ["regulatory_fortress", "infrastructure_wealth_extraction"],
        "market_value": "medium",
    },
}


# ============================================================================
# DATA CLASSES
# ============================================================================


@dataclass
class SkillMatch:
    """Represents a match with an Operation-Peanut or PHASE0 skill."""
    skill_name: str
    skill_type: str  # "operation_peanut" or "phase0"
    relevance_score: float
    matched_keywords: List[str] = field(default_factory=list)
    capability_matches: List[str] = field(default_factory=list)
    recommendation: str = ""


@dataclass
class NicheExpertise:
    """Represents identified niche expertise."""
    expertise_area: str
    confidence: float
    matched_keywords: List[str] = field(default_factory=list)
    related_skills: List[str] = field(default_factory=list)
    market_value: str = "medium"


@dataclass
class SkillIntelligenceReport:
    """Complete skill intelligence report for a lead."""
    profile_id: str
    lead_name: str
    company: str
    
    # Overall assessment
    skill_score: float  # Enhanced score with skill matching
    original_score: float
    score_boost: float
    
    # Skill matches
    operation_peanut_matches: List[SkillMatch] = field(default_factory=list)
    phase0_matches: List[SkillMatch] = field(default_factory=list)
    
    # Niche expertise
    niche_expertise: List[NicheExpertise] = field(default_factory=list)
    
    # Intelligence insights
    intelligence_insights: List[str] = field(default_factory=list)
    
    # Recommendations
    engagement_priority: str  # "immediate", "high", "standard", "monitor"
    recommended_approach: str = ""
    
    # Metadata
    generated_at: str = field(default_factory=lambda: datetime.utcnow().isoformat())


# ============================================================================
# SKILL INTEGRATION CLASS
# ============================================================================


class SkillIntegration:
    """
    Integrates Operation-Peanut and PHASE0 skills for lead intelligence.
    
    Runs SKILL cross-checks for profiles scoring 70+ and provides:
    - Skill relevance matching
    - Niche expertise identification
    - Intelligence insights generation
    - Engagement recommendations
    """
    
    def __init__(self, contractor_mapper: Optional[ContractorMapper] = None):
        """
        Initialize skill integration.
        
        Args:
            contractor_mapper: Optional contractor mapper for ecosystem context
        """
        self.contractor_mapper = contractor_mapper or ContractorMapper()
        self.operation_peanut_skills = OPERATION_PEANUT_SKILLS
        self.phase0_skills = PHASE0_SKILLS
        self.niche_expertise_areas = NICHE_EXPERTISE_AREAS
    
    def analyze_lead(self, lead: Lead, ecosystem_mapping: Optional[LeadContractorMapping] = None) -> SkillIntelligenceReport:
        """
        Perform comprehensive skill analysis on a lead.
        
        Args:
            lead: Lead to analyze
            ecosystem_mapping: Optional contractor ecosystem mapping
            
        Returns:
            SkillIntelligenceReport with analysis results
        """
        # Build search text from lead data
        search_text = self._build_search_text(lead)
        
        # Find Operation-Peanut skill matches
        op_matches = self._match_operation_peanut_skills(search_text)
        
        # Find PHASE0 skill matches
        phase0_matches = self._match_phase0_skills(search_text)
        
        # Identify niche expertise
        niche_expertise = self._identify_niche_expertise(search_text)
        
        # Calculate enhanced score
        original_score = lead.total_score
        score_boost = self._calculate_score_boost(op_matches, phase0_matches)
        skill_score = min(original_score + score_boost, 100.0)
        
        # Generate intelligence insights
        insights = self._generate_intelligence_insights(
            lead, op_matches, phase0_matches, niche_expertise, ecosystem_mapping
        )
        
        # Determine engagement priority
        engagement_priority = self._determine_engagement_priority(
            skill_score, op_matches, phase0_matches, niche_expertise
        )
        
        # Generate recommended approach
        recommended_approach = self._generate_recommended_approach(
            lead, op_matches, niche_expertise, ecosystem_mapping
        )
        
        return SkillIntelligenceReport(
            profile_id=lead.profile_id,
            lead_name=lead.name,
            company=lead.company,
            skill_score=skill_score,
            original_score=original_score,
            score_boost=score_boost,
            operation_peanut_matches=op_matches,
            phase0_matches=phase0_matches,
            niche_expertise=niche_expertise,
            intelligence_insights=insights,
            engagement_priority=engagement_priority,
            recommended_approach=recommended_approach,
        )
    
    def _build_search_text(self, lead: Lead) -> str:
        """Build comprehensive search text from lead data."""
        return f"""
        {lead.headline} {lead.company} {lead.industry} {lead.location}
        {lead.primary_sector} {' '.join(lead.keywords_matched)}
        """.lower()
    
    def _match_operation_peanut_skills(self, search_text: str) -> List[SkillMatch]:
        """Match lead against Operation-Peanut skills."""
        matches = []
        
        for skill_name, skill_info in self.operation_peanut_skills.items():
            matched_keywords = []
            capability_matches = []
            
            # Check relevance keywords
            for keyword in skill_info["relevance_keywords"]:
                if keyword in search_text:
                    matched_keywords.append(keyword)
            
            # Check capability keywords
            for capability in skill_info["key_capabilities"]:
                capability_lower = capability.lower()
                for keyword in skill_info["relevance_keywords"]:
                    if keyword in capability_lower:
                        capability_matches.append(capability)
                        break
            
            if matched_keywords:
                relevance = len(matched_keywords) / len(skill_info["relevance_keywords"])
                match = SkillMatch(
                    skill_name=skill_name,
                    skill_type="operation_peanut",
                    relevance_score=relevance * 100,
                    matched_keywords=matched_keywords,
                    capability_matches=capability_matches[:3],  # Top 3
                    recommendation=self._get_skill_recommendation(skill_name, matched_keywords),
                )
                matches.append(match)
        
        # Sort by relevance score
        return sorted(matches, key=lambda m: m.relevance_score, reverse=True)
    
    def _match_phase0_skills(self, search_text: str) -> List[SkillMatch]:
        """Match lead against PHASE0 skills."""
        matches = []
        
        for skill_name, skill_info in self.phase0_skills.items():
            matched_patterns = []
            
            for pattern in skill_info["patterns"]:
                if pattern in search_text:
                    matched_patterns.append(pattern)
            
            if matched_patterns:
                relevance = len(matched_patterns) / len(skill_info["patterns"])
                match = SkillMatch(
                    skill_name=skill_name,
                    skill_type="phase0",
                    relevance_score=relevance * 100,
                    matched_keywords=matched_patterns,
                    recommendation=f"Apply {skill_name} analysis for enhanced intelligence",
                )
                matches.append(match)
        
        return sorted(matches, key=lambda m: m.relevance_score, reverse=True)
    
    def _identify_niche_expertise(self, search_text: str) -> List[NicheExpertise]:
        """Identify niche expertise areas."""
        expertise_list = []
        
        for area_name, area_info in self.niche_expertise_areas.items():
            matched_keywords = []
            
            for keyword in area_info["keywords"]:
                if keyword in search_text:
                    matched_keywords.append(keyword)
            
            if matched_keywords:
                confidence = len(matched_keywords) / len(area_info["keywords"])
                expertise = NicheExpertise(
                    expertise_area=area_name,
                    confidence=confidence * 100,
                    matched_keywords=matched_keywords,
                    related_skills=area_info["related_skills"],
                    market_value=area_info["market_value"],
                )
                expertise_list.append(expertise)
        
        return sorted(expertise_list, key=lambda e: e.confidence, reverse=True)
    
    def _calculate_score_boost(
        self,
        op_matches: List[SkillMatch],
        phase0_matches: List[SkillMatch],
    ) -> float:
        """Calculate score boost from skill matches."""
        boost = 0.0
        
        # Operation-Peanut skill boosts
        for match in op_matches:
            skill_info = OPERATION_PEANUT_SKILLS.get(match.skill_name, {})
            boost += skill_info.get("score_boost", 0) * (match.relevance_score / 100)
        
        # PHASE0 skill multipliers
        for match in phase0_matches:
            skill_info = PHASE0_SKILLS.get(match.skill_name, {})
            multiplier = skill_info.get("score_multiplier", 1.0)
            boost *= (multiplier - 1) * 10  # Convert to additive boost
        
        return min(boost, 25.0)  # Cap at 25 points
    
    def _generate_intelligence_insights(
        self,
        lead: Lead,
        op_matches: List[SkillMatch],
        phase0_matches: List[SkillMatch],
        niche_expertise: List[NicheExpertise],
        ecosystem_mapping: Optional[LeadContractorMapping],
    ) -> List[str]:
        """Generate intelligence insights from the analysis."""
        insights = []
        
        # Add insights from Operation-Peanut matches
        if op_matches:
            top_skill = op_matches[0]
            insights.append(
                f"Strong alignment with {top_skill.skill_name} capability: {', '.join(top_skill.capability_matches[:2])}"
            )
        
        # Add insights from PHASE0 matches
        if phase0_matches:
            for match in phase0_matches[:2]:
                insights.append(
                    f"Detected {match.skill_name} pattern: {match.matched_keywords[0]}"
                )
        
        # Add insights from niche expertise
        if niche_expertise:
            top_niche = niche_expertise[0]
            insights.append(
                f"High-value niche expertise in {top_niche.expertise_area} (confidence: {top_niche.confidence:.0f}%)"
            )
        
        # Add ecosystem insights
        if ecosystem_mapping and ecosystem_mapping.identified_layer <= 2:
            layer_desc = {1: "Project Owner", 2: "Tier-1 Contractor"}
            insights.append(
                f"Position in ecosystem: {layer_desc.get(ecosystem_mapping.identified_layer, 'Unknown')} level"
            )
        
        # Add bottleneck expertise insights
        if ecosystem_mapping and ecosystem_mapping.bottlenecks_expertise:
            insights.append(
                f"Expertise in operational bottlenecks: {', '.join(ecosystem_mapping.bottlenecks_expertise)}"
            )
        
        return insights
    
    def _determine_engagement_priority(
        self,
        skill_score: float,
        op_matches: List[SkillMatch],
        phase0_matches: List[SkillMatch],
        niche_expertise: List[NicheExpertise],
    ) -> str:
        """Determine engagement priority based on skill analysis."""
        # Calculate composite priority score
        priority_score = skill_score
        
        # Boost for multiple skill matches
        priority_score += len(op_matches) * 5
        priority_score += len(phase0_matches) * 3
        
        # Boost for high-value niche
        if niche_expertise and niche_expertise[0].market_value == "high":
            priority_score += 10
        
        if priority_score >= 100:
            return "immediate"
        elif priority_score >= 85:
            return "high"
        elif priority_score >= 70:
            return "standard"
        else:
            return "monitor"
    
    def _generate_recommended_approach(
        self,
        lead: Lead,
        op_matches: List[SkillMatch],
        niche_expertise: List[NicheExpertise],
        ecosystem_mapping: Optional[LeadContractorMapping],
    ) -> str:
        """Generate recommended engagement approach."""
        approaches = []
        
        # Skill-based approach
        if op_matches:
            top_skills = [m.skill_name for m in op_matches[:2]]
            approaches.append(f"Lead with {top_skills[0]} value proposition")
        
        # Niche expertise approach
        if niche_expertise:
            approaches.append(f"Position solution for {niche_expertise[0].expertise_area} opportunity")
        
        # Ecosystem approach
        if ecosystem_mapping:
            if ecosystem_mapping.identified_layer == 1:
                approaches.append("Engage for strategic partnership at owner level")
            elif ecosystem_mapping.identified_layer == 2:
                approaches.append(f"Target through parent companies: {', '.join(ecosystem_mapping.parent_companies[:2])}")
        
        return " | ".join(approaches) if approaches else "Standard relationship building"
    
    def _get_skill_recommendation(self, skill_name: str, keywords: List[str]) -> str:
        """Get specific recommendation for a skill match."""
        recommendations = {
            "sovereign_infrastructure_intelligence": "Position for mega-project opportunities",
            "black_swan_contract_acquisition": "Monitor for urgent contract opportunities",
            "industrial_ai_arbitrage": "Propose AI/automation solutions",
            "regulatory_fortress": "Navigate compliance requirements together",
            "infrastructure_wealth_extraction": "Explore PPP/investment opportunities",
        }
        return recommendations.get(skill_name, "Explore opportunity")
    
    def analyze_batch(
        self,
        leads: List[Lead],
        min_score: float = 70,
    ) -> List[SkillIntelligenceReport]:
        """
        Analyze multiple leads with SKILL integration.
        
        Args:
            leads: List of leads to analyze
            min_score: Minimum score threshold for analysis
            
        Returns:
            List of skill intelligence reports
        """
        # Filter to leads scoring above threshold
        high_value_leads = [l for l in leads if l.total_score >= min_score]
        
        reports = []
        for lead in high_value_leads:
            # Get ecosystem mapping
            ecosystem_mapping = self.contractor_mapper.map_lead_to_ecosystem(lead)
            
            # Analyze lead
            report = self.analyze_lead(lead, ecosystem_mapping)
            reports.append(report)
        
        # Sort by skill score
        return sorted(reports, key=lambda r: r.skill_score, reverse=True)
    
    def get_skill_summary(self, reports: List[SkillIntelligenceReport]) -> Dict:
        """Get summary statistics of skill analysis."""
        if not reports:
            return {"total_analyzed": 0}
        
        return {
            "total_analyzed": len(reports),
            "by_priority": {
                "immediate": len([r for r in reports if r.engagement_priority == "immediate"]),
                "high": len([r for r in reports if r.engagement_priority == "high"]),
                "standard": len([r for r in reports if r.engagement_priority == "standard"]),
                "monitor": len([r for r in reports if r.engagement_priority == "monitor"]),
            },
            "skill_distribution": self._get_skill_distribution(reports),
            "niche_expertise_distribution": self._get_niche_distribution(reports),
            "average_score_boost": sum(r.score_boost for r in reports) / len(reports),
        }
    
    def _get_skill_distribution(self, reports: List[SkillIntelligenceReport]) -> Dict:
        """Get distribution of matched skills."""
        distribution = {}
        for report in reports:
            for match in report.operation_peanut_matches:
                distribution[match.skill_name] = distribution.get(match.skill_name, 0) + 1
        return distribution
    
    def _get_niche_distribution(self, reports: List[SkillIntelligenceReport]) -> Dict:
        """Get distribution of niche expertise."""
        distribution = {}
        for report in reports:
            for niche in report.niche_expertise:
                distribution[niche.expertise_area] = distribution.get(niche.expertise_area, 0) + 1
        return distribution


# ============================================================================
# UTILITY FUNCTIONS
# ============================================================================


def get_skill_integration(contractor_mapper: Optional[ContractorMapper] = None) -> SkillIntegration:
    """Get a skill integration instance."""
    return SkillIntegration(contractor_mapper)


def get_all_available_skills() -> Dict:
    """Get all available skills for reference."""
    return {
        "operation_peanut": OPERATION_PEANUT_SKILLS,
        "phase0": PHASE0_SKILLS,
    }


# ============================================================================
# EXPORTS
# ============================================================================

__all__ = [
    "SkillIntegration",
    "SkillMatch",
    "NicheExpertise",
    "SkillIntelligenceReport",
    "OPERATION_PEANUT_SKILLS",
    "PHASE0_SKILLS",
    "NICHE_EXPERTISE_AREAS",
    "get_skill_integration",
    "get_all_available_skills",
]
