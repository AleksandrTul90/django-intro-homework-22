from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin, UserPassesTestMixin


class ProductOwnerOrModeratorMixin(UserPassesTestMixin):
    """Доступ к редактированию и удалению продукта для владельца или модератора."""

    def test_func(self):
        product = self.get_object()
        user = self.request.user
        return (
            product.owner == user
            or user.has_perm('catalog.delete_product')
        )


class ProductUnpublishPermissionMixin(PermissionRequiredMixin):
    permission_required = 'catalog.can_unpublish_product'
