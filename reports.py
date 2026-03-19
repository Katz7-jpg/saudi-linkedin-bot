"""
Strategic Intelligence Report Generator for Saudi LinkedIn Autonomous Intelligence System.

This module generates comprehensive intelligence reports including:
- High-priority lead lists
- Engagement pathway recommendations
- Lucre potential scores
- Emerging bottleneck signals
- SKILL intelligence insights
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple
from datetime import datetime
from pathlib import Path
import json
import logging

from lead_scoring import Lead, LeadRecord, get_tier_statistics
from data_store import DataStore
from contractor_mapper import ContractorMapper, LeadContractorMapping, get_layer_description
from skill_integration import (
    SkillIntegration,
    SkillIntelligenceReport,
    OPERATION_PEANUT_SKILLS,
    PHASE0_SKILLS,
)

logger = logging.getLogger(__name__)


# ============================================================================
# LUCRE POTENTIAL DEFINITIONS
# ============================================================================

# Revenue potential tiers based on lead characteristics
LUCRE_TIERS = {
    "tier_s": {
        "min_score": 85,
        "estimated_value_range": (50000, 500000),
        "description": "Strategic Elite - Major contract potential",
        "engagement_intensity": "immediate",
    },
    "tier_a": {
        "min_score": 70,
        "estimated_value_range": (10000, 100000),
        "description": "High Value - Significant opportunity",
        "engagement_intensity": "priority",
    },
    "tier_b": {
        "min_score": 50,
        "estimated_value_range": (1000, 25000),
        "description": "Moderate Value - Standard opportunity",
        "engagement_intensity": "standard",
    },
    "tier_c": {
        "min_score": 0,
        "estimated_value_range": (0, 5000),
        "description": "Low Value - Monitor only",
        "engagement_intensity": "passive",
    },
}


# Engagement pathway definitions
ENGAGEMENT_PATHWAYS = {
    "direct_connection": {
        "description": "Direct connection request with personalized message",
        "success_rate": 0.35,
        "best_for": ["strategic_elite", "high_value"],
        "time_to_response": "3-7 days",
    },
    "content_engagement": {
        "description": "Like/comment on posts before connection",
        "success_rate": 0.45,
        "best_for": ["all_tiers"],
        "time_to_response": "7-14 days",
    },
    "mutual_connection": {
        "description": "Request through mutual connections",
        "success_rate": 0.55,
        "best_for": ["all_tiers"],
        "time_to_response": "1-3 days",
    },
    "group_engagement": {
        "description": "Engage via LinkedIn groups",
        "success_rate": 0.25,
        "best_for": ["high_value", "observe"],
        "time_to_response": "14-30 days",
    },
    "event_based": {
        "description": "Connect around industry events",
        "success_rate": 0.60,
        "best_for": ["strategic_elite"],
        "time_to_response": "1-7 days",
    },
}


# ============================================================================
# DATA CLASSES
# ============================================================================


@dataclass
class LucrePotential:
    """Lucre (revenue) potential assessment."""
    tier: str
    estimated_value_min: int
    estimated_value_max: int
    confidence: float
    factors: List[str] = field(default_factory=list)
    methodology: str = "Score-based estimation with ecosystem weighting"


@dataclass
class EngagementPathway:
    """Recommended engagement pathway."""
    pathway_type: str
    description: str
    success_rate: float
    recommended_sequence: int
    estimated_timeline: str
    message_templates: List[str] = field(default_factory=list)


@dataclass
class BottleneckSignal:
    """Emerging bottleneck signal."""
    bottleneck_id: str
    name: str
    severity: str
    confidence: float
    evidence_count: int
    related_leads: List[str] = field(default_factory=list)
    opportunity: str = ""


@dataclass
class HighPriorityLead:
    """High-priority lead entry for reports."""
    rank: int
    profile_id: str
    name: str
    company: str
    headline: str
    tier: str
    total_score: float
    skill_score: float
    lucre_potential: LucrePotential
    primary_pathway: EngagementPathway
    ecosystem_layer: int
    key_insights: List[str] = field(default_factory=list)


@dataclass
class IntelligenceSection:
    """Section of the intelligence report."""
    section_id: str
    title: str
    content: Dict = field(default_factory=dict)
    recommendations: List[str] = field(default_factory=list)


@dataclass
class StrategicIntelligenceReport:
    """Complete strategic intelligence report."""
    report_id: str
    generated_at: str
    report_period: str
    
    # Executive summary
    executive_summary: str = ""
    total_leads_analyzed: int = 0
    
    # High-priority leads
    high_priority_leads: List[HighPriorityLead] = field(default_factory=list)
    
    # Engagement pathways
    recommended_pathways: List[EngagementPathway] = field(default_factory=list)
    
    # Lucre analysis
    lucre_summary: Dict = field(default_factory=dict)
    
    # Bottleneck signals
    bottleneck_signals: List[BottleneckSignal] = field(default_factory=list)
    
    # Skill intelligence
    skill_intelligence: Dict = field(default_factory=dict)
    
    # Recommendations
    recommendations: List[str] = field(default_factory=list)
    
    # Metadata
    data_sources: List[str] = field(default_factory=list)
    confidence_level: str = "high"


# ============================================================================
# REPORT GENERATOR CLASS
# ============================================================================


class StrategicReportGenerator:
    """
    Generates strategic intelligence reports for the Saudi LinkedIn bot.
    
    Produces comprehensive reports including:
    - High-priority lead lists
    - Engagement pathway recommendations
    - Lucre potential scores
    - Emerging bottleneck signals
    - SKILL intelligence insights
    """
    
    def __init__(
        self,
        data_store: Optional[DataStore] = None,
        contractor_mapper: Optional[ContractorMapper] = None,
        skill_integration: Optional[SkillIntegration] = None,
    ):
        """
        Initialize the report generator.
        
        Args:
            data_store: Data store instance
            contractor_mapper: Contractor mapper instance
            skill_integration: Skill integration instance
        """
        self.data_store = data_store
        self.contractor_mapper = contractor_mapper or ContractorMapper()
        self.skill_integration = skill_integration or SkillIntegration(self.contractor_mapper)
    
    def generate_report(
        self,
        leads: Optional[List[Lead]] = None,
        lead_records: Optional[List[LeadRecord]] = None,
        min_score: float = 70,
        limit: int = 20,
    ) -> StrategicIntelligenceReport:
        """
        Generate a comprehensive strategic intelligence report.
        
        Args:
            leads: List of Lead objects (optional)
            lead_records: List of LeadRecord from data store (optional)
            min_score: Minimum lead score threshold
            limit: Maximum leads to include
            
        Returns:
            StrategicIntelligenceReport
        """
        # Get leads from data store if not provided
        if leads is None and lead_records is None and self.data_store:
            lead_records = self.data_store.get_all_leads()
        
        # Convert LeadRecords to Leads if needed
        if lead_records:
            leads = self._convert_records_to_leads(lead_records)
        
        if not leads:
            return self._empty_report()
        
        # Generate report components
        report_id = f"report_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}"
        
        # High-priority leads
        high_priority = self._generate_high_priority_leads(leads, min_score, limit)
        
        # Engagement pathways
        pathways = self._generate_engagement_pathways(high_priority)
        
        # Lucre analysis
        lucre_summary = self._analyze_lucre_potential(leads)
        
        # Bottleneck signals
        bottlenecks = self._identify_bottleneck_signals(leads)
        
        # Skill intelligence
        skill_intel = self._generate_skill_intelligence(leads, min_score)
        
        # Executive summary
        summary = self._generate_executive_summary(
            len(leads), high_priority, lucre_summary, bottlenecks
        )
        
        # Overall recommendations
        recommendations = self._generate_recommendations(
            high_priority, pathways, bottlenecks, skill_intel
        )
        
        return StrategicIntelligenceReport(
            report_id=report_id,
            generated_at=datetime.utcnow().isoformat(),
            report_period=f"Last {limit} leads",
            executive_summary=summary,
            total_leads_analyzed=len(leads),
            high_priority_leads=high_priority,
            recommended_pathways=pathways,
            lucre_summary=lucre_summary,
            bottleneck_signals=bottlenecks,
            skill_intelligence=skill_intel,
            recommendations=recommendations,
            data_sources=["linkedin_profiles", "contractor_ecosystem", "skill_analysis"],
        )
    
    def _convert_records_to_leads(self, records: List[LeadRecord]) -> List[Lead]:
        """Convert LeadRecords to Lead objects."""
        leads = []
        for record in records:
            lead = Lead(
                profile_id=record.profile_id,
                name=record.name,
                headline=record.headline,
                company=record.company,
                location=record.location,
                industry=record.industry,
                connection_degree=record.connection_degree,
                profile_url=record.profile_url,
                total_score=record.total_score,
                tier=record.tier,
                primary_sector=record.primary_sector,
                keywords_matched=record.keywords_matched,
            )
            leads.append(lead)
        return leads
    
    def _empty_report(self) -> StrategicIntelligenceReport:
        """Generate an empty report."""
        return StrategicIntelligenceReport(
            report_id=f"report_empty_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}",
            generated_at=datetime.utcnow().isoformat(),
            report_period="No data",
            executive_summary="No leads available for analysis",
            recommendations=["Add leads to the system to generate reports"],
        )
    
    def _generate_high_priority_leads(
        self,
        leads: List[Lead],
        min_score: float,
        limit: int,
    ) -> List[HighPriorityLead]:
        """Generate high-priority lead list with full intelligence."""
        # Filter and sort leads
        scored_leads = [
            (lead, self.skill_integration.analyze_lead(lead))
            for lead in leads
            if lead.total_score >= min_score
        ]
        
        # Sort by skill score
        scored_leads.sort(key=lambda x: x[1].skill_score, reverse=True)
        
        high_priority = []
        for i, (lead, skill_report) in enumerate(scored_leads[:limit]):
            # Get ecosystem mapping
            ecosystem = self.contractor_mapper.map_lead_to_ecosystem(lead)
            
            # Calculate lucre potential
            lucre = self._calculate_lucre_potential(lead, ecosystem, skill_report)
            
            # Get primary pathway
            pathway = self._get_recommended_pathway(lead.tier, ecosystem)
            
            # Generate key insights
            insights = self._generate_lead_insights(lead, ecosystem, skill_report)
            
            high_priority.append(HighPriorityLead(
                rank=i + 1,
                profile_id=lead.profile_id,
                name=lead.name,
                company=lead.company,
                headline=lead.headline,
                tier=lead.tier,
                total_score=lead.total_score,
                skill_score=skill_report.skill_score,
                lucre_potential=lucre,
                primary_pathway=pathway,
                ecosystem_layer=ecosystem.identified_layer,
                key_insights=insights,
            ))
        
        return high_priority
    
    def _calculate_lucre_potential(
        self,
        lead: Lead,
        ecosystem: LeadContractorMapping,
        skill_report: SkillIntelligenceReport,
    ) -> LucrePotential:
        """Calculate lucre (revenue) potential for a lead."""
        # Determine base tier
        if lead.tier == "strategic_elite" or skill_report.skill_score >= 85:
            tier = "tier_s"
        elif lead.tier == "high_value" or skill_report.skill_score >= 70:
            tier = "tier_a"
        elif lead.total_score >= 50:
            tier = "tier_b"
        else:
            tier = "tier_c"
        
        tier_info = LUCRE_TIERS[tier]
        
        # Apply ecosystem weighting
        layer_multiplier = 1.5 if ecosystem.identified_layer <= 2 else 1.0
        if ecosystem.identified_layer == 1:
            layer_multiplier = 2.0
        
        # Calculate value range
        value_min = int(tier_info["estimated_value_range"][0] * layer_multiplier)
        value_max = int(tier_info["estimated_value_range"][1] * layer_multiplier)
        
        # Calculate confidence
        confidence = min(skill_report.skill_score / 100 * 0.7 + ecosystem.mapping_confidence * 0.3, 1.0)
        
        # Generate factors
        factors = [
            f"Base tier: {tier}",
            f"Ecosystem layer: {ecosystem.identified_layer}",
            f"Skill matches: {len(skill_report.operation_peanut_matches)}",
        ]
        if ecosystem.parent_companies:
            factors.append(f"Parent companies: {', '.join(ecosystem.parent_companies[:2])}")
        
        return LucrePotential(
            tier=tier,
            estimated_value_min=value_min,
            estimated_value_max=value_max,
            confidence=confidence,
            factors=factors,
        )
    
    def _get_recommended_pathway(
        self,
        tier: str,
        ecosystem: LeadContractorMapping,
    ) -> EngagementPathway:
        """Get recommended engagement pathway."""
        # Determine best pathway based on tier and ecosystem
        if tier == "strategic_elite" or ecosystem.identified_layer <= 2:
            pathway_key = "mutual_connection"
        elif ecosystem.identified_layer == 3:
            pathway_key = "content_engagement"
        else:
            pathway_key = "direct_connection"
        
        pathway_info = ENGAGEMENT_PATHWAYS[pathway_key]
        
        return EngagementPathway(
            pathway_type=pathway_key,
            description=pathway_info["description"],
            success_rate=pathway_info["success_rate"],
            recommended_sequence=1,
            estimated_timeline=pathway_info["time_to_response"],
            message_templates=self._get_message_templates(pathway_key, tier),
        )
    
    def _get_message_templates(self, pathway: str, tier: str) -> List[str]:
        """Get message templates for pathway."""
        templates = {
            "direct_connection": [
                "Dear {name}, your leadership in {sector} at {company} is inspiring. I'd love to connect and discuss potential synergies.",
                "Hello {name}, your work at {company} aligns with initiatives we're pursuing. Let's connect.",
            ],
            "content_engagement": [
                "Your insights on {topic} are valuable. Would love to connect.",
            ],
            "mutual_connection": [
                "Dear {name}, we share connections in the {sector} space. Would welcome the opportunity to connect.",
            ],
        }
        return templates.get(pathway, ["Let's connect."])
    
    def _generate_lead_insights(
        self,
        lead: Lead,
        ecosystem: LeadContractorMapping,
        skill_report: SkillIntelligenceReport,
    ) -> List[str]:
        """Generate key insights for a lead."""
        insights = []
        
        # Add skill insights
        if skill_report.intelligence_insights:
            insights.extend(skill_report.intelligence_insights[:2])
        
        # Add ecosystem insights
        if ecosystem.identified_layer <= 2:
            layer_desc = get_layer_description(ecosystem.identified_layer)
            insights.append(f"Ecosystem position: {layer_desc}")
        
        # Add bottleneck expertise
        if ecosystem.bottlenecks_expertise:
            insights.append(f"Bottleneck expertise: {', '.join(ecosystem.bottlenecks_expertise)}")
        
        # Add lucre potential summary
        if skill_report.engagement_priority in ["immediate", "high"]:
            insights.append(f"Engagement priority: {skill_report.engagement_priority.upper()}")
        
        return insights[:3]  # Limit to top 3 insights
    
    def _generate_engagement_pathways(
        self,
        high_priority_leads: List[HighPriorityLead],
    ) -> List[EngagementPathway]:
        """Generate recommended engagement pathways."""
        pathways = []
        
        # Analyze which pathways are recommended
        pathway_counts = {}
        for lead in high_priority_leads:
            pt = lead.primary_pathway.pathway_type
            pathway_counts[pt] = pathway_counts.get(pt, 0) + 1
        
        # Create ordered list of pathways
        for pathway_key, info in ENGAGEMENT_PATHWAYS.items():
            count = pathway_counts.get(pathway_key, 0)
            if count > 0:
                pathway = EngagementPathway(
                    pathway_type=pathway_key,
                    description=info["description"],
                    success_rate=info["success_rate"],
                    recommended_sequence=len(pathways) + 1,
                    estimated_timeline=info["time_to_response"],
                )
                pathways.append(pathway)
        
        return pathways
    
    def _analyze_lucre_potential(self, leads: List[Lead]) -> Dict:
        """Analyze overall lucre potential."""
        tier_counts = {"tier_s": 0, "tier_a": 0, "tier_b": 0, "tier_c": 0}
        total_value_min = 0
        total_value_max = 0
        
        for lead in leads:
            if lead.tier == "strategic_elite" or lead.total_score >= 85:
                tier = "tier_s"
                tier_counts["tier_s"] += 1
                total_value_min += 50000
                total_value_max += 500000
            elif lead.tier == "high_value" or lead.total_score >= 70:
                tier = "tier_a"
                tier_counts["tier_a"] += 1
                total_value_min += 10000
                total_value_max += 100000
            elif lead.total_score >= 50:
                tier = "tier_b"
                tier_counts["tier_b"] += 1
                total_value_min += 1000
                total_value_max += 25000
            else:
                tier = "tier_c"
                tier_counts["tier_c"] += 1
        
        return {
            "tier_distribution": tier_counts,
            "total_pipeline_value_min": total_value_min,
            "total_pipeline_value_max": total_value_max,
            "average_deal_size": (total_value_min + total_value_max) // 2 // max(len(leads), 1),
        }
    
    def _identify_bottleneck_signals(self, leads: List[Lead]) -> List[BottleneckSignal]:
        """Identify emerging bottleneck signals."""
        # Use contractor mapper to get bottleneck signals
        mappings = self.contractor_mapper.map_batch(leads)
        bottleneck_data = self.contractor_mapper.identify_bottleneck_signals(mappings)
        
        signals = []
        for data in bottleneck_data[:5]:  # Top 5 bottlenecks
            signal = BottleneckSignal(
                bottleneck_id=data["bottleneck_id"],
                name=data["name"],
                severity=data["severity"],
                confidence=0.75,
                evidence_count=data["lead_count"],
                opportunity=data["opportunity"],
            )
            signals.append(signal)
        
        return signals
    
    def _generate_skill_intelligence(
        self,
        leads: List[Lead],
        min_score: float,
    ) -> Dict:
        """Generate skill intelligence summary."""
        # Analyze leads with skill integration
        reports = self.skill_integration.analyze_batch(leads, min_score)
        
        if not reports:
            return {"summary": "No high-scoring leads for skill analysis"}
        
        # Get summary
        summary = self.skill_integration.get_skill_summary(reports)
        
        # Get top skills
        skill_dist = summary.get("skill_distribution", {})
        top_skills = sorted(skill_dist.items(), key=lambda x: x[1], reverse=True)[:5]
        
        return {
            "total_analyzed": summary["total_analyzed"],
            "by_priority": summary["by_priority"],
            "top_skills": [{"skill": s[0], "count": s[1]} for s in top_skills],
            "average_score_boost": round(summary["average_score_boost"], 2),
            "niche_expertise": summary.get("niche_expertise_distribution", {}),
        }
    
    def _generate_executive_summary(
        self,
        total_leads: int,
        high_priority: List[HighPriorityLead],
        lucre_summary: Dict,
        bottlenecks: List[BottleneckSignal],
    ) -> str:
        """Generate executive summary."""
        elite_count = len([l for l in high_priority if l.tier == "strategic_elite"])
        high_value_count = len([l for l in high_priority if l.tier == "high_value"])
        
        pipeline_min = lucre_summary.get("total_pipeline_value_min", 0)
        pipeline_max = lucre_summary.get("total_pipeline_value_max", 0)
        
        bottleneck_summary = ", ".join([b.name for b in bottlenecks[:3]]) if bottlenecks else "None identified"
        
        summary = f"""
Analysis of {total_leads} leads reveals:
- {elite_count} Strategic Elite leads requiring immediate engagement
- {high_value_count} High Value leads for priority outreach
- Estimated pipeline value: ${pipeline_min:,}-${pipeline_max:,}
- Key bottlenecks: {bottleneck_summary}
- Top opportunities in sovereign infrastructure and industrial AI
        """.strip()
        
        return summary
    
    def _generate_recommendations(
        self,
        high_priority: List[HighPriorityLead],
        pathways: List[EngagementPathway],
        bottlenecks: List[BottleneckSignal],
        skill_intel: Dict,
    ) -> List[str]:
        """Generate actionable recommendations."""
        recommendations = []
        
        # Priority recommendations based on leads
        if high_priority:
            top_lead = high_priority[0]
            recommendations.append(
                f"Immediate: Engage with {top_lead.name} at {top_lead.company} "
                f"(Score: {top_lead.skill_score:.0f}, Pathway: {top_lead.primary_pathway.pathway_type})"
            )
        
        # Pathway recommendations
        if pathways:
            best_pathway = pathways[0]
            recommendations.append(
                f"Priority pathway: {best_pathway.pathway_type} "
                f"(Success rate: {best_pathway.success_rate * 100:.0f}%)"
            )
        
        # Bottleneck recommendations
        if bottlenecks:
            for bottleneck in bottlenecks[:2]:
                recommendations.append(
                    f"Bottleneck opportunity: {bottleneck.name} "
                    f"({bottleneck.evidence_count} experts identified)"
                )
        
        # Skill-based recommendations
        top_skills = skill_intel.get("top_skills", [])
        if top_skills:
            skill_names = [s["skill"] for s in top_skills[:3]]
            recommendations.append(
                f"Focus areas: {', '.join(skill_names)} - leverage for value propositions"
            )
        
        return recommendations
    
    def export_report(
        self,
        report: StrategicIntelligenceReport,
        filepath: Path,
        format: str = "json",
    ) -> bool:
        """
        Export report to file.
        
        Args:
            report: Report to export
            filepath: Output file path
            format: Export format (json or markdown)
            
        Returns:
            True if successful
        """
        try:
            if format == "json":
                return self._export_json(report, filepath)
            elif format == "markdown":
                return self._export_markdown(report, filepath)
            else:
                logger.error(f"Unknown export format: {format}")
                return False
        except Exception as e:
            logger.error(f"Error exporting report: {e}")
            return False
    
    def _export_json(self, report: StrategicIntelligenceReport, filepath: Path) -> bool:
        """Export report as JSON."""
        # Convert dataclasses to dicts
        report_dict = {
            "report_id": report.report_id,
            "generated_at": report.generated_at,
            "report_period": report.report_period,
            "executive_summary": report.executive_summary,
            "total_leads_analyzed": report.total_leads_analyzed,
            "high_priority_leads": [
                {
                    "rank": l.rank,
                    "profile_id": l.profile_id,
                    "name": l.name,
                    "company": l.company,
                    "headline": l.headline,
                    "tier": l.tier,
                    "total_score": l.total_score,
                    "skill_score": l.skill_score,
                    "lucre_potential": {
                        "tier": l.lucre_potential.tier,
                        "estimated_value_min": l.lucre_potential.estimated_value_min,
                        "estimated_value_max": l.lucre_potential.estimated_value_max,
                        "confidence": l.lucre_potential.confidence,
                    },
                    "primary_pathway": l.primary_pathway.pathway_type,
                    "ecosystem_layer": l.ecosystem_layer,
                    "key_insights": l.key_insights,
                }
                for l in report.high_priority_leads
            ],
            "lucre_summary": report.lucre_summary,
            "bottleneck_signals": [
                {
                    "name": b.name,
                    "severity": b.severity,
                    "evidence_count": b.evidence_count,
                }
                for b in report.bottleneck_signals
            ],
            "skill_intelligence": report.skill_intelligence,
            "recommendations": report.recommendations,
        }
        
        with open(filepath, "w") as f:
            json.dump(report_dict, f, indent=2)
        
        return True
    
    def _export_markdown(self, report: StrategicIntelligenceReport, filepath: Path) -> bool:
        """Export report as Markdown."""
        lines = [
            f"# Strategic Intelligence Report",
            f"",
            f"**Report ID:** {report.report_id}",
            f"**Generated:** {report.generated_at}",
            f"**Period:** {report.report_period}",
            f"",
            f"## Executive Summary",
            f"",
            report.executive_summary,
            f"",
            f"## High-Priority Leads",
            f"",
        ]
        
        for lead in report.high_priority_leads[:10]:
            lines.extend([
                f"### {lead.rank}. {lead.name}",
                f"**Company:** {lead.company}",
                f"**Headline:** {lead.headline}",
                f"**Tier:** {lead.tier} | **Score:** {lead.skill_score:.0f}",
                f"**Lucre Potential:** ${lead.lucre_potential.estimated_value_min:,}-${lead.lucre_potential.estimated_value_max:,}",
                f"**Pathway:** {lead.primary_pathway.pathway_type}",
                f"**Ecosystem Layer:** {lead.ecosystem_layer}",
                f"",
            ])
        
        lines.extend([
            f"## Recommendations",
            f"",
        ])
        
        for rec in report.recommendations:
            lines.append(f"- {rec}")
        
        with open(filepath, "w") as f:
            f.write("\n".join(lines))
        
        return True


# ============================================================================
# UTILITY FUNCTIONS
# ============================================================================


def get_report_generator(
    data_store: Optional[DataStore] = None,
) -> StrategicReportGenerator:
    """Get a report generator instance."""
    return StrategicReportGenerator(data_store=data_store)


# ============================================================================
# EXPORTS
# ============================================================================

__all__ = [
    "StrategicReportGenerator",
    "StrategicIntelligenceReport",
    "HighPriorityLead",
    "LucrePotential",
    "EngagementPathway",
    "BottleneckSignal",
    "LUCRE_TIERS",
    "ENGAGEMENT_PATHWAYS",
    "get_report_generator",
]
