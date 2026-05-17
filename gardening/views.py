from django.http import HttpResponse
from .models import Appointment
from django.http import JsonResponse
from django.core.paginator import Paginator
import logging
logger = logging.getLogger(__name__)


def appointment_list_view(request):
    appointments = (
        Appointment.objects
        .select_related('client', 'service')
        .all()
    )    

    data = [
        {
            'id': appointment.id,
            'client': appointment.client.name,
            'service': appointment.service.name,
            'scheduled_date': appointment.scheduled_date,
            'status': appointment.status,
            'notes': appointment.notes,
            'created_at': appointment.created_at,
        }
        for appointment in appointments
    ]

    paginator = Paginator(data, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    return JsonResponse(list(page_obj), safe=False)