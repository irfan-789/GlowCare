from django.contrib import admin
from . import models
for m in (models.Product, models.Order, models.Review, models.Campaign, models.SkinProfile):
    admin.site.register(m)
