import os

import pytest

from engines import parse_each_query_once, use_parse_store

parse_each_query_once()


@pytest.hookimpl(tryfirst=True)
def pytest_collection_modifyitems(config, items):
    """Puts each case that names no xdist_group with the rest of its module, so what a module builds and caches is
    built on one worker, once. The cases of a test of random records, one for each `seed`, share nothing and are slow, so
    they are spread over the workers; one in five of them runs, and all of them where ALL_SEEDS is set, as the nightly
    run sets it."""
    every = 1 if os.environ.get("ALL_SEEDS") else 5
    left_out = [item for item in items if seed_of(item) is not None and seed_of(item) % every]
    if left_out:
        config.hook.pytest_deselected(items=left_out)
        items[:] = [item for item in items if seed_of(item) is None or seed_of(item) % every == 0]
    for item in items:
        if item.get_closest_marker("xdist_group") is None:
            seed = seed_of(item)
            part = "" if seed is None else f"-random-{item.originalname}-{seed}"
            item.add_marker(pytest.mark.xdist_group(item.module.__name__ + part))


def seed_of(item):
    """The number a case makes its random records from, or None for any other case."""
    return getattr(item, "callspec", None) and item.callspec.params.get("seed")


@pytest.hookimpl(trylast=True)
def pytest_configure(config):
    """Keeps the parses of the queries under this checkout's pytest cache, where a run finds those an earlier run made."""
    if getattr(config, "cache", None) is not None:
        use_parse_store(config.cache.mkdir("sparql_parses"))


def pytest_collection_finish(session):
    """Every worker collects every case, so each takes its share of the parses the test_queries cases read before any
    case runs, and the parsing is spread over the workers instead of done by the one that draws the first case."""
    if not session.config.option.collectonly and any(item.module.__name__ == "test_queries" for item in session.items):
        import test_queries

        test_queries.parse_every_query()
