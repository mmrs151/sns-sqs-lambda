from django.contrib import admin

# Register your models here.
from .models import Client, Service, Appointment, TeamMember

@admin.register(Client)
class ClientAdmin(admin.ModelAdmin):
    list_display = ('name', 'email', 'phone')
    search_fields = ('name', 'email', 'phone')
    list_filter = ('created_at',)


@admin.register(Service)
class ServiceAdmin(admin.ModelAdmin):
    list_display = ['id', 'name', 'base_price', 'duration_hours', 'is_active', 'priority']
    list_filter = ['is_active']

@admin.register(Appointment)
class AppointmentAdmin(admin.ModelAdmin):
    list_display = ['id', 'client', 'service', 'scheduled_date', 'status']
    list_filter = ['status']
    search_fields = ['client__name', 'service__name']

@admin.register(TeamMember)
class TeamMemberAdmin(admin.ModelAdmin):
    list_display = ['id', 'user', 'is_available']
    list_filter = ['is_available']
    search_fields = ['user__username']
    filter_horizontal = ['specialties']