from django.urls import path
from . import views

urlpatterns = [
    path("", views.invoice_list, name="invoice_list"),
    path("new/", views.invoice_create, name="invoice_create"),
    path("invoice/<int:pk>/", views.invoice_detail, name="invoice_detail"),
    path("invoice/<int:pk>/id/<str:side>/", views.civil_image, name="civil_image"),
    path("api/rates/", views.rates_api, name="rates_api"),
]
