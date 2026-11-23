"""
12-апта: рөлге және иеленушіге негізделген ұқсатқылар (permissions).

IsAdminOrReadOnly           – оқуға бәрі; жазуға тек Admin                     (санаттар, асхана)
IsOwnerOrEditorOrReadOnly   – оқуға бәрі; жазуға – жазба иесі, Editor немесе Admin (рецепттер; object-level)
IsEditorOrReadOnly          – оқуға бәрі; жазуға тек Editor/Admin                (пікірлерді өзгерту/өшіру)

Кірмеген қолданушы -> 401, кірген бірақ құқығы жоқ -> 403.
"""
from rest_framework.permissions import SAFE_METHODS, BasePermission

from apps.accounts.roles import is_admin, is_editor


class IsAdminOrReadOnly(BasePermission):
    message = "Бұл әрекетті тек Admin рөлі орындай алады."

    def has_permission(self, request, view):
        return request.method in SAFE_METHODS or is_admin(request.user)


class IsEditorOrReadOnly(BasePermission):
    message = "Бұл әрекетті тек Editor немесе Admin рөлі орындай алады."

    def has_permission(self, request, view):
        return request.method in SAFE_METHODS or is_editor(request.user)


class IsOwnerOrEditorOrReadOnly(BasePermission):
    message = "Рецептті тек оның иесі, Editor немесе Admin өзгерте алады."

    def has_permission(self, request, view):
        return request.method in SAFE_METHODS or bool(request.user and request.user.is_authenticated)

    def has_object_permission(self, request, view, obj):
        if request.method in SAFE_METHODS:
            return True
        if is_editor(request.user):
            return True
        return obj.author_id is not None and obj.author_id == request.user.id
