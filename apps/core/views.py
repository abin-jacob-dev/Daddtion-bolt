from django.db import connection
from django.http import JsonResponse
from django.shortcuts import render


def health(request):
    try:
        connection.ensure_connection()
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            cursor.fetchone()
    except Exception:
        return JsonResponse(
            {"status": "error", "database": "unavailable"},
            status=503,
        )
    return JsonResponse({"status": "ok"})


def offline(request):
    return render(request, "offline.html")
