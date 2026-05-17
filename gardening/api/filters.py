import django_filters
from gardening.models import Appointment

class AppointmentFilter(django_filters.FilterSet):
    date_from = django_filters.DateFilter(
        field_name='scheduled_date', 
        lookup_expr='gte'
    )

    date_to = django_filters.DateFilter(
        field_name='scheduled_date', 
        lookup_expr='lte'
    )

    status = django_filters.ChoiceFilter(
        choices=Appointment._meta.get_field('status').choices
    )

    class Meta:
        model = Appointment
        fields = ['date_from', 'date_to', 'status']
    
