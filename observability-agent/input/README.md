# Test Data - Sample Discovery Agent Input

## Overview

This directory contains sample input data from the Discovery Agent for testing the Observability Agent validation logic.

## File: `sample_discovery_input.json`

A simplified test dataset with **5 resources** designed to test WAF/CAF policy validation.

### Test Scenarios

| Resource | Type | Environment | Expected Validation Result |
|----------|------|-------------|---------------------------|
| **vm-web-prod** | Virtual Machine | production | ✅ **PASS** - Complete observability config |
| **app-web-prod** | App Service | production | ⚠️ **PARTIAL** - Has App Insights but retention only 60 days (prod requires 90) |
| **nsg-web-prod** | Network Security Group | production | ❌ **FAIL** - No diagnostic settings at all |
| **sql-prod-001** | SQL Server | production | ❌ **FAIL** - Missing alerts (critical resource), only 30-day retention |
| **vm-dev-test** | Virtual Machine | development | ⚠️ **ACCEPTABLE** - Dev environment, no monitoring (but still flagged) |

### Expected Findings

#### ✅ Compliant (Should Pass)
- **vm-web-prod**: 
  - Has diagnostic settings with required log categories (Administrative, Security)
  - 90-day retention (meets production requirement)
  - Has alert rules for CPU and Memory
  - Sends logs to centralized workspace

#### ⚠️ Partial Compliance (Should Generate Warnings)
- **app-web-prod**:
  - ✅ Has diagnostic settings
  - ✅ Has Application Insights (required for App Services)
  - ✅ Has HTTP 5xx alert
  - ❌ **Retention only 60 days** (production should be 90 days per CAF)
  - ❌ **Missing log category**: AppServiceAppLogs (required per WAF)

#### ❌ Non-Compliant (Should Fail)
- **nsg-web-prod**:
  - ❌ **No diagnostic settings** (production NSG should log flow events)
  - ❌ **No Log Analytics workspace** linkage
  - ❌ Logs not enabled

- **sql-prod-001**:
  - ✅ Has diagnostic settings with required category (SQLSecurityAuditEvents)
  - ❌ **Retention only 30 days** (production critical resource should be 90 days)
  - ❌ **No alert rules** (critical resource type requires alerts per WAF)
  - ❌ Missing log category: Errors (recommended per Azure Monitor docs)

- **vm-dev-test**:
  - ❌ **No diagnostic settings** (even dev VMs should have basic monitoring)
  - ❌ **No alerts**
  - ⚠️ Lower priority since environment=development (30-day retention acceptable)

### WAF/CAF Validation Rules Tested

#### 1. Diagnostic Settings Policy
```python
REQUIRED_LOG_CATEGORIES = {
    "Microsoft.Compute/virtualMachines": ["Administrative", "Security"],
    "Microsoft.Network/networkSecurityGroups": ["NetworkSecurityGroupEvent"],
    "Microsoft.Web/sites": ["AppServiceHTTPLogs", "AppServiceConsoleLogs"],
    "Microsoft.Sql/servers/databases": ["SQLSecurityAuditEvents"],
}

MIN_RETENTION_DAYS = {
    "production": 90,
    "staging": 60,
    "development": 30,
}
```

#### 2. Alert Coverage Policy
```python
CRITICAL_RESOURCE_TYPES = [
    "Microsoft.Compute/virtualMachines",
    "Microsoft.Web/sites",
    "Microsoft.Sql/servers",
]
# All critical resources must have alerts
```

#### 3. Log Analytics Policy
```python
REQUIRE_CENTRALIZED_WORKSPACE = True
# All production resources should send logs to centralized workspace
```

#### 4. Application Insights Policy
```python
REQUIRES_APP_INSIGHTS = [
    "Microsoft.Web/sites",
    "Microsoft.Web/sites/slots",
]
# App Services must have App Insights integration
```

### Expected Assessment Summary

```json
{
  "total_resources": 5,
  "compliant": 1,
  "non_compliant": 4,
  "compliance_percentage": 20,
  "findings": {
    "diagnostic_settings": [
      "Missing diagnostic settings on nsg-web-prod",
      "Missing diagnostic settings on vm-dev-test",
      "Missing log categories on app-web-prod: AppServiceAppLogs",
      "Insufficient retention on app-web-prod: 60 days (minimum: 90 for production)",
      "Insufficient retention on sql-prod-001: 30 days (minimum: 90 for production)"
    ],
    "alert_coverage": [
      "Critical resource sql-prod-001 has no alert rules",
      "Critical resource vm-dev-test has no alert rules"
    ],
    "log_analytics": [
      "Production resource nsg-web-prod not sending logs to workspace",
      "Production resource vm-dev-test not sending logs to workspace"
    ],
    "application_insights": [
      "App Service/AKS app-web-prod has Application Insights (COMPLIANT)"
    ]
  },
  "recommendations": [
    "Enable diagnostic settings on nsg-web-prod with NetworkSecurityGroupEvent logs",
    "Increase retention to 90 days for production resources: app-web-prod, sql-prod-001",
    "Add alert rules to critical resource: sql-prod-001",
    "Configure diagnostic settings on vm-dev-test (development environment)",
    "Add AppServiceAppLogs category to app-web-prod diagnostic settings"
  ]
}
```

## Usage

### Python Testing
```python
import json
from agents.models import DiscoveryInventory

# Load test data
with open("test_data/sample_discovery_input.json") as f:
    data = json.load(f)

# Parse into Pydantic model
inventory = DiscoveryInventory(**data)

# Run assessment
from agents.observability_orchestrator_agent import run_assessment
result = await run_assessment(inventory)
print(result)
```

### Direct JSON Testing
```bash
# Use as input to observability agent
python observability_agent.py --input test_data/sample_discovery_input.json
```

## Test Coverage

This sample covers:
- ✅ Multiple resource types (VMs, App Services, NSGs, SQL Servers)
- ✅ Different environments (production, development)
- ✅ Different criticality levels (high, critical)
- ✅ Various compliance states (fully compliant, partially compliant, non-compliant)
- ✅ Missing diagnostic settings
- ✅ Insufficient retention policies
- ✅ Missing required log categories
- ✅ Missing alert coverage
- ✅ Missing Application Insights
- ✅ Centralized vs. missing Log Analytics workspace linkage

## Extending Test Data

To add more scenarios:

1. **Add a new resource** to the `resources` array
2. **Set `observability_config`** to match your test scenario:
   - Empty arrays/null values = missing configuration
   - Partial arrays = incomplete configuration
   - Complete arrays = compliant configuration
3. **Set environment tag** to control retention requirements:
   - `production` = 90 days minimum
   - `staging` = 60 days minimum
   - `development` = 30 days minimum
4. **Update `resource_summary`** counts

Example - Add a non-compliant Key Vault:
```json
{
  "resource_id": "/subscriptions/sub-prod-001/resourceGroups/rg-security/providers/Microsoft.KeyVault/vaults/kv-secrets-prod",
  "resource_name": "kv-secrets-prod",
  "resource_type": "Microsoft.KeyVault/vaults",
  "location": "eastus",
  "resource_group": "rg-security",
  "subscription_id": "sub-prod-001",
  "tags": {
    "environment": "production",
    "criticality": "critical"
  },
  "properties": {},
  "observability_config": {
    "diagnostic_settings": [],
    "log_analytics_workspaces": [],
    "application_insights": null,
    "alert_rules": [],
    "metrics_enabled": false,
    "logs_enabled": false,
    "retention_days": null
  },
  "arm_template": null,
  "dependencies": []
}
```

This would fail because Key Vaults must have AuditEvent logs enabled per security best practices.
