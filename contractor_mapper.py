"""
Contractor Ecosystem Mapper for Saudi LinkedIn Autonomous Intelligence System.

This module provides hidden contractor ecosystem mapping across four layers:
- Layer 1: Project Owners (PIF, Aramco, NEOM)
- Layer 2: Tier-1 EPC Contractors
- Layer 3-4: Subcontractors (tracked only for high-value opportunities)

Also identifies operational bottlenecks and creates relationship maps.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set, Tuple
from datetime import datetime
import re

from lead_scoring import Lead
from data_store import DataStore, LeadRecord


# ============================================================================
# CONTRACTOR LAYER DEFINITIONS
# ============================================================================

# Layer 1: Project Owners (Saudi Sovereign Wealth & Mega-Projects)
LAYER_1_OWNERS = {
    "NEOM Company": {
        "type": "project_owner",
        "projects": ["The Line", "Oxagon", "Trojena", "Sindalah"],
        "sectors": ["urban_development", "renewable_energy", "transportation"],
        "tier_score": 100,
    },
    "Public Investment Fund": {
        "type": "project_owner",
        "abbreviation": "PIF",
        "projects": ["Qiddiya", "Red Sea Project", "Multiple Mega-Projects"],
        "sectors": ["investment", "infrastructure", "entertainment"],
        "tier_score": 100,
    },
    "Saudi Aramco": {
        "type": "project_owner",
        "abbreviation": "Aramco",
        "projects": ["Master Gas System", "Upstream Expansion", "Downstream Growth"],
        "sectors": ["oil_gas", "petrochemicals", "energy"],
        "tier_score": 100,
    },
    "Saudi Arabian Oil Company": {
        "type": "project_owner",
        "abbreviation": "Saudi Aramco",
        "projects": ["Oil & Gas Infrastructure"],
        "sectors": ["oil_gas", "petrochemicals"],
        "tier_score": 100,
    },
    "Qiddiya Investment Company": {
        "type": "project_owner",
        "abbreviation": "QIC",
        "projects": ["Qiddiya City"],
        "sectors": ["entertainment", "sports", "education"],
        "tier_score": 95,
    },
    "Red Sea Development Company": {
        "type": "project_owner",
        "abbreviation": "RSDC",
        "projects": ["Red Sea Project"],
        "sectors": ["tourism", "luxury_real_estate"],
        "tier_score": 95,
    },
    "King Abdullah Economic City": {
        "type": "project_owner",
        "abbreviation": "KSA",
        "projects": ["KSA Economic City"],
        "sectors": ["urban_development", "industrial"],
        "tier_score": 90,
    },
}

# Layer 2: Tier-1 EPC Contractors (Primary Contractors)
LAYER_2_TIER1_CONTRACTORS = {
    # International EPC Giants
    "Bechtel": {
        "type": "tier1_epc",
        "specialties": ["infrastructure", "oil_gas", "government"],
        "saudi_focus": ["NEOM", "Aramco", "PIF projects"],
        "tier_score": 90,
    },
    "TechnipFMC": {
        "type": "tier1_epc",
        "specialties": ["subsea", "surface", " onshore"],
        "saudi_focus": ["Aramco", "SABIC"],
        "tier_score": 90,
    },
    "Saipem": {
        "type": "tier1_epc",
        "specialties": ["offshore", "onshore", "drilling"],
        "saudi_focus": ["Aramco", "Joint Ventures"],
        "tier_score": 88,
    },
    "McDermott International": {
        "type": "tier1_epc",
        "specialties": ["engineering", "procurement", "construction"],
        "saudi_focus": ["Aramco", "Downstream"],
        "tier_score": 88,
    },
    "Samsung C&T": {
        "type": "tier1_epc",
        "specialties": ["infrastructure", "construction", "energy"],
        "saudi_focus": ["NEOM", "Qiddiya"],
        "tier_score": 90,
    },
    "Hyundai Engineering & Construction": {
        "type": "tier1_epc",
        "specialties": ["infrastructure", "plant", "building"],
        "saudi_focus": ["NEOM", "Riyadh Metro"],
        "tier_score": 88,
    },
    "China State Construction Engineering": {
        "type": "tier1_epc",
        "abbreviation": "CSCEC",
        "specialties": ["infrastructure", "real_estate"],
        "saudi_focus": ["NEOM", "PIF Projects"],
        "tier_score": 85,
    },
    "China Railway Construction Corporation": {
        "type": "tier1_epc",
        "abbreviation": "CRCC",
        "specialties": ["railways", "infrastructure"],
        "saudi_focus": ["Rail Projects"],
        "tier_score": 85,
    },
    # Regional EPC Contractors
    "Al-Futtaim Engineering": {
        "type": "tier1_epc",
        "specialties": ["electromechanical", "facilities"],
        "saudi_focus": ["Commercial Buildings", "Malls"],
        "tier_score": 80,
    },
    "Al Habtoor Engineering": {
        "type": "tier1_epc",
        "specialties": ["construction", "hospitality"],
        "saudi_focus": ["Hotels", "Commercial"],
        "tier_score": 80,
    },
    "Besix": {
        "type": "tier1_epc",
        "specialties": ["infrastructure", "buildings"],
        "saudi_focus": ["NEOM", "Qiddiya"],
        "tier_score": 85,
    },
    "Dongsung": {
        "type": "tier1_epc",
        "specialties": ["chemical", "petrochemical"],
        "saudi_focus": ["SABIC", "Aramco"],
        "tier_score": 82,
    },
    "GS Engineering & Construction": {
        "type": "tier1_epc",
        "specialties": ["refinery", "petrochemical"],
        "saudi_focus": ["Aramco Projects"],
        "tier_score": 83,
    },
    # Saudi National Contractors
    "Saudi Basic Industries Corporation": {
        "type": "tier1_epc",
        "abbreviation": "SABIC",
        "specialties": ["petrochemicals", "chemicals"],
        "saudi_focus": ["Downstream", "Manufacturing"],
        "tier_score": 95,
    },
    "ACWA Power": {
        "type": "tier1_epc",
        "specialties": ["renewable_energy", "power", "water"],
        "saudi_focus": ["NEOM", "Solar Projects", "Wind Projects"],
        "tier_score": 92,
    },
    "Almarai": {
        "type": "tier1_epc",
        "specialties": ["food_manufacturing", "agriculture"],
        "saudi_focus": ["Food Security Projects"],
        "tier_score": 75,
    },
    "SABIC": {
        "type": "tier1_epc",
        "specialties": ["petrochemicals", "chemicals", "fertilizers"],
        "saudi_focus": ["Aramco Integration", "Downstream"],
        "tier_score": 95,
    },
}

# Known Layer 3-4 Subcontractors (tracked for high-value leads only)
LAYER_3_4_SUBCONTRACTORS = {
    # Specialized Engineering
    "Wood Group": {
        "type": "tier3_specialist",
        "specialties": ["engineering", "project_management"],
        "parent_tier2": ["TechnipFMC", "Saipem", "McDermott"],
    },
    "KBR": {
        "type": "tier3_specialist",
        "specialties": ["engineering", "government"],
        "parent_tier2": ["Bechtel", "Aramco Direct"],
    },
    "Fluor": {
        "type": "tier3_specialist",
        "specialties": ["engineering", "procurement"],
        "parent_tier2": ["Aramco", "SABIC"],
    },
    # Construction & Civil
    "Almabani": {
        "type": "tier3_contractor",
        "specialties": ["civil_works", "infrastructure"],
        "parent_tier2": ["Bechtel", "Samsung C&T"],
    },
    "AlRajhi Holding": {
        "type": "tier3_contractor",
        "specialties": ["construction", "real_estate"],
        "parent_tier2": ["Various"],
    },
    "Alinma Holding": {
        "type": "tier3_contractor",
        "specialties": ["construction", "development"],
        "parent_tier2": ["Various"],
    },
    # Specialized Services
    "Baker Hughes": {
        "type": "tier3_services",
        "specialties": ["oilfield_services", "digital_solutions"],
        "parent_tier2": ["Aramco", "Various"],
    },
    "Halliburton": {
        "type": "tier3_services",
        "specialties": ["oilfield_services", "drilling"],
        "parent_tier2": ["Aramco", "Various"],
    },
    "Schlumberger": {
        "type": "tier3_services",
        "specialties": ["oilfield_services", "digital"],
        "parent_tier2": ["Aramco", "Various"],
    },
    "Weatherford": {
        "type": "tier3_services",
        "specialties": ["oilfield_services"],
        "parent_tier2": ["Aramco", "Various"],
    },
}


# ============================================================================
# BOTTLENECK PATTERNS
# ============================================================================

# Known operational bottlenecks in Saudi construction/projects
BOTTLENECK_PATTERNS = {
    "permits": {
        "name": "Government Permits & Approvals",
        "indicators": ["municipal", "permits", "approvals", "regulatory"],
        "severity": "high",
    },
    "material_supply": {
        "name": "Material Supply Chain",
        "indicators": ["steel", "cement", "aggregate", "supply shortage"],
        "severity": "medium",
    },
    "labor": {
        "name": "Labor Availability",
        "indicators": ["labor", "workforce", "skilled workers", "Nitaqat"],
        "severity": "high",
    },
    "visa": {
        "name": "Visa & Immigration",
        "indicators": ["visa", "iqama", "work permit", "expat"],
        "severity": "high",
    },
    "logistics": {
        "name": "Logistics & Transport",
        "indicators": ["logistics", "transport", "port", "shipping"],
        "severity": "medium",
    },
    "financing": {
        "name": "Project Financing",
        "indicators": ["financing", "funding", "payment", "cash flow"],
        "severity": "high",
    },
    "engineering": {
        "name": "Engineering Delays",
        "indicators": ["design", "engineering", "drawings", "approval"],
        "severity": "medium",
    },
}


# ============================================================================
# DATA CLASSES
# ============================================================================


@dataclass
class ContractorNode:
    """Represents a node in the contractor ecosystem."""
    company_name: str
    layer: int  # 1, 2, 3, or 4
    company_type: str  # project_owner, tier1_epc, tier2_epc, tier3_specialist, tier3_contractor
    specialties: List[str] = field(default_factory=list)
    saudi_focus: List[str] = field(default_factory=list)
    projects: List[str] = field(default_factory=list)
    relationships: List[str] = field(default_factory=list)  # Related companies
    tier_score: float = 0.0
    lead_count: int = 0  # Number of leads from this company
    last_updated: str = field(default_factory=lambda: datetime.utcnow().isoformat())


@dataclass
class EcosystemMap:
    """Complete contractor ecosystem map."""
    layer1_owners: Dict[str, ContractorNode] = field(default_factory=dict)
    layer2_contractors: Dict[str, ContractorNode] = field(default_factory=dict)
    layer3_4_tracked: Dict[str, ContractorNode] = field(default_factory=dict)
    bottlenecks: List[Dict] = field(default_factory=list)
    relationships: List[Tuple[str, str, str]] = field(default_factory=list)  # (from, to, relationship_type)
    last_updated: str = field(default_factory=lambda: datetime.utcnow().isoformat())


@dataclass
class LeadContractorMapping:
    """Mapping of a lead to the contractor ecosystem."""
    lead_profile_id: str
    lead_name: str
    company: str
    identified_layer: int
    company_type: str
    parent_companies: List[str] = field(default_factory=list)
    related_projects: List[str] = field(default_factory=list)
    bottlenecks_expertise: List[str] = field(default_factory=list)
    mapping_confidence: float = 0.0


# ============================================================================
# CONTRACTOR MAPPER CLASS
# ============================================================================


class ContractorMapper:
    """
    Maps leads to the contractor ecosystem layers.
    
    Identifies:
    - Layer 1 (Project Owners)
    - Layer 2 (Tier-1 EPC)
    - Layer 3-4 (Tracked for high-value opportunities)
    - Relationship maps
    - Operational bottlenecks
    """
    
    def __init__(self):
        """Initialize the contractor mapper."""
        self._build_ecosystem_map()
    
    def _build_ecosystem_map(self):
        """Build the initial ecosystem map from static data."""
        self.ecosystem = EcosystemMap()
        
        # Build Layer 1
        for company, info in LAYER_1_OWNERS.items():
            node = ContractorNode(
                company_name=company,
                layer=1,
                company_type=info["type"],
                specialties=info.get("sectors", []),
                projects=info.get("projects", []),
                tier_score=info.get("tier_score", 100),
            )
            self.ecosystem.layer1_owners[company] = node
        
        # Build Layer 2
        for company, info in LAYER_2_TIER1_CONTRACTORS.items():
            node = ContractorNode(
                company_name=company,
                layer=2,
                company_type=info["type"],
                specialties=info.get("specialties", []),
                saudi_focus=info.get("saudi_focus", []),
                tier_score=info.get("tier_score", 80),
            )
            self.ecosystem.layer2_contractors[company] = node
        
        # Build Layer 3-4
        for company, info in LAYER_3_4_SUBCONTRACTORS.items():
            node = ContractorNode(
                company_name=company,
                layer=3,
                company_type=info["type"],
                specialties=info.get("specialties", []),
                relationships=info.get("parent_tier2", []),
            )
            self.ecosystem.layer3_4_tracked[company] = node
        
        # Build relationships
        self._build_relationships()
    
    def _build_relationships(self):
        """Build relationship maps between companies."""
        # Layer 1 -> Layer 2 relationships
        for l1_company, l1_node in self.ecosystem.layer1_owners.items():
            for l2_company, l2_node in self.ecosystem.layer2_contractors.items():
                # Check if Layer 2 has projects/focus matching Layer 1 projects
                for project in l1_node.projects:
                    if any(project.lower() in focus.lower() or focus.lower() in project.lower()
                           for focus in l2_node.saudi_focus):
                        self.ecosystem.relationships.append(
                            (l1_company, l2_company, "primary_contractor")
                        )
        
        # Layer 2 -> Layer 3-4 relationships
        for l2_company, l2_node in self.ecosystem.layer2_contractors.items():
            for l3_company, l3_node in self.ecosystem.layer3_4_tracked.items():
                if l2_company in l3_node.relationships:
                    self.ecosystem.relationships.append(
                        (l2_company, l3_company, "subcontractor")
                    )
    
    def map_lead_to_ecosystem(self, lead: Lead) -> LeadContractorMapping:
        """
        Map a lead to the contractor ecosystem.
        
        Args:
            lead: Lead to map
            
        Returns:
            LeadContractorMapping with ecosystem position
        """
        company = lead.company
        headline = lead.headline
        
        # Search text for matching
        search_text = f"{company} {headline}".lower()
        
        # Try to match Layer 1
        for l1_company, l1_info in LAYER_1_OWNERS.items():
            if self._company_matches(company, l1_company, search_text):
                return LeadContractorMapping(
                    lead_profile_id=lead.profile_id,
                    lead_name=lead.name,
                    company=company,
                    identified_layer=1,
                    company_type=l1_info["type"],
                    parent_companies=[],
                    related_projects=l1_info.get("projects", []),
                    bottlenecks_expertise=self._identify_bottleneck_expertise(headline, company),
                    mapping_confidence=0.95,
                )
        
        # Try to match Layer 2
        for l2_company, l2_info in LAYER_2_TIER1_CONTRACTORS.items():
            if self._company_matches(company, l2_company, search_text):
                # Find parent Layer 1 companies
                parents = []
                for rel_from, rel_to, rel_type in self.ecosystem.relationships:
                    if rel_to == l2_company and rel_type == "primary_contractor":
                        parents.append(rel_from)
                
                return LeadContractorMapping(
                    lead_profile_id=lead.profile_id,
                    lead_name=lead.name,
                    company=company,
                    identified_layer=2,
                    company_type=l2_info["type"],
                    parent_companies=parents,
                    related_projects=l2_info.get("saudi_focus", []),
                    bottlenecks_expertise=self._identify_bottleneck_expertise(headline, company),
                    mapping_confidence=0.85,
                )
        
        # Try to match Layer 3-4
        for l3_company, l3_info in LAYER_3_4_SUBCONTRACTORS.items():
            if self._company_matches(company, l3_company, search_text):
                return LeadContractorMapping(
                    lead_profile_id=lead.profile_id,
                    lead_name=lead.name,
                    company=company,
                    identified_layer=3,
                    company_type=l3_info["type"],
                    parent_companies=l3_info.get("parent_tier2", []),
                    related_projects=[],
                    bottlenecks_expertise=self._identify_bottleneck_expertise(headline, company),
                    mapping_confidence=0.75,
                )
        
        # No match found - try fuzzy matching
        return self._fuzzy_match_lead(lead)
    
    def _company_matches(self, lead_company: str, known_company: str, search_text: str) -> bool:
        """Check if a lead's company matches a known company."""
        lead_company_lower = lead_company.lower()
        known_company_lower = known_company.lower()
        
        # Exact match
        if lead_company_lower == known_company_lower:
            return True
        
        # Partial match (company name contains)
        if known_company_lower in lead_company_lower or lead_company_lower in known_company_lower:
            return True
        
        # Check abbreviation
        known_info = LAYER_1_OWNERS.get(known_company) or LAYER_2_TIER1_CONTRACTORS.get(known_company)
        if known_info and "abbreviation" in known_info:
            if known_info["abbreviation"].lower() in search_text:
                return True
        
        return False
    
    def _fuzzy_match_lead(self, lead: Lead) -> LeadContractorMapping:
        """Attempt fuzzy matching for unknown companies."""
        search_text = f"{lead.company} {lead.headline} {lead.industry}".lower()
        
        # Look for keywords that suggest layer membership
        if any(kw in search_text for kw in ["ceo", "president", "managing director", "chairman"]):
            # High-level role - likely Layer 1 or 2
            return LeadContractorMapping(
                lead_profile_id=lead.profile_id,
                lead_name=lead.name,
                company=lead.company,
                identified_layer=2,  # Default to Layer 2 for unknown execs
                company_type="unknown_executive",
                parent_companies=[],
                related_projects=[],
                bottlenecks_expertise=self._identify_bottleneck_expertise(lead.headline, lead.company),
                mapping_confidence=0.3,  # Low confidence for unknown companies
            )
        
        return LeadContractorMapping(
            lead_profile_id=lead.profile_id,
            lead_name=lead.name,
            company=lead.company,
            identified_layer=4,
            company_type="unknown",
            parent_companies=[],
            related_projects=[],
            bottlenecks_expertise=[],
            mapping_confidence=0.1,
        )
    
    def _identify_bottleneck_expertise(self, headline: str, company: str) -> List[str]:
        """Identify bottleneck areas the lead might have expertise in."""
        search_text = f"{headline} {company}".lower()
        expertise = []
        
        for bottleneck_id, bottleneck_info in BOTTLENECK_PATTERNS.items():
            for indicator in bottleneck_info["indicators"]:
                if indicator in search_text:
                    expertise.append(bottleneck_id)
                    break
        
        return expertise
    
    def map_batch(self, leads: List[Lead]) -> List[LeadContractorMapping]:
        """
        Map multiple leads to the ecosystem.
        
        Args:
            leads: List of leads to map
            
        Returns:
            List of lead mappings
        """
        return [self.map_lead_to_ecosystem(lead) for lead in leads]
    
    def get_high_value_mappings(self, leads: List[Lead], min_score: float = 70) -> List[LeadContractorMapping]:
        """
        Get ecosystem mappings for high-value leads.
        
        Args:
            leads: List of leads
            min_score: Minimum lead score threshold
            
        Returns:
            Mappings for leads scoring above threshold
        """
        high_value_leads = [l for l in leads if l.total_score >= min_score]
        return self.map_batch(high_value_leads)
    
    def get_ecosystem_statistics(self, mappings: List[LeadContractorMapping]) -> Dict:
        """Get statistics about ecosystem mapping."""
        stats = {
            "total_mappings": len(mappings),
            "by_layer": {1: 0, 2: 0, 3: 0, 4: 0},
            "by_type": {},
            "average_confidence": 0.0,
            "top_companies": {},
        }
        
        if not mappings:
            return stats
        
        confidences = []
        
        for mapping in mappings:
            stats["by_layer"][mapping.identified_layer] += 1
            stats["by_type"][mapping.company_type] = stats["by_type"].get(mapping.company_type, 0) + 1
            confidences.append(mapping.mapping_confidence)
            
            # Track companies
            stats["top_companies"][mapping.company] = stats["top_companies"].get(mapping.company, 0) + 1
        
        stats["average_confidence"] = sum(confidences) / len(confidences) if confidences else 0
        
        # Sort top companies
        stats["top_companies"] = dict(
            sorted(stats["top_companies"].items(), key=lambda x: x[1], reverse=True)[:10]
        )
        
        return stats
    
    def identify_bottleneck_signals(self, mappings: List[LeadContractorMapping]) -> List[Dict]:
        """Identify potential bottleneck signals from lead mappings."""
        signals = []
        
        # Count bottleneck expertise
        bottleneck_counts = {}
        for mapping in mappings:
            for bottleneck in mapping.bottlenecks_expertise:
                bottleneck_counts[bottleneck] = bottleneck_counts.get(bottleneck, 0) + 1
        
        # Generate signals for high-frequency bottlenecks
        for bottleneck_id, count in bottleneck_counts.items():
            if count >= 2:  # At least 2 leads have expertise
                bottleneck_info = BOTTLENECK_PATTERNS.get(bottleneck_id, {})
                signals.append({
                    "bottleneck_id": bottleneck_id,
                    "name": bottleneck_info.get("name", bottleneck_id),
                    "severity": bottleneck_info.get("severity", "medium"),
                    "lead_count": count,
                    "opportunity": f"Connect leads with bottleneck expertise for contract opportunities",
                })
        
        return sorted(signals, key=lambda x: x["lead_count"], reverse=True)
    
    def get_contractor_relationships(self, company: str) -> List[Dict]:
        """Get all relationships for a company."""
        relationships = []
        
        for from_company, to_company, rel_type in self.ecosystem.relationships:
            if from_company == company or to_company == company:
                relationships.append({
                    "company": from_company if to_company == company else to_company,
                    "relationship": rel_type,
                    "direction": "upstream" if (from_company == company and rel_type == "primary_contractor") else "downstream",
                })
        
        return relationships


# ============================================================================
# UTILITY FUNCTIONS
# ============================================================================


def get_contractor_mapper() -> ContractorMapper:
    """Get a contractor mapper instance."""
    return ContractorMapper()


def get_layer_description(layer: int) -> str:
    """Get description for a contractor layer."""
    descriptions = {
        1: "Project Owners (PIF, Aramco, NEOM) - Mega-project initiators",
        2: "Tier-1 EPC Contractors - Primary contractors for major projects",
        3: "Specialized Subcontractors - Niche service providers",
        4: "Tracked Subcontractors - Emerging opportunities",
    }
    return descriptions.get(layer, "Unknown layer")


# ============================================================================
# EXPORTS
# ============================================================================

__all__ = [
    "ContractorMapper",
    "ContractorNode",
    "EcosystemMap",
    "LeadContractorMapping",
    "BOTTLENECK_PATTERNS",
    "LAYER_1_OWNERS",
    "LAYER_2_TIER1_CONTRACTORS",
    "LAYER_3_4_SUBCONTRACTORS",
    "get_contractor_mapper",
    "get_layer_description",
]
