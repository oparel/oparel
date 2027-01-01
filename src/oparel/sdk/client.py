"""The ``Oparel`` client: one object per state directory, one facade per domain."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

from oparel.retrieval.settings import RetrievalSettings
from oparel.runtime import OparelRuntime
from oparel.sdk.annotation import AnnotationAPI
from oparel.sdk.connectors import ConnectorAPI
from oparel.sdk.context import ContextAPI
from oparel.sdk.discovery import DiscoveryAPI, EntityResolutionAPI, ReferenceMappingAPI
from oparel.sdk.families import BindingsAPI, FamiliesAPI
from oparel.sdk.focus import FocusAPI
from oparel.sdk.graph import GraphAPI
from oparel.sdk.grounding import GroundingAPI
from oparel.sdk.hub import HubAPI
from oparel.sdk.index import IndexAPI, ModelAPI
from oparel.sdk.knowledge import KnowledgeAPI
from oparel.sdk.lineage import LineageAPI
from oparel.sdk.logical import ConceptsAPI, LogicalJoinsAPI, TopologyAPI
from oparel.sdk.metrics import MetricsAPI
from oparel.sdk.observe import ObserveAPI
from oparel.sdk.providers import ProviderAPI
from oparel.sdk.relationship import RelationshipAPI
from oparel.sdk.retrieval import RetrievalAPI
from oparel.sdk.search import SearchAPI
from oparel.sdk.semantic import SemanticAPI
from oparel.sdk.sources import SourceAPI
from oparel.sdk.sync import SyncAPI
from oparel.sdk.view import UIAPI, ViewAPI
from oparel.sdk.workspace import WorkspaceAPI


class Oparel:
    """One embedded Oparel client bound to an explicit local state directory."""

    __slots__ = (
        "annotation",
        "bindings",
        "concepts",
        "connector",
        "context",
        "discovery",
        "entity_resolution",
        "families",
        "focus",
        "graph",
        "grounding",
        "hub",
        "index",
        "knowledge",
        "lineage",
        "logical_joins",
        "metrics",
        "model",
        "observe",
        "provider",
        "reference_mapping",
        "relationship",
        "retrieval",
        "runtime",
        "search",
        "semantic",
        "source",
        "sync",
        "topology",
        "ui",
        "view",
        "workspace",
    )

    def __init__(self, root: str | Path, *, retrieval: RetrievalSettings | None = None) -> None:
        self.runtime = OparelRuntime.local(root)
        if retrieval is not None:
            self.runtime = replace(self.runtime, retrieval_settings=retrieval)
        self.graph = GraphAPI(self.runtime)
        self.workspace = WorkspaceAPI(self.runtime)
        self.search = SearchAPI(self.runtime)
        self.source = SourceAPI(self.runtime)
        self.semantic = SemanticAPI(self.runtime)
        self.context = ContextAPI(self.runtime)
        self.concepts = ConceptsAPI(self.runtime)
        self.connector = ConnectorAPI()
        self.hub = HubAPI()
        self.discovery = DiscoveryAPI(self.runtime)
        self.entity_resolution = EntityResolutionAPI(self.runtime)
        self.reference_mapping = ReferenceMappingAPI(self.runtime)
        self.sync = SyncAPI(self.runtime)
        self.topology = TopologyAPI(self.runtime)
        self.families = FamiliesAPI(self.runtime)
        self.grounding = GroundingAPI(self.runtime)
        self.lineage = LineageAPI(self.runtime)
        self.logical_joins = LogicalJoinsAPI(self.runtime)
        self.metrics = MetricsAPI(self.runtime)
        self.observe = ObserveAPI(self.runtime)
        self.focus = FocusAPI(self.runtime)
        self.annotation = AnnotationAPI(self.runtime)
        self.bindings = BindingsAPI(self.runtime)
        self.relationship = RelationshipAPI(self.runtime)
        self.model = ModelAPI(self.runtime)
        self.provider = ProviderAPI()
        self.index = IndexAPI(self.runtime)
        self.retrieval = RetrievalAPI(self.runtime)
        self.knowledge = KnowledgeAPI(self.runtime)
        self.view = ViewAPI(self.runtime)
        self.ui = UIAPI(self.runtime)

    @property
    def root(self) -> Path:
        return self.runtime.root
