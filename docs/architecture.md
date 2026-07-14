# NewsAlpha Architecture

## Default deterministic path

```text
Demo collectors -> validated CollectedItem -> bounded deduplication
                                                |
                                                v
                                security-master entity linking
                                                |
                         +----------------------+------------------+
                         |                                         |
                  lexicon sentiment                    event/fact extraction
                         |                                         |
                         +----------- ExtractedEvent --------------+
                                                |
                                      textual signal score
                                                |
Demo market provider -> deterministic candles -> MarketSnapshot
                                                |
                                      market confirmation
                                                |
                            text + event + market hard gates
                                                |
                                       Recommendation
                                                |
                          in-memory repository + PipelineState
                                                |
                                            FastAPI
                                           /       \
                                  Streamlit       paper broker
```

Each FastAPI application owns its pipeline, market provider, risk manager, and
paper broker through `app.state`. Two application instances therefore do not
share mutable portfolios. Pipeline runs are serialized, return defensive state
copies, rebuild batch-local deduplication state, and upsert stable signal IDs.

## Paper-order path

```text
OrderRequest validation
        -> active security lookup
        -> deterministic mark and estimated fill
        -> atomic portfolio/sector/daily-loss risk validation
        -> cash/position/limit checks
        -> fill + position + realized P&L update
```

Paper orders remain manual. Recommendations never place orders automatically.

## Persistence

`Repository` defines article, event, and recommendation operations.
`InMemoryRepository` is the demo default. `SqlAlchemyRepository` implements
PostgreSQL upserts using transactional `session_scope()` contexts. Alembic has an
additive three-revision chain. The API does not silently switch to PostgreSQL;
non-demo composition must inject it explicitly.

## Production boundary

Non-demo mode requires explicit collector, market-data, security-master, and
repository adapters. The repository deliberately contains no credentialed live
provider and no live broker. The optional FinBERT adapter is not automatically
selected, numerical surprise has no expectation provider, and the synthetic ML
training endpoint is not part of recommendation inference.
