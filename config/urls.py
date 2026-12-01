from django.contrib import admin
from django.http import FileResponse
from django.urls import path, include
from pathlib import Path


def home(request):
    return FileResponse((Path(__file__).resolve().parent.parent / "frontend" / "index.html").open("rb"))


urlpatterns = [path("", home, name="home"), path("admin/", admin.site.urls), path("api/", include("shop.urls"))]
