from backend.app.modules import (
    processes,
    network,
    accounts,
    files,
    logs,
    persistence,
    services,
    schedule,
    memory,
)

ALL_MODULES = [
    ("processes", processes),
    ("network", network),
    ("accounts", accounts),
    ("files", files),
    ("logs", logs),
    ("persistence", persistence),
    ("services", services),
    ("schedule", schedule),
    ("memory", memory),
]
