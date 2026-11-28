from django.urls import include, path
from rest_framework.authtoken import views as token_views

urlpatterns = [
    path("api/", include("cafeteria.urls")),
    path("api-token-auth/", token_views.obtain_auth_token, name="api-token-auth"),
]
