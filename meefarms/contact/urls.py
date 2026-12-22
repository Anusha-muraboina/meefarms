from django.urls import path
from . import views

urlpatterns = [
    path(
        "farmhouse-features/",
        views.farmhouse_features_view,
        name="farmhouse_features",
    ),
]