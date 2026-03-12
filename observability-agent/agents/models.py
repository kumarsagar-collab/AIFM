"""
Pydantic models for Observability Agent input/output
"""

from typing import List, Dict, Any, Optional, Union
from pydantic import BaseModel, Field


class DiagnosticSetting(BaseModel):
    """Diagnostic setting configuration - flexible to handle various formats"""
    name: str
    logs: List[Dict[str, Any]] = Field(default_factory=list)
    metrics: List[Dict[str, Any]] = Field(default_factory=list)
    workspaceId: Optional[str] = Field(default=None, alias="workspaceId")
    
    class Config:
        populate_by_name = True


class ApplicationInsights(BaseModel):
    """Application Insights configuration - flexible to handle various formats"""
    # Support both formats from test data
    id: Optional[str] = None
    app_insights_id: Optional[str] = None
    name: Optional[str] = None
    app_insights_name: Optional[str] = None
    instrumentation_key: Optional[str] = None
    
    class Config:
        populate_by_name = True


class AlertRule(BaseModel):
    """Alert rule configuration - flexible to handle various formats"""
    name: str
    description: Optional[str] = None
    severity: Union[int, str]  # Can be int (0-4) or string ("Warning", "Error")
    enabled: bool
    condition: Optional[str] = None
    metric_name: Optional[str] = None
    actionGroups: Optional[List[str]] = Field(default_factory=list)
    
    class Config:
        populate_by_name = True


class ObservabilityConfiguration(BaseModel):
    """Observability configuration populated by Discovery Agent"""
    diagnostic_settings: List[DiagnosticSetting] = Field(default_factory=list)
    log_analytics_workspaces: List[str] = Field(default_factory=list)  # Changed to List[str]
    application_insights: Optional[Union[ApplicationInsights, Dict[str, Any]]] = None
    alert_rules: List[AlertRule] = Field(default_factory=list)
    metrics_enabled: bool = False
    logs_enabled: bool = False
    retention_days: Optional[int] = 0  # Allow None


class DiscoveredResource(BaseModel):
    """Resource from Discovery Agent"""
    resource_id: str
    resource_name: str
    resource_type: str
    location: str
    subscription_id: str
    resource_group: str
    tags: Dict[str, str] = Field(default_factory=dict)
    properties: Optional[Dict[str, Any]] = Field(default_factory=dict)
    observability_config: ObservabilityConfiguration = Field(default_factory=ObservabilityConfiguration)
    arm_template: Optional[Any] = None
    dependencies: Optional[List[str]] = Field(default_factory=list)
    
    class Config:
        populate_by_name = True


class DiscoveryInventory(BaseModel):
    """Input from Discovery Agent"""
    discovery_id: str
    discovery_timestamp: str  # Changed from timestamp
    tenant_id: Optional[str] = None
    subscriptions: Optional[List[Dict[str, Any]]] = Field(default_factory=list)
    resources: List[DiscoveredResource]
    discovery_method: Optional[str] = None
    
    class Config:
        populate_by_name = True


class Finding(BaseModel):
    """Validation finding"""
    severity: str  # "critical", "high", "medium", "low", "info"
    category: str  # "diagnostic_settings", "alert_coverage", "log_analytics", "app_insights"
    resource_id: str
    resource_name: str
    resource_type: str
    issue: str
    recommendation: str


class ObservabilityAssessment(BaseModel):
    """Output assessment report"""
    discovery_id: str
    assessment_timestamp: str
    total_resources: int
    compliant_resources: int
    compliance_percentage: float
    findings: List[Finding]
    summary: Dict[str, int]  # Count by severity
    ai_analysis: Optional[str] = None  # Agent's comprehensive analysis
