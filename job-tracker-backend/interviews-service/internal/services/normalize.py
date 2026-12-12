def to_lowercase(data: str) -> str:
    """Normalise a lookup name (company, role, focus area) before storing it.

    Create and update both use this, so the same name always maps to the same
    lookup row.
    """
    return data.strip().lower()
