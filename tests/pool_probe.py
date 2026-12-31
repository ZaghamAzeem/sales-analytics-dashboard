"""Exercise real pool bounds and transactions in a disposable API container."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack

from fastapi import HTTPException

from api.database import engine
from api.settings import SettingsInput, load_settings, recent_history, save_settings

with ExitStack() as stack:
    connections = [stack.enter_context(engine.connect()) for _ in range(5)]
    try:
        load_settings()
    except HTTPException as exc:
        assert exc.status_code == 503
    else:
        raise AssertionError("Pool exceeded its bound")
assert engine.pool.checkedout() == 0

profile = SettingsInput(company_name="Concurrent training", currency="USD")
before = recent_history(50)
with ThreadPoolExecutor(max_workers=2) as executor:
    results = list(executor.map(lambda _: save_settings(profile, create_only=True), range(2)))
    assert sum(row is not None for row in results) == (0 if before else 1)
    updates = list(executor.map(lambda _: save_settings(profile), range(2)))
history = recent_history(50)
assert len(history) == len(before) + (2 if before else 3)
assert sorted(row.saved_at for row in history[:2]) == sorted(row.updated_at for row in updates)
assert history[0].saved_at == load_settings().updated_at
assert engine.pool.checkedout() == 0
print("Pool bounds, release and concurrent saves verified")
