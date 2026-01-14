from django.contrib import admin
from .models import MedicalRecord, Payment

admin.site.register(MedicalRecord)
admin.site.register(Payment)