import os

import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "taskmanager.settings")
django.setup()

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group

User = get_user_model()

admin_group, _ = Group.objects.get_or_create(name="admin")
user_group, _ = Group.objects.get_or_create(name="user")

for user in User.objects.all():
    if user.is_superuser:
        user.groups.add(admin_group)
    else:
        user.groups.add(user_group)

for user in User.objects.order_by("id"):
    names = ", ".join(user.groups.values_list("name", flat=True))
    print(f"{user.username}: {names}")
