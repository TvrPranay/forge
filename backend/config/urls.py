from django.urls import include, path

urlpatterns = [path("api/v1/", include("api.v1.urls", namespace="v1"))]
handler404 = "api.exceptions.not_found"
handler500 = "api.exceptions.server_error"
