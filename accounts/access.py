SUPERIOR_USERNAME="Ashwathama"


def is_superior(user):
    return bool(
        user
        and getattr(user,"is_authenticated",False)
        and getattr(user,"is_active",False)
        and getattr(user,"is_superuser",False)
        and user.get_username()==SUPERIOR_USERNAME
    )
