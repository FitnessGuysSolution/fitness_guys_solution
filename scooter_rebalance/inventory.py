"""Validate and apply a single scooter transfer stop."""


def apply_stop(
    stock: int, load: int, *, pickup: int, drop: int, capacity: int
) -> tuple[int, int]:
    """Return the new station stock and truck load after dropping then picking up."""
    for name, count in (("stock", stock), ("load", load), ("pickup", pickup), ("drop", drop)):
        if type(count) is not int or count < 0:
            raise ValueError(f"{name} must be a nonnegative integer")
    if type(capacity) is not int or capacity <= 0:
        raise ValueError("capacity must be a positive integer")
    if load > capacity:
        raise ValueError("Initial load exceeds truck capacity")
    if drop > load:
        raise ValueError("Drop exceeds truck load")
    if pickup > stock + drop:
        raise ValueError("Pickup exceeds station stock after drop")

    next_load = load - drop + pickup
    if next_load > capacity:
        raise ValueError("Pickup would exceed truck capacity")
    return stock + drop - pickup, next_load
