import os

import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "taskmanager.settings")
django.setup()

from django.contrib.auth import get_user_model

User = get_user_model()

# (username, email, құпиясөз, әкімші ме). Бұл тек тест және демонстрация аккаунттары.
ACCOUNTS = [
    ("admin1", "admin1@example.com", "Admin12345!", True),
    ("owner1", "owner1@example.com", "Owner12345!", False),
    ("other2", "other2@example.com", "Other12345!", False),
    ("sender1", "sender1@example.com", "Sender12345!", False),
]

for username, email, password, is_admin in ACCOUNTS:
    if User.objects.filter(username=username).exists():
        print(f"Бар: {username}")
        continue
    if is_admin:
        User.objects.create_superuser(username, email, password)
    else:
        User.objects.create_user(username, email, password)
    print(f"Жасалды: {username}")