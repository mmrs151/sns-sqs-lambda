import logging
from django.http import JsonResponse
from gardening.models import Appointment
from rest_framework import generics, status
from rest_framework.response import Response
from .serializers import AppointmentSerializer
from .filters import AppointmentFilter

logger = logging.getLogger(__name__)

class AppointmentListAPIView(generics.ListAPIView):
    serializer_class = AppointmentSerializer
    filterset_class = AppointmentFilter

    def get_queryset(self):
        return (
            Appointment.objects
            .select_related('client', 'service')
            .order_by('-scheduled_date')
        )

    def list(self, request, *args, **kwargs):
        try:
            queryset = self.filter_queryset(self.get_queryset())
            page = self.paginate_queryset(queryset)

            if page is not None:
                serializer = self.get_serializer(page, many=True)
                return self.get_paginated_response(serializer.data)

            serializer = self.get_serializer(queryset, many=True)
            return Response(serializer.data)

        except Exception as e:
            logger.error(f"Error fetching appointments: {str(e)}")
            return Response(
                {'error': 'Failed to fetch appointments'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )