from rest_framework import serializers
from gardening.models import Appointment

class AppointmentSerializer(serializers.ModelSerializer):
    client_name = serializers.CharField(
        source='client.name',
        read_only=True
    )
    service_name = serializers.CharField(
        source='service.name',
        read_only=True
    )

    class Meta:
        model = Appointment
        fields = [
            'id',
            'client',
            'client_name',
            'service',
            'service_name',
            'scheduled_date',
            'status',
            'notes',
            'created_at'
        ]
        read_only_fields = ['id', 'created_at']

