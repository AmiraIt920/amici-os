"""
Добавка к Django-проекту Amici: хранение профиля системы (тема, обои, быстрый доступ...).
Тогда Amici OS синхронизирует настройки через уже существующую авторизацию по токену.

1) В models.py (например, приложение users):

    import json
    from django.conf import settings
    from django.db import models

    class OSProfile(models.Model):
        user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='os_profile')
        data = models.JSONField(default=dict)
        updated_at = models.DateTimeField(auto_now=True)

2) В api/views.py:

    import json
    from rest_framework.views import APIView
    from rest_framework.response import Response
    from rest_framework.permissions import IsAuthenticated

    class OSProfileView(APIView):
        permission_classes = [IsAuthenticated]

        def get(self, request):
            p = OSProfile.objects.filter(user=request.user).first()
            return Response({'data': p.data if p else {}, 'updated_at': p.updated_at if p else None})

        def put(self, request):
            data = request.data.get('data')
            if not isinstance(data, dict) or len(json.dumps(data)) > 20000:
                return Response({'detail': 'неверные данные'}, status=400)
            p, _ = OSProfile.objects.update_or_create(user=request.user, defaults={'data': data})
            return Response({'ok': True, 'updated_at': p.updated_at})

3) В api/urls.py добавь:

    path('users/me/os-profile/', views.OSProfileView.as_view(), name='os_profile'),

4) Выполни: python manage.py makemigrations && python manage.py migrate
"""
