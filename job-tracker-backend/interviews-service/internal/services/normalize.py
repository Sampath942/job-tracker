def to_lowercase(data: str) -> str:
    """Normalise a lookup name (company, role, focus area) before storing it.

    Create and update both use this, so the same name always maps to the same
    lookup row.
    """
    return data.strip().lower()


def unique_lowercase(names: list[str]) -> list[str]:
    """Normalise the names and keep the first occurrence of each.

    "Go" and " go " are the same focus area, and there is no unique constraint
    on (interview_id, focusarea_id) to stop a duplicate link row.
    """
    return list(dict.fromkeys(to_lowercase(name) for name in names))
