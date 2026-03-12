"""
Observability validation functions
Validates resources against CAF/WAF policies without making Azure API calls
"""

from typing import List
from .models import DiscoveredResource, Finding
from .policies import (
    RETENTION_POLICIES,
    REQUIRED_LOG_CATEGORIES,
    CRITICAL_RESOURCE_TYPES,
    APP_INSIGHTS_REQUIRED,
)


def validate_diagnostic_settings(resource: DiscoveredResource) -> List[Finding]:
    """
    Validate diagnostic settings against WAF/CAF best practices
    
    Checks:
    - Diagnostic settings exist
    - Required log categories are enabled
    - Retention meets environment requirements
    """
    findings = []
    obs_config = resource.observability_config
    
    # Check if diagnostic settings exist
    if not obs_config.diagnostic_settings:
        findings.append(Finding(
            severity="high",
            category="diagnostic_settings",
            resource_id=resource.resource_id,
            resource_name=resource.resource_name,
            resource_type=resource.resource_type,
            issue="No diagnostic settings configured",
            recommendation=f"Enable diagnostic settings to collect logs and metrics. "
                          f"Send data to a Log Analytics workspace for centralized monitoring."
        ))
        return findings
    
    # Validate required log categories
    if resource.resource_type in REQUIRED_LOG_CATEGORIES:
        required_categories = set(REQUIRED_LOG_CATEGORIES[resource.resource_type])
        
        # Get enabled log categories from first diagnostic setting
        diag_setting = obs_config.diagnostic_settings[0]
        enabled_logs = {
            log.get("category")
            for log in diag_setting.logs
            if log.get("enabled", False)
        }
        
        missing = required_categories - enabled_logs
        if missing:
            findings.append(Finding(
                severity="medium",
                category="diagnostic_settings",
                resource_id=resource.resource_id,
                resource_name=resource.resource_name,
                resource_type=resource.resource_type,
                issue=f"Missing required log categories: {', '.join(sorted(missing))}",
                recommendation=f"Enable the following log categories in diagnostic settings: {', '.join(sorted(missing))}"
            ))
    
    # Validate retention policy
    environment = resource.tags.get("environment", "development").lower()
    min_retention = RETENTION_POLICIES.get(environment, 30)
    actual_retention = obs_config.retention_days
    
    if actual_retention < min_retention:
        severity = "high" if environment == "production" else "medium"
        findings.append(Finding(
            severity=severity,
            category="diagnostic_settings",
            resource_id=resource.resource_id,
            resource_name=resource.resource_name,
            resource_type=resource.resource_type,
            issue=f"Insufficient retention: {actual_retention} days (minimum: {min_retention} for {environment})",
            recommendation=f"Increase log retention to at least {min_retention} days for {environment} environment "
                          f"to meet compliance and troubleshooting requirements."
        ))
    
    return findings


def validate_alert_coverage(resource: DiscoveredResource) -> List[Finding]:
    """
    Validate alert coverage for critical resources
    
    Checks:
    - Critical resource types have alerts configured
    """
    findings = []
    obs_config = resource.observability_config
    
    # Check if critical resources have alerts
    if resource.resource_type in CRITICAL_RESOURCE_TYPES:
        if not obs_config.alert_rules:
            findings.append(Finding(
                severity="high",
                category="alert_coverage",
                resource_id=resource.resource_id,
                resource_name=resource.resource_name,
                resource_type=resource.resource_type,
                issue="No alert rules configured for critical resource",
                recommendation=f"Configure alerts for key metrics (e.g., CPU, memory, availability, errors) "
                              f"to enable proactive monitoring and incident response."
            ))
    
    return findings


def validate_log_analytics(resource: DiscoveredResource) -> List[Finding]:
    """
    Validate Log Analytics workspace integration
    
    Checks:
    - Resources send logs to centralized Log Analytics workspace
    """
    findings = []
    obs_config = resource.observability_config
    
    # Check if logs are sent to Log Analytics
    if obs_config.diagnostic_settings and not obs_config.log_analytics_workspaces:
        findings.append(Finding(
            severity="medium",
            category="log_analytics",
            resource_id=resource.resource_id,
            resource_name=resource.resource_name,
            resource_type=resource.resource_type,
            issue="Diagnostic settings configured but not linked to Log Analytics workspace",
            recommendation="Configure diagnostic settings to send logs to a centralized Log Analytics workspace "
                          "for unified monitoring, querying, and analysis."
        ))
    
    return findings


def validate_application_insights(resource: DiscoveredResource) -> List[Finding]:
    """
    Validate Application Insights for App Services
    
    Checks:
    - App Services have Application Insights configured
    """
    findings = []
    obs_config = resource.observability_config
    
    if resource.resource_type in APP_INSIGHTS_REQUIRED:
        if obs_config.application_insights:
            # App Insights configured - informational finding
            findings.append(Finding(
                severity="info",
                category="app_insights",
                resource_id=resource.resource_id,
                resource_name=resource.resource_name,
                resource_type=resource.resource_type,
                issue="Application Insights configured",
                recommendation="Application Insights is properly configured for application performance monitoring."
            ))
        else:
            # Missing App Insights
            findings.append(Finding(
                severity="medium",
                category="app_insights",
                resource_id=resource.resource_id,
                resource_name=resource.resource_name,
                resource_type=resource.resource_type,
                issue="Application Insights not configured",
                recommendation="Enable Application Insights for application performance monitoring, "
                              "distributed tracing, and user analytics."
            ))
    
    return findings


def validate_resource(resource: DiscoveredResource) -> List[Finding]:
    """
    Validate a single resource against all CAF/WAF policies
    
    Returns:
        List of findings (empty if fully compliant)
    """
    findings = []
    
    # Run all validation checks
    findings.extend(validate_diagnostic_settings(resource))
    findings.extend(validate_alert_coverage(resource))
    findings.extend(validate_log_analytics(resource))
    findings.extend(validate_application_insights(resource))
    
    return findings
