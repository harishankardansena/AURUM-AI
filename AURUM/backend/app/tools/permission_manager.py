ALLOWED_PERMISSIONS = {"read", "calculate", "execute", "network"}


def is_permitted(permission: str) -> bool:
    return permission in ALLOWED_PERMISSIONS
