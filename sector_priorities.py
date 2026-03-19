"""
Sector Priorities Module for Saudi LinkedIn Autonomous Intelligence System.

This module defines the tiered sector priority system for lead scoring:
- Tier S (Highest): Boring-but-Lucrative, Predictive AI, Industrial Automation
- Tier A: Digital Twins, BIM, Sovereign Ledger AI
- Tier B: Financial Infrastructure
"""

from typing import Dict, List, Set
from dataclasses import dataclass
from enum import Enum


class SectorTier(Enum):
    """Enumeration of sector priority tiers."""
    TIER_S = "S"
    TIER_A = "A"
    TIER_B = "B"
    UNKNOWN = "Unknown"


@dataclass
class SectorDefinition:
    """Definition of a sector with its tier and keywords."""
    name: str
    tier: SectorTier
    keywords: List[str]
    description: str


# ============================================================================
# TIER S: HIGHEST PRIORITY
# "Boring-but-Lucrative Operational Systems"
# These are the backbone infrastructure sectors that drive mega-projects
# ============================================================================

TIER_S_SECTORS: Dict[str, SectorDefinition] = {
    "predictive_maintenance": SectorDefinition(
        name="Predictive Maintenance AI",
        tier=SectorTier.TIER_S,
        keywords=[
            "predictive maintenance",
            "condition monitoring",
            "asset reliability",
            "failure prediction",
            "maintenance optimization",
            "CMMS",
            "enterprise asset management",
            "PdM",
            "reliability engineering",
        ],
        description="AI-powered predictive maintenance for industrial assets",
    ),
    "industrial_automation": SectorDefinition(
        name="Industrial & Logistics Automation",
        tier=SectorTier.TIER_S,
        keywords=[
            "industrial automation",
            "SCADA",
            "DCS",
            "PLC programming",
            "process automation",
            "logistics automation",
            "warehouse automation",
            "robotics",
            "cobots",
            "autonomous vehicles",
            "AGV",
            "AMR",
            "manufacturing automation",
        ],
        description="Automation systems for manufacturing and logistics operations",
    ),
    "operational_systems": SectorDefinition(
        name="Boring-but-Lucrative Operational Systems",
        tier=SectorTier.TIER_S,
        keywords=[
            "operations management",
            "facilities management",
            "building management",
            "HVAC",
            "fire safety",
            "security systems",
            "access control",
            "CCTV",
            "energy management",
            "BMS",
            "FM systems",
            "property management",
        ],
        description="Essential operational infrastructure systems",
    ),
    "construction_technology": SectorDefinition(
        name="Construction Technology",
        tier=SectorTier.TIER_S,
        keywords=[
            "construction technology",
            "construction software",
            "project management",
            "BIM",
            " prefabrication",
            "modular construction",
            "construction robotics",
            "3D printing construction",
            "smart construction",
        ],
        description="Technology solutions for construction industry",
    ),
    "water_infrastructure": SectorDefinition(
        name="Water & Desalination Infrastructure",
        tier=SectorTier.TIER_S,
        keywords=[
            "desalination",
            "water treatment",
            "wastewater",
            "SWRO",
            "MED",
            "MSF",
            "water infrastructure",
            "pipeline",
            "water distribution",
            "irrigation",
        ],
        description="Water and desalination systems",
    ),
    "power_infrastructure": SectorDefinition(
        name="Power & Energy Infrastructure",
        tier=SectorTier.TIER_S,
        keywords=[
            "power generation",
            "transmission",
            "distribution",
            "grid",
            "substation",
            "transformer",
            "solar power",
            "wind power",
            "renewable energy",
            "grid management",
        ],
        description="Power and energy infrastructure systems",
    ),
    "logistics_supply_chain": SectorDefinition(
        name="Logistics & Supply Chain",
        tier=SectorTier.TIER_S,
        keywords=[
            "logistics",
            "supply chain",
            "freight",
            "shipping",
            "ports",
            "air cargo",
            "warehousing",
            "distribution",
            "last mile",
            "cold chain",
        ],
        description="Logistics and supply chain systems",
    ),
    "transportation_infrastructure": SectorDefinition(
        name="Transportation Infrastructure",
        tier=SectorTier.TIER_S,
        keywords=[
            "transportation",
            "railway",
            "metro",
            "highway",
            "airport",
            "seaport",
            "roads",
            "bridges",
            "tunnels",
            "infrastructure",
        ],
        description="Transportation and civil infrastructure",
    ),
}


# ============================================================================
# TIER A: HIGH PRIORITY
# Digital Twins, BIM Platforms, Sovereign Ledger AI (SLAI)
# ============================================================================

TIER_A_SECTORS: Dict[str, SectorDefinition] = {
    "digital_twins": SectorDefinition(
        name="Digital Twins & BIM Platforms",
        tier=SectorTier.TIER_A,
        keywords=[
            "digital twin",
            "digital twin platform",
            "virtual twin",
            "simulation",
            "digital replication",
            "IoT integration",
            "real-time simulation",
        ],
        description="Digital twin technology for infrastructure",
    ),
    "building_information_modeling": SectorDefinition(
        name="Building Information Modeling (BIM)",
        tier=SectorTier.TIER_A,
        keywords=[
            "BIM",
            "building information modeling",
            "Revit",
            "Archicad",
            "BIM management",
            "BIM coordination",
            "3D modeling",
        ],
        description="BIM platforms and services",
    ),
    "sovereign_ledger": SectorDefinition(
        name="Sovereign Ledger AI (SLAI)",
        tier=SectorTier.TIER_A,
        keywords=[
            "sovereign ledger",
            "central bank digital currency",
            "CBDC",
            "blockchain",
            "distributed ledger",
            "fintech",
            "payment infrastructure",
            "financial technology",
        ],
        description="Sovereign financial infrastructure and ledger systems",
    ),
    "smart_city": SectorDefinition(
        name="Smart City & IoT",
        tier=SectorTier.TIER_A,
        keywords=[
            "smart city",
            "IoT",
            "smart infrastructure",
            "urban technology",
            "city management",
            "smart grid",
            "smart lighting",
            "smart parking",
            "urban IoT",
        ],
        description="Smart city and IoT infrastructure",
    ),
    "cybersecurity": SectorDefinition(
        name="Cybersecurity & Defense",
        tier=SectorTier.TIER_A,
        keywords=[
            "cybersecurity",
            "information security",
            "network security",
            "data protection",
            "cyber defense",
            "security consulting",
            "penetration testing",
            "SOC",
        ],
        description="Cybersecurity solutions",
    ),
    "ai_ml_platforms": SectorDefinition(
        name="AI & Machine Learning Platforms",
        tier=SectorTier.TIER_A,
        keywords=[
            "artificial intelligence",
            "machine learning",
            "deep learning",
            "AI platform",
            "MLOps",
            "AI infrastructure",
            "neural networks",
            "computer vision",
            "NLP",
        ],
        description="AI and ML platforms and infrastructure",
    ),
    "cloud_infrastructure": SectorDefinition(
        name="Cloud & Data Infrastructure",
        tier=SectorTier.TIER_A,
        keywords=[
            "cloud computing",
            "data center",
            "cloud infrastructure",
            "AWS",
            "Azure",
            "Google Cloud",
            "hybrid cloud",
            "edge computing",
            "data infrastructure",
        ],
        description="Cloud and data center infrastructure",
    ),
}


# ============================================================================
# TIER B: STANDARD PRIORITY
# Financial Infrastructure
# ============================================================================

TIER_B_SECTORS: Dict[str, SectorDefinition] = {
    "financial_infrastructure": SectorDefinition(
        name="Financial Infrastructure",
        tier=SectorTier.TIER_B,
        keywords=[
            "banking",
            "financial services",
            "investment",
            "wealth management",
            "asset management",
            "private banking",
            "investment banking",
            "fintech",
            "Islamic finance",
        ],
        description="Financial services and infrastructure",
    ),
    "real_estate_development": SectorDefinition(
        name="Real Estate Development",
        tier=SectorTier.TIER_B,
        keywords=[
            "real estate",
            "property development",
            "real estate investment",
            "commercial real estate",
            "residential development",
            "property management",
            "real estate finance",
        ],
        description="Real estate development and investment",
    ),
    "hospitality_tourism": SectorDefinition(
        name="Hospitality & Tourism",
        tier=SectorTier.TIER_B,
        keywords=[
            "hospitality",
            "tourism",
            "hotels",
            "resorts",
            "travel",
            "tourism development",
            "hospitality management",
            "luxury hospitality",
        ],
        description="Tourism and hospitality infrastructure",
    ),
    "healthcare_infrastructure": SectorDefinition(
        name="Healthcare Infrastructure",
        tier=SectorTier.TIER_B,
        keywords=[
            "healthcare",
            "hospital",
            "medical infrastructure",
            "healthcare technology",
            "medical equipment",
            "healthcare services",
            "telemedicine",
        ],
        description="Healthcare infrastructure and services",
    ),
    "education_technology": SectorDefinition(
        name="Education & Research",
        tier=SectorTier.TIER_B,
        keywords=[
            "education",
            "higher education",
            "research",
            "university",
            "edtech",
            "education technology",
            "academic",
            "scientific research",
        ],
        description="Education and research institutions",
    ),
}


# ============================================================================
# COMBINED SECTOR DICTIONARY
# ============================================================================

ALL_SECTORS: Dict[str, SectorDefinition] = {
    **TIER_S_SECTORS,
    **TIER_A_SECTORS,
    **TIER_B_SECTORS,
}


# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def get_sector_tier(sector_key: str) -> SectorTier:
    """
    Get the tier for a given sector key.
    
    Args:
        sector_key: The sector identifier
        
    Returns:
        The sector's tier (TIER_S, TIER_A, TIER_B, or UNKNOWN)
    """
    sector = ALL_SECTORS.get(sector_key.lower())
    return sector.tier if sector else SectorTier.UNKNOWN


def get_tier_sectors(tier: SectorTier) -> List[SectorDefinition]:
    """
    Get all sectors for a given tier.
    
    Args:
        tier: The sector tier to retrieve
        
    Returns:
        List of sector definitions for the specified tier
    """
    return [s for s in ALL_SECTORS.values() if s.tier == tier]


def get_all_keywords() -> Set[str]:
    """
    Get all keywords from all sectors.
    
    Returns:
        Set of all sector keywords
    """
    keywords = set()
    for sector in ALL_SECTORS.values():
        keywords.update(sector.keywords)
    return keywords


def match_sector(text: str) -> List[tuple[str, SectorDefinition, float]]:
    """
    Match a text against all sector keywords and return matches.
    
    Args:
        text: Text to match (e.g., job title, company description)
        
    Returns:
        List of tuples (sector_key, sector_definition, match_score)
    """
    text_lower = text.lower()
    matches = []
    
    for key, sector in ALL_SECTORS.items():
        score = 0
        matched_keywords = 0
        
        for keyword in sector.keywords:
            if keyword.lower() in text_lower:
                score += 1
                matched_keywords += 1
        
        if matched_keywords > 0:
            # Normalize score by number of keywords
            normalized_score = matched_keywords / len(sector.keywords)
            matches.append((key, sector, normalized_score))
    
    # Sort by score descending
    matches.sort(key=lambda x: x[2], reverse=True)
    return matches


def get_tier_score(tier: SectorTier) -> int:
    """
    Convert a tier to a numerical score.
    
    Args:
        tier: The sector tier
        
    Returns:
        Score value: 100 for S, 75 for A, 50 for B, 0 for Unknown
    """
    tier_scores = {
        SectorTier.TIER_S: 100,
        SectorTier.TIER_A: 75,
        SectorTier.TIER_B: 50,
        SectorTier.UNKNOWN: 0,
    }
    return tier_scores.get(tier, 0)


# ============================================================================
# SECTOR EXPORTS
# ============================================================================

__all__ = [
    "SectorTier",
    "SectorDefinition",
    "TIER_S_SECTORS",
    "TIER_A_SECTORS",
    "TIER_B_SECTORS",
    "ALL_SECTORS",
    "get_sector_tier",
    "get_tier_sectors",
    "get_all_keywords",
    "match_sector",
    "get_tier_score",
]
