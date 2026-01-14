from django.contrib import admin
from .models import Hospitalization

# 注册住院模型（可自定义显示字段，提升易用性）
@admin.register(Hospitalization)
class HospitalizationAdmin(admin.ModelAdmin):
    # 列表页显示的字段
    list_display = ["patient", "ward_number", "admit_time", "discharge_time", "status", "operator"]
    # 可筛选的字段
    list_filter = ["status", "admit_time"]
    # 可搜索的字段
    search_fields = ["patient__name", "patient__id_card", "ward_number"]