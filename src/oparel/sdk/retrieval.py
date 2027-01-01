"""The same retrieval selection used by CLI and GUI."""

from oparel.retrieval.catalog import list_models
from oparel.retrieval.contracts import ModelCatalog
from oparel.retrieval.settings import RetrievalSettings, load_settings, save_settings
from oparel.runtime import OparelRuntime


class RetrievalAPI:
    """Select the embedding and reranker models used by search and indexes."""

    def __init__(self, runtime: OparelRuntime) -> None:
        self.runtime = runtime

    def settings(self) -> RetrievalSettings:
        return load_settings(self.runtime)

    def configure(self, settings: RetrievalSettings) -> RetrievalSettings:
        save_settings(self.runtime, settings)
        return settings

    def models(self, *, provider: str = "local", task: str = "embedding") -> ModelCatalog:
        return list_models(provider=provider, task=task)
