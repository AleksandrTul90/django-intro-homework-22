from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.contenttypes.models import ContentType
from django.core.management.base import BaseCommand
from django.contrib.auth.models import Group, Permission

from blog.models import Blog
from catalog.models import Product


class Command(BaseCommand):
    help = 'Создаёт группы «Модератор продуктов» и «Контент-менеджер» с необходимыми правами'

    def handle(self, *args, **options):
        product_content_type = ContentType.objects.get_for_model(Product)
        blog_content_type = ContentType.objects.get_for_model(Blog)

        unpublish_permission = Permission.objects.get(
            codename='can_unpublish_product',
            content_type=product_content_type,
        )
        delete_product_permission = Permission.objects.get(
            codename='delete_product',
            content_type=product_content_type,
        )

        moderator_group, created = Group.objects.get_or_create(
            name='Модератор продуктов',
        )
        moderator_group.permissions.set([unpublish_permission, delete_product_permission])

        add_blog_permission = Permission.objects.get(
            codename='add_blog',
            content_type=blog_content_type,
        )
        change_blog_permission = Permission.objects.get(
            codename='change_blog',
            content_type=blog_content_type,
        )
        delete_blog_permission = Permission.objects.get(
            codename='delete_blog',
            content_type=blog_content_type,
        )

        content_manager_group, created = Group.objects.get_or_create(
            name='Контент-менеджер',
        )
        content_manager_group.permissions.set([
            add_blog_permission,
            change_blog_permission,
            delete_blog_permission,
        ])

        self.stdout.write(
            self.style.SUCCESS(
                'Группы «Модератор продуктов» и «Контент-менеджер» успешно созданы.',
            ),
        )
