from django.contrib import admin
from django import forms
from .models import Department, Room
from users.models import Patient

# 自定义Room表单，添加校验
class RoomForm(forms.ModelForm):
    class Meta:
        model = Room
        fields = "__all__"

    def clean_bound_patient(self):
        """校验：绑定的患者不能同时绑定其他房间"""
        bound_patient = self.cleaned_data.get("bound_patient")
        # 若选择了患者，检查该患者是否已绑定其他房间
        if bound_patient:
            # 排除当前编辑的房间（修改时允许保留自身绑定）
            current_room_id = self.instance.id if self.instance else None
            existing_rooms = bound_patient.bound_rooms.filter(
                is_ward=True
            ).exclude(id=current_room_id)
            if existing_rooms.exists():
                raise forms.ValidationError(
                    f"患者 {bound_patient.name} 已绑定病房 {existing_rooms.first().room_number}，"
                    "无法重复绑定！请先解绑原有病房。"
                )
        return bound_patient

@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = ["id", "name", "description"]
    search_fields = ["name"]

@admin.register(Room)
class RoomAdmin(admin.ModelAdmin):
    """诊室/病房Admin（添加表单校验，禁止重复绑定）"""
    form = RoomForm  # 绑定自定义表单
    list_display = ["id", "room_number", "department", "bound_patient", "is_ward"]
    list_editable = ["bound_patient", "is_ward"]
    search_fields = ["room_number", "department__name", "bound_patient__name"]
    list_filter = ["department", "is_ward"]

    # 自定义显示患者身份证号
    def patient_id_card(self, obj):
        return obj.bound_patient.id_card if obj.bound_patient else "-"
    patient_id_card.short_description = "患者身份证号"