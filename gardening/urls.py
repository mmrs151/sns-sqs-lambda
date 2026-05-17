from .views import appointment_list_view
from django.urls import path

urlpatterns = [
    path('appointments/', appointment_list_view, name='appointment_list'),
]   