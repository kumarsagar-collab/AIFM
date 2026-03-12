"""
CAF/WAF Observability Validation Policies
Based on Azure Well-Architected Framework and Cloud Adoption Framework

Reference:
- Azure Well-Architected Framework: https://learn.microsoft.com/azure/well-architected/
- Cloud Adoption Framework: https://learn.microsoft.com/azure/cloud-adoption-framework/
"""

# Retention policies by environment (days)
# Based on Azure WAF best practices for Log Analytics
RETENTION_POLICIES = {
    "production": 90,    # Production: 90 days minimum (compliance & audit requirements)
    "staging": 60,       # Staging: 60 days (testing & pre-prod validation)
    "development": 30,   # Development: 30 days (cost optimization)
}

# Required log categories per resource type
# Based on Azure Monitor diagnostic settings best practices
REQUIRED_LOG_CATEGORIES = {
    "Microsoft.Compute/virtualMachines": ["Administrative", "Security"],
    "Microsoft.Network/networkSecurityGroups": ["NetworkSecurityGroupEvent"],
    "Microsoft.Web/sites": ["AppServiceHTTPLogs", "AppServiceAppLogs"],
    "Microsoft.Sql/servers": ["SQLSecurityAuditEvents", "Errors"],
    "Microsoft.Sql/servers/databases": ["SQLSecurityAuditEvents", "Errors"],
    "Microsoft.KeyVault/vaults": ["AuditEvent"],
}

# Resource types requiring alerts (critical resources)
# Based on Azure WAF reliability pillar
CRITICAL_RESOURCE_TYPES = [
    "Microsoft.Compute/virtualMachines",
    "Microsoft.Sql/servers",
    "Microsoft.Sql/servers/databases",
    "Microsoft.Web/sites",
]

# Resource types requiring Application Insights
APP_INSIGHTS_REQUIRED = [
    "Microsoft.Web/sites",
]
