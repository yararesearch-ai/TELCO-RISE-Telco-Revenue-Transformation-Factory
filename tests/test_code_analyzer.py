"""Tests for static QCP/Apex analyzer and deep CPQ relational sf extraction."""

import json
import subprocess

from telco_rise.connectors import SalesforceCLIConnector
from telco_rise.discovery.code_analyzer import analyze_apex_class, analyze_qcp_script


def test_qcp_and_apex_static_analyzer() -> None:
    qcp_code = (
        "export function onBeforeCalculate(quote, lines) {\n"
        "  lines.forEach(l => {\n"
        "    if (l.record['SBQQ__ProductCode__c'] === 'EC-DIA-BASE') {\n"
        "      l.record['SBQQ__NetPrice__c'] = l.record['Site_Distance_Km__c'] * 85;\n"
        "    }\n"
        "  });\n"
        "}"
    )
    q_res = analyze_qcp_script(qcp_code, {"EC-DIA-BASE", "EC-CPE-RTR"})
    assert q_res.hooks == ["onBeforeCalculate"]
    assert q_res.referenced_skus == ["EC-DIA-BASE"]
    assert "SBQQ__NetPrice__c" in q_res.mutated_fields
    assert "Site_Distance_Km__c" in q_res.referenced_fields

    apex_body = (
        "public class MyHook {\n"
        "  public void run(List<Id> ids) {\n"
        "    for (Id i : ids) { List<Product2> p = [SELECT Id FROM Product2]; }\n"
        "    HttpRequest req = new HttpRequest();\n"
        "    req.setEndpoint('callout:OSS_Feasibility');\n"
        "  }\n"
        "}"
    )
    a_res = analyze_apex_class(apex_body, {"EC-DIA-BASE"})
    assert a_res.has_http_callout is True
    assert a_res.potential_soql_in_loop is True
    assert "OSS_Feasibility" in a_res.callouts


def test_deep_salesforce_connector_stitches_conditions_tiers_and_analytics() -> None:
    def fake_runner(args: list[str]) -> subprocess.CompletedProcess[str]:
        q = args[args.index("--query") + 1]
        if "FROM Product2" in q:
            recs = [{"Id": "01t1", "ProductCode": "DIA-PRO", "Name": "DIA Pro", "IsActive": True}]
        elif "FROM SBQQ__PriceRule__c" in q:
            recs = [{"Id": "a0R1", "Name": "DIA Tier", "SBQQ__Active__c": True}]
        elif "FROM SBQQ__PriceCondition__c" in q:
            recs = [{"Id": "a0C1", "SBQQ__Rule__c": "a0R1", "SBQQ__Value__c": "DIA-PRO"}]
        elif "FROM SBQQ__LookupQuery__c" in q:
            recs = [{"Id": "a0L1", "Name": "RateCard", "SBQQ__PriceRule2__c": "a0R1"}]
        elif "FROM SBQQ__DiscountSchedule__c" in q:
            recs = [{"Id": "a0D1", "Name": "Vol", "SBQQ__Type__c": "Slab"}]
        elif "FROM SBQQ__DiscountTier__c" in q:
            recs = [
                {
                    "Id": "a0T1",
                    "Name": "5+",
                    "SBQQ__Schedule__c": "a0D1",
                    "SBQQ__LowerBound__c": 5,
                    "SBQQ__Discount__c": 15,
                }
            ]
        elif "FROM Report" in q:
            recs = [{"Id": "00O1", "Name": "ARR Report", "FolderName": "Billing"}]
        elif "FROM PermissionSet" in q:
            recs = [{"Id": "0PS1", "Name": "CPQ_Admin", "Label": "CPQ Admin"}]
        else:
            recs = []
        return subprocess.CompletedProcess(
            args=args,
            returncode=0,
            stdout=json.dumps({"result": {"records": recs}}),
            stderr="",
        )

    snap = SalesforceCLIConnector(runner=fake_runner).extract_snapshot("deep-sbx")
    assert snap.price_rules[0]["target_skus"] == ["DIA-PRO"]
    assert snap.price_rules[0]["lookup_query_ids"] == ["a0L1"]
    assert snap.discount_schedules[0]["tiers"][0]["Discount"] == 15
    assert snap.analytics_reports[0]["Name"] == "ARR Report"
    assert snap.permission_sets[0]["Name"] == "CPQ_Admin"
