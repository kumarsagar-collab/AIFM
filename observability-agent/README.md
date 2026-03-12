# Observability Agent

Azure Observability Agent that validates Azure monitoring and observability posture against CAF/WAF best practices.

## Features

✅ **No Azure API Calls** - Validates pre-populated data from Discovery Agent  
✅ **CAF/WAF Validation** - Hard-coded policies based on Azure best practices  
✅ **Clean & Minimal** - Simple Python validation logic  
✅ **JSON Reports** - Generates compliance assessment reports  

## Quick Start

```bash
# Activate virtual environment
.venv\Scripts\Activate.ps1

# Run assessment
cd observability-agent
python observability_agent.py
```

## Input

Receives JSON from Discovery Agent:

```json
{
  "discovery_id": "discovery-2024-001",
  "timestamp": "2024-03-15T10:00:00Z",
  "resources": [
    {
      "resource_id": "/subscriptions/.../vm-web-prod",
      "resource_name": "vm-web-prod",
      "resource_type": "Microsoft.Compute/virtualMachines",
      "observability_config": {
        "diagnostic_settings": [...],
        "log_analytics_workspaces": [...],
        "alert_rules": [...],
        "retention_days": 90
      }
    }
  ]
}
```

## Validation Policies

### 1. Diagnostic Settings (`agents/policies.py`)

- **Retention by Environment**:
  - Production: 90 days
  - Staging: 60 days
  - Development: 30 days

- **Required Log Categories**:
  - VMs: Administrative, Security
  - NSGs: NetworkSecurityGroupEvent
  - App Services: AppServiceHTTPLogs, AppServiceAppLogs
  - SQL: SQLSecurityAuditEvents, Errors
  - Key Vault: AuditEvent

### 2. Alert Coverage

- VMs, SQL, App Services require alerts
- Validates critical resources have monitoring

### 3. Log Analytics

- Validates centralized workspace integration
- Ensures logs are sent to Log Analytics

### 4. Application Insights

- App Services require Application Insights
- Validates APM configuration

## Output

Assessment report in `output/assessment_{discovery_id}.json`:

```json
{
  "discovery_id": "discovery-2024-001",
  "assessment_timestamp": "2024-03-15T10:05:00Z",
  "total_resources": 5,
  "compliant_resources": 1,
  "compliance_percentage": 20.0,
  "findings": [...],
  "summary": {
    "critical": 0,
    "high": 5,
    "medium": 6,
    "low": 0,
    "info": 1
  }
}
```

## Project Structure

```
observability-agent/
├── agents/
│   ├── __init__.py           # Package exports
│   ├── models.py             # Pydantic models
│   ├── policies.py           # CAF/WAF policies (hard-coded)
│   └── validators.py         # Validation logic
├── test_data/
│   ├── sample_discovery_input.json
│   └── README.md
├── input/                    # Discovery Agent input files
├── output/                   # Assessment reports
└── observability_agent.py    # Main entry point
```

## Testing

```bash
# Run against sample data
python observability_agent.py

# Expected output: 20% compliance, 11 findings
```

## Policy Updates

To modify validation rules, edit `agents/policies.py`:

```python
RETENTION_POLICIES = {
    "production": 90,    # Change retention requirements
    "staging": 60,
    "development": 30,
}

REQUIRED_LOG_CATEGORIES = {
    "Microsoft.Compute/virtualMachines": ["Administrative", "Security"],
    # Add new resource types
}
```

## Architecture

**Data Flow:**
1. Discovery Agent → Queries Azure APIs → Populates `observability_config`
2. Observability Agent → Receives JSON → Validates against policies → Generates report

**No Azure Dependencies:**
- No MCP tools
- No Azure SDK calls
- Pure validation logic

## References

- [Azure Well-Architected Framework](https://learn.microsoft.com/azure/well-architected/)
- [Cloud Adoption Framework](https://learn.microsoft.com/azure/cloud-adoption-framework/)
- [Log Analytics Best Practices](https://learn.microsoft.com/azure/well-architected/service-guides/azure-log-analytics)
