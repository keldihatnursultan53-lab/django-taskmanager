from django.conf import settings
from django.contrib.auth.models import Group
from django.db.models.signals import post_save
from django.dispatch import receiver


@receiver(post_save, sender=settings.AUTH_USER_MODEL)
def add_default_role(sender, instance, created, **kwargs):
    """Жаңа пайдаланушыға рөл береді: суперпайдаланушыға admin, қалғанына user."""
    if created:
        name = "admin" if instance.is_superuser else "user"
        group, _ = Group.objects.get_or_create(name=name)
        instance.groups.add(group)
