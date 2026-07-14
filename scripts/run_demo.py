"""Run the deterministic NewsAlpha demo pipeline."""

from __future__ import annotations

import json

from app.services.pipeline import NewsAlphaPipeline


def main() -> None:
    state = NewsAlphaPipeline().run_demo_ingestion()
    print(
        json.dumps(
            {
                "items": len(state.items),
                "events": len(state.events),
                "recommendations": [rec.model_dump(mode="json") for rec in state.recommendations],
                "demo_notice": "Synthetic data only; not real performance or live advice.",
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
