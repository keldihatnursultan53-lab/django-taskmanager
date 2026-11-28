from rest_framework.permissions import SAFE_METHODS, BasePermission

from .models import Trip


def is_admin(user):
    """Әкімші: суперпайдаланушы немесе 'admin' тобындағы адам."""
    return bool(
        user
        and user.is_authenticated
        and (user.is_superuser or user.groups.filter(name="admin").exists())
    )


class IsAdminRole(BasePermission):
    """Тек әкімшіге рұқсат."""

    message = "Бұл әрекетті тек әкімші жасай алады."

    def has_permission(self, request, view):
        return is_admin(request.user)


class IsOwnerOrAdmin(BasePermission):
    """Жазбаны тек иесі немесе әкімші өзгерте/өшіре алады, көруге бәріне болады."""

    message = "Бұл жазбаны тек иесі немесе әкімші өзгерте алады."

    def has_object_permission(self, request, view, obj):
        if request.method in SAFE_METHODS:
            return True
        if is_admin(request.user):
            return True
        # view ішіндегі owner_field иесін көрсетеді: "sender" немесе "courier"
        owner_field = getattr(view, "owner_field", "owner")
        return getattr(obj, owner_field + "_id") == request.user.id


class ParcelOpenOrAdmin(BasePermission):
    """Жолдаманы өзгертуге/өшіруге тек open күйінде болады, әкімшіге әрқашан болады."""

    message = "Жолдама тек open күйінде өзгертіледі немесе өшіріледі."

    def has_object_permission(self, request, view, obj):
        if request.method in SAFE_METHODS:
            return True
        if is_admin(request.user):
            return True
        return obj.status == "open"


class TripStopOwnerOrAdmin(BasePermission):
    """Сапарға аялдама қосуды тек сапар иесі немесе әкімші жасайды."""

    message = "Аялдама қосуды тек сапар иесі немесе әкімші жасай алады."

    def has_permission(self, request, view):
        if request.method in SAFE_METHODS:
            return True
        if is_admin(request.user):
            return True
        trip = Trip.objects.filter(pk=view.kwargs.get("pk")).first()
        if trip is None:
            return True  # сапар жоқ болса, view өзі 404 қайтарады
        return trip.courier_id == request.user.id