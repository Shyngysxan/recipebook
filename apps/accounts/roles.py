"""
Рөлдер (10–12 апта). Рөл = Django Group.

  Admin  – барлығын істей алады (superuser де Admin деп саналады)
  Editor – кез келген рецепт пен пікірді өзгерте/өшіре алады (модератор)
  User   – рецепт жасайды, тек өз рецептін өзгертеді/өшіреді (топсыз тіркелген қолданушы да осылай)
"""
ADMIN = "Admin"
EDITOR = "Editor"
USER = "User"
ALL_ROLES = [ADMIN, EDITOR, USER]


def _authenticated(user):
    return bool(user and user.is_authenticated)


def is_admin(user):
    return _authenticated(user) and (user.is_superuser or user.groups.filter(name=ADMIN).exists())


def is_editor(user):
    """Editor немесе Admin."""
    return _authenticated(user) and (is_admin(user) or user.groups.filter(name=EDITOR).exists())


def get_roles(user):
    if not _authenticated(user):
        return []
    roles = set(user.groups.filter(name__in=ALL_ROLES).values_list("name", flat=True))
    if user.is_superuser:
        roles.add(ADMIN)
    if not roles:
        roles.add(USER)
    return [r for r in ALL_ROLES if r in roles]
