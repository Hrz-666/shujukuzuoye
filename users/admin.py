from django.contrib import admin

from .models import Patient, Employee, Doctor

admin.site.register(Patient)
admin.site.register(Employee)
admin.site.register(Doctor)
