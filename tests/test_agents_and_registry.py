"""Tests for LangGraph Agent Workforce, KnowledgeIndex, PII-redacted LLM, and SQLAlchemy."""

from pathlib import Path

from telco_rise.agents import KnowledgeIndex, RedactedLlmClient, run_agent_workforce
from telco_rise.discovery import discover_estate
from telco_rise.registry import MigrationRegistry

EUROCONNECT_DIR = Path("synthetic-data/euroconnect")


def test_knowledge_index_and_redacted_llm_client() -> None:
    idx = KnowledgeIndex()
    hits = idx.search("Pricing Procedure QCP Revenue Cloud", top_k=3)
    assert hits
    assert any("skills/" in h.source for h in hits)

    llm = RedactedLlmClient(provider="offline")
    prompt, summary = llm.synthesize_rule_proposal(
        "EuroConnectQCP",
        "QCP",
        "Contact ops@euroconnect.example; token 00D5g000008AbCd!AQEAQSecretToken1234567890",
        [h.source for h in hits],
    )
    assert "ops@euroconnect.example" not in prompt
    assert "AQEAQSecretToken1234567890" not in prompt
    assert "[REDACTED_EMAIL]" in prompt
    assert "[REDACTED_SF_TOKEN]" in prompt
    assert "Deterministic Proposal" in summary


def test_langgraph_agent_workforce_and_sqlalchemy_registry(tmp_path: Path) -> None:
    db_path = tmp_path / "sa_reg.db"
    reg = MigrationRegistry(db_path)
    reg.sync_from_graph(discover_estate(EUROCONNECT_DIR, family_filter="Enterprise Connectivity"))

    report1 = run_agent_workforce(
        EUROCONNECT_DIR,
        family_filter="Enterprise Connectivity",
        db_path=db_path,
    )
    assert report1.executed_agents == [
        "Estate Discovery Agent",
        "Telco Business Analyst Agent",
        "Catalog Architect Agent",
        "Pricing Architect Agent",
        "Integration Architect Agent",
        "Data Migration Agent",
        "Apex Modernisation Agent",
        "DRO / Fulfillment Agent",
        "Testing Agent",
        "Financial Assurance Agent",
        "Migration Control Tower Agent",
    ]
    assert report1.tmf_apis_count >= 9
    assert report1.dro_scenarios_count >= 2
    assert report1.roi_payback_months > 0
    assert len(report1.modernisation_recommendations) >= 4
    assert report1.equivalence_matched == 1
    assert report1.gate_status == "awaiting_human_approval"
    assert any(p.entity_id == "qcp:a0QEC0000001001" for p in report1.proposals)

    reg.approve("a0QEC0000001001", actor="workforce-test")
    report2 = run_agent_workforce(
        EUROCONNECT_DIR,
        family_filter="Enterprise Connectivity",
        db_path=db_path,
    )
    assert report2.equivalence_matched == 2
