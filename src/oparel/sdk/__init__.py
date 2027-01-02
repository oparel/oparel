"""Small embedded Python surface over Oparel application use cases."""

from oparel.context.caching import ContextCacheParts
from oparel.context.grounding import GroundingAsset, GroundingBundle, LineageTarget, SourceTarget
from oparel.context.guidance import (
    ContextBrief,
    ContextContinuity,
    ContextDelta,
    ContextGap,
    ContextGapChange,
)
from oparel.discovery.coverage import (
    QueryCoverageExecutor,
    QueryCoverageModel,
    QueryLinkedComponent,
    QueryLinkedEntityCoverage,
)
from oparel.discovery.identity import (
    EntityAliasGroup,
    EntityGroupReflection,
    IdentityInspection,
    IdentityInventoryManifest,
    IdentityInventoryPage,
)
from oparel.discovery.logical_program import LogicalJoinProgram
from oparel.discovery.programs import (
    DiscoveryProgram,
    DiscoverySelfMatch,
    DiscoveryTransform,
    ReferenceMappingManifest,
    ReferenceMappingProgram,
)
from oparel.discovery.runs import (
    DiscoveryCandidate,
    DiscoveryExecution,
    DiscoveryMetrics,
    DiscoveryObservation,
    DiscoveryRun,
)
from oparel.entity_resolution.candidates import (
    EntityAliasMatch,
    EntityResolutionCandidate,
    EntityResolutionMatch,
)
from oparel.entity_resolution.evidence import (
    EntityResolutionEvidence,
    EntityResolutionProvenance,
    EntityResolutionQuality,
    EntityResolutionRule,
    SelfEntityMatch,
)
from oparel.expansion.contracts import ContextExpansion, ExpansionInput, ExpansionTarget
from oparel.graph.revision import physical_graph_revision, technical_graph_fingerprint
from oparel.graph.selective import GraphHeader, GraphObjectPage, GraphSlice
from oparel.hub.contracts import HubEntryPoint, HubExtension, HubInstallResult, HubSuggestion
from oparel.knowledge.contracts import KnowledgeContext, KnowledgeDocument, KnowledgeReference
from oparel.lineage.runtime_logical import RuntimeLogicalArtifactReference, RuntimeLogicalOperation
from oparel.logical_joins.contracts import LogicalJoin
from oparel.object_bindings.application import ObjectBindingResolution
from oparel.object_bindings.contracts import ObjectValueBinding
from oparel.object_families.application import FamilyMember, FamilyMemberPage
from oparel.object_families.contracts import (
    FamilyAttribute,
    FamilyField,
    FamilyReview,
    ObjectFamily,
)
from oparel.reference_mapping.contracts import (
    ReferenceMappingCandidate,
    ReferenceMappingEvidence,
    ReferenceMappingMatch,
    ReferenceMappingProvenance,
    ReferenceMappingReview,
)
from oparel.retrieval.settings import ModelChoice, RetrievalSettings
from oparel.runtime import OparelRuntime
from oparel.sdk.client import Oparel
from oparel.sdk.setup import (
    create_demo,
    install_agent_skill,
    open_demo,
    scaffold_connector,
    scaffold_provider,
)
from oparel.search import SearchFilters
from oparel.semantic_concepts.contracts import (
    ConceptBinding,
    SemanticConcept,
    SemanticConceptDocument,
)
from oparel.sources.application import SourceCheck
from oparel.sources.contracts import SourceProfile
from oparel.topology.contracts import (
    DerivationEvidence,
    DerivedRelation,
    DerivedRelationReview,
    EndpointRef,
    ExecutorProvenance,
    ExplodeStep,
    ExtractStep,
    Grain,
    LogicalTopologyDocument,
    OutputField,
    StepOutput,
)
from oparel.topology.endpoint_contracts import LogicalEndpoint, ResolvedLogicalEndpoint
from oparel.workspaces.scope import ScopeSelection as WorkspaceScope

__all__ = [
    "ConceptBinding",
    "ContextBrief",
    "ContextCacheParts",
    "ContextContinuity",
    "ContextDelta",
    "ContextExpansion",
    "ContextGap",
    "ContextGapChange",
    "DerivationEvidence",
    "DerivedRelation",
    "DerivedRelationReview",
    "DiscoveryCandidate",
    "DiscoveryExecution",
    "DiscoveryMetrics",
    "DiscoveryObservation",
    "DiscoveryProgram",
    "DiscoveryRun",
    "DiscoverySelfMatch",
    "DiscoveryTransform",
    "EndpointRef",
    "EntityAliasGroup",
    "EntityAliasMatch",
    "EntityGroupReflection",
    "EntityResolutionCandidate",
    "EntityResolutionEvidence",
    "EntityResolutionMatch",
    "EntityResolutionProvenance",
    "EntityResolutionQuality",
    "EntityResolutionRule",
    "ExecutorProvenance",
    "ExpansionInput",
    "ExpansionTarget",
    "ExplodeStep",
    "ExtractStep",
    "FamilyAttribute",
    "FamilyField",
    "FamilyMember",
    "FamilyMemberPage",
    "FamilyReview",
    "Grain",
    "GraphHeader",
    "GraphObjectPage",
    "GraphSlice",
    "GroundingAsset",
    "GroundingBundle",
    "HubEntryPoint",
    "HubExtension",
    "HubInstallResult",
    "HubSuggestion",
    "IdentityInspection",
    "IdentityInventoryManifest",
    "IdentityInventoryPage",
    "KnowledgeContext",
    "KnowledgeDocument",
    "KnowledgeReference",
    "LineageTarget",
    "LogicalEndpoint",
    "LogicalJoin",
    "LogicalJoinProgram",
    "LogicalTopologyDocument",
    "ModelChoice",
    "ObjectBindingResolution",
    "ObjectFamily",
    "ObjectValueBinding",
    "Oparel",
    "OparelRuntime",
    "OutputField",
    "QueryCoverageExecutor",
    "QueryCoverageModel",
    "QueryLinkedComponent",
    "QueryLinkedEntityCoverage",
    "ReferenceMappingCandidate",
    "ReferenceMappingEvidence",
    "ReferenceMappingManifest",
    "ReferenceMappingMatch",
    "ReferenceMappingProgram",
    "ReferenceMappingProvenance",
    "ReferenceMappingReview",
    "ResolvedLogicalEndpoint",
    "RetrievalSettings",
    "RuntimeLogicalArtifactReference",
    "RuntimeLogicalOperation",
    "SearchFilters",
    "SelfEntityMatch",
    "SemanticConcept",
    "SemanticConceptDocument",
    "SourceCheck",
    "SourceProfile",
    "SourceTarget",
    "StepOutput",
    "WorkspaceScope",
    "create_demo",
    "install_agent_skill",
    "open_demo",
    "physical_graph_revision",
    "scaffold_connector",
    "scaffold_provider",
    "technical_graph_fingerprint",
]
