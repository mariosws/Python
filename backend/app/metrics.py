from prometheus_client import Counter
from prometheus_fastapi_instrumentator import Instrumentator

auth_login_attempts = Counter(
    "auth_login_attempts_total",
    "Total login attempts",
    ["outcome"],  # labels: success | failure
)

tasks_created = Counter(
    "tasks_created_total",
    "Total tasks created",
)

cache_operations = Counter(
    "cache_operations_total",
    "Cache hit/miss counts",
    ["operation", "outcome"],  # operation: get | set | delete; outcome: hit | miss | ok | error
)

instrumentator = Instrumentator(
    should_group_status_codes=True,
    should_ignore_untemplated=True,
    should_respect_env_var=False,
    should_instrument_requests_inprogress=True,
    excluded_handlers=["/health", "/metrics"],
    inprogress_name="http_requests_inprogress",
    inprogress_labels=True,
)
