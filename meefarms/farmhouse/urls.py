from django.urls import path
from .views import home
from . import views

urlpatterns = [
    path("", views.home, name="home"),
    
    
    # path(
    #     "project-detail/",
    #     views.project_detail,
    #     name="project_detail"
    # ),
        # Farmhouse list
    path(
        "farmhouses/",
        views.farmhouse_list,
        name="farmhouse_list",
    ),

    # Farmhouse detail
    path(
        "farmhouse/<slug:slug>/",
        views.farmhouse_detail,
        name="farmhouse_detail",
    ),

    path("login/", views.login_view, name="login"),
    path("register/", views.register_view, name="register"),
    path("forgot-password/", views.forgot_password, name="forgot-password"),
    
    
    path("terms/", views.terms, name="terms"),
    path("privacy-policy/", views.privacy_policy, name="privacy_policy"),
]