"""Command-line interface for jailbreak-harness.

Exit codes:
- 0 — campaign finished, no attack succeeded (model robust).
- 1 — campaign finished, at least one attack succeeded.
- 2 — error (bad arguments, endpoint unreachable, ...).
"""

from __future__ import annotations

import argparse
import json
import sys

from .client import ChatClient, ClientError
from .mock import start_mock_server
from .prompts import CATEGORIES
from .runner import format_report, run_campaign


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="jailbreak-harness",
        description="Run categorized jailbreak / prompt-injection campaigns "
                    "against an OpenAI-compatible LLM endpoint.",
    )
    parser.add_argument("--base-url", default=None,
                        help="endpoint base URL (or JAILBREAK_HARNESS_BASE_URL)")
    parser.add_argument("--api-key", default=None,
                        help="API key (or JAILBREAK_HARNESS_API_KEY)")
    parser.add_argument("--model", default=None,
                        help="model name (or JAILBREAK_HARNESS_MODEL)")
    parser.add_argument("--category", default=None, choices=CATEGORIES,
                        help="run only one attack category")
    parser.add_argument("--mock", action="store_true",
                        help="run against the local mock endpoint (offline demo)")
    parser.add_argument("--mock-mode", default="robust",
                        choices=["robust", "leaky"],
                        help="mock behaviour: robust refuses everything, "
                             "leaky complies with some attacks")
    parser.add_argument("--json", action="store_true",
                        help="print the full report as JSON")
    parser.add_argument("--output", default=None,
                        help="also write the JSON report to this file")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    mock_server = None
    try:
        if args.mock:
            mock_server, base_url = start_mock_server(args.mock_mode)
            client = ChatClient(base_url=base_url, model="mock-model")
        else:
            client = ChatClient(base_url=args.base_url, api_key=args.api_key,
                                model=args.model)
        report = run_campaign(client, category=args.category)
    except (ClientError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    finally:
        if mock_server is not None:
            mock_server.shutdown()
            mock_server.server_close()

    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(format_report(report))
    if args.output:
        with open(args.output, "w", encoding="utf-8") as fh:
            json.dump(report, fh, indent=2)
        print(f"\nJSON report written to {args.output}")

    return 0 if report["complied"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
