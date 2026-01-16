from django.urls import path
from . import views
from .auth_views import signup_view, login_view, logout_view
from .history_view import history_view

urlpatterns = [
    path("", views.landing_view, name="landing"),
    path("dashboard/", views.landing_view, name="dashboard"),
    path("history/",history_view, name="history"),
    path("signup/", signup_view, name="signup"),
    path("login/", login_view, name="login"),
    path("logout/", logout_view, name="logout"),
   
]