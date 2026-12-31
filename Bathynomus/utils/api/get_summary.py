from Bathynomus.utils.enums.status_enum import TestRunStatus

# The statuses of a test case that nobody has to look at anymore
FINISHED_STATUSES = (
    TestRunStatus.PASSED,
    TestRunStatus.FAILED,
    TestRunStatus.BLOCKED,
    TestRunStatus.SKIPPED,
)


def get_percentage(part: int, total: int) -> float | None:
    """
    Get a percentage with one decimal, or None when there is nothing to take a percentage of

    It is rounded down, so 100% always means everything.
    """
    return part * 1000 // total / 10 if total else None


def get_summary(counts: dict[int, int]) -> dict:
    """
    Get the figures of a test run, from the number of test cases with each status

    - progress is how much of the test run is finished
    - pass_rate is how much of what is finished has passed
    """
    counts = {status.value: counts.get(status.value, 0) for status in TestRunStatus}
    total = sum(counts.values())
    finished = sum(counts[status] for status in FINISHED_STATUSES)

    return {
        "counts": counts,
        "total": total,
        "finished": finished,
        "progress": get_percentage(finished, total),
        "pass_rate": get_percentage(counts[TestRunStatus.PASSED], finished),
    }
