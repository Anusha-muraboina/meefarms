from django.contrib import admin

# Register your models here.

from .models import Blog,PageSEO
admin.site.register(Blog)
admin.site.register(PageSEO )