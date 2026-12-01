from rest_framework.permissions import BasePermission


class HasRole(BasePermission):
    allowed_roles = ()

    def has_permission(self, request, view):
        user = request.user
        return bool(user and user.is_authenticated and user.role in self.allowed_roles)


class IsAdmin(HasRole):
    allowed_roles = ("admin",)


class CanOperateStock(HasRole):          # load / unload
    allowed_roles = ("technician", "admin")


class CanViewDashboard(HasRole):
    allowed_roles = ("auditor", "admin")