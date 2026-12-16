from .founder import is_founder


def founder(request):
    """Shablonlarda {{ is_founder }}: menyuda "Platforma" havolasi uchun."""
    user = getattr(request, 'user', None)
    return {'is_founder': bool(user and is_founder(user))}
