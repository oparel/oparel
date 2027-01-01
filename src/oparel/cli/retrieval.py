"""Thin CLI over shared retrieval configuration and model discovery."""

from __future__ import annotations

import argparse
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from oparel.cli._args import add_format_argument
from oparel.cli._output import print_json
from oparel.retrieval.application import embedding_model_status_use_case
from oparel.retrieval.catalog import list_models
from oparel.retrieval.contracts import RetrievalFailure
from oparel.retrieval.local import DEFAULT_MODEL_NAME
from oparel.retrieval.settings import ModelChoice, RetrievalSettings, load_settings, save_settings
from oparel.runtime import resolve_runtime


def register(commands: argparse._SubParsersAction) -> None:
    parser = commands.add_parser(
        "retrieval", help="Select independent embedding and reranker models."
    )
    subcommands = parser.add_subparsers(dest="retrieval_command", required=True)
    status = subcommands.add_parser("settings", help="Show credential-free retrieval settings.")
    configure = subcommands.add_parser(
        "configure", help="Save model selection; does not download or index."
    )
    for task in ("embedding", "reranker"):
        configure.add_argument(
            f"--{task}-provider",
            help="local or a configured HTTP profile; none disables reranking.",
        )
        configure.add_argument(f"--{task}-model", help=f"Model ID for {task}.")
        configure.add_argument(f"--{task}-model-path", help="Explicit local GGUF path.")
    configure.add_argument("--rerank-depth", type=int, help="Maximum candidates to rerank (1–100).")
    models = subcommands.add_parser(
        "models", help="List supported local models or fetch a provider catalog."
    )
    models.add_argument("--provider", default="local")
    models.add_argument("--task", choices=("embedding", "reranker"), default="embedding",
                        help="Requested retrieval model capability.")
    for subcommand in (status, configure, models):
        add_format_argument(subcommand)


def dispatch(args: argparse.Namespace) -> int | None:
    if args.command != "retrieval":
        return None
    command = args.retrieval_command
    if command == "models":
        result: Mapping[str, Any] = list_models(provider=args.provider, task=args.task)
    elif command == "settings":
        result = load_settings(None).to_dict()
    else:
        current = load_settings(None)
        embedding = _model_choice(args, "embedding", current.embedding)
        if embedding is None:
            raise RetrievalFailure("invalid_retrieval_settings", "Only a reranker can be disabled.")
        reranker = _model_choice(args, "reranker", current.reranker)
        settings = RetrievalSettings(
            embedding,
            reranker,
            args.rerank_depth if args.rerank_depth is not None else current.rerank_depth,
        )
        result = save_settings(None, settings)
    if args.format == "json":
        print_json(result)
    elif command == "models":
        print(f"{result['task'].capitalize()} models ({result['provider']}):")
        for model in result["models"]:
            status = (
                "installed" if model.get("installed")
                else "download available" if model.get("downloadable") else "provider model"
            )
            print(f"  {model['id']} ({status})")
        if not result["models"]:
            print("  No models available.")
    else:
        for task in ("embedding", "reranker"):
            choice = result[task]
            label = f"{choice['provider']} / {choice['model']}" if choice else "off"
            print(f"{task.capitalize()}: {label}")
            if choice and choice["model_path"]:
                print(f"  GGUF: {choice['model_path']}")
            if command == "settings" and task == "embedding" and choice["provider"] == "local":
                runtime = resolve_runtime(None)
                try:
                    status_info = embedding_model_status_use_case(runtime=runtime)
                except RetrievalFailure as exc:
                    if exc.code != "missing_local_rag_dependency":
                        raise
                    print(f"  Verification unavailable: {exc}")
                else:
                    if not choice["model_path"]:
                        print(f"  GGUF: {status_info['path']}")
                    if status_info["exists"]:
                        print(f"  SHA-256: {runtime.model_sha256(Path(status_info['path']))}")
                    if status_info["sha256_valid"]:
                        print(f"  Verified model: {status_info['model']}")
                    else:
                        print("  Model missing or checksum mismatch.")
        print(f"Rerank candidates: {result['rerank_depth']}")
    return 0


def _model_choice(
    args: argparse.Namespace, task: str, previous: ModelChoice | None
) -> ModelChoice | None:
    """The model ``task`` should use after this command; ``None`` disables it."""
    provider = getattr(args, f"{task}_provider") or (previous.provider if previous else "none")
    model = getattr(args, f"{task}_model")
    path = getattr(args, f"{task}_model_path")
    if provider == "none":
        if model is not None or path is not None:
            raise RetrievalFailure("invalid_retrieval_settings", "Only a reranker can be disabled.")
        return None
    same_provider = previous is not None and previous.provider == provider
    if model is None:
        if previous is not None and same_provider:
            model = previous.model
            if path is None:
                path = previous.model_path
        elif provider == "local":
            model = DEFAULT_MODEL_NAME if task == "embedding" else "qwen3-reranker-0.6b-q4-k-m"
        else:
            raise RetrievalFailure(
                "invalid_retrieval_settings", "Select a model when changing HTTP providers."
            )
    return ModelChoice(provider, model, path)
