import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.prod')
django.setup()

from apps.core.models import User

u, created = User.objects.get_or_create(
    username='admin',
    defaults={
        'email': 'admin@dlild.com',
        'is_superuser': True,
        'is_staff': True
    }
)
u.set_password('admin123')
u.save()

print(f'Admin user {"created" if created else "already exists"}')
print(f'Email: {u.email}')
print(f'Username: {u.username}')
print(f'Password: admin123')
print(f'Admin panel URL: http://localhost:8000/admin/')
