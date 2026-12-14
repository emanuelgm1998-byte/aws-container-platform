"""Estimate steady-state reservations from validated service configuration."""


def summarize(services):
    levels = ("minimum", "desired", "maximum")
    totals = {level: {"tasks": 0, "cpu_units": 0, "memory_mib": 0} for level in levels}
    detail = {}
    for service in services:
        limits = service["scaling"] or {}
        detail[service["name"]] = row = {}
        for level in levels:
            tasks = limits.get(level, service["desired"])
            row[level] = {"tasks": tasks, "cpu_units": tasks * service["cpu"],
                          "memory_mib": tasks * service["memory"]}
            for key, value in row[level].items():
                totals[level][key] += value
    return {"basis": "configured_steady_state", "services": detail, "totals": totals}
