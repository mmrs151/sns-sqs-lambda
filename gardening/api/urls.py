from .views import AppointmentListAPIView
from django.urls import path

urlpatterns = [
    path('appointments/', AppointmentListAPIView.as_view(), name='appointment_list_api'),
]   