from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.utils import timezone
from .models import Hospitalization
from users.models import Patient, Employee
from departments.models import Room, Department  # 导入Room模型



"""    """
def admit_hospital(request):
    """办理住院（严格保证：一名患者仅绑定一间房）- 适配下拉选择框（科室+病房）"""
    # 查询管理人员（原有逻辑保留）
    managers = Employee.objects.filter(job="管理人员").order_by("id")
    
    # 新增：查询科室和可用病房（供前端下拉框使用）
    departments = Department.objects.all().order_by("name")  # 所有科室
    wards = Room.objects.filter(
        is_ward=True,  # 仅筛选病房
        status=True,   # 仅筛选可用病房
        bound_patient__isnull=True  # 提前筛选未绑定患者的病房，减少后续校验压力
    ).order_by("department__name", "room_number")  # 按科室+病房编号排序

    if request.method == "POST":
        # 修改：获取前端下拉框提交的参数（不再获取ward_number，改为room_id；新增department_id）
        patient_id_card = request.POST.get("patient_id_card", "").strip()
        department_id = request.POST.get("department_id")  # 选中的科室ID
        room_id = request.POST.get("room_id")              # 选中的病房ID
        operator_id = request.POST.get("operator_id")
        
        # 1. 基础空值校验（补充department_id和room_id）
        if not (patient_id_card and department_id and room_id and operator_id):
            messages.error(request, "患者身份证号、科室、病房号、经办人不能为空！")
            return redirect("admit_hospital")
        
        # 2. 验证患者存在
        try:
            patient = Patient.objects.get(id_card=patient_id_card)
        except Patient.DoesNotExist:
            messages.error(request, "该身份证号无匹配患者！请先确认患者信息")
            return redirect("admit_hospital")
        
        # 3. 核心校验：患者是否已绑定其他病房（一人仅能住一间）
        bound_rooms = patient.bound_rooms.filter(is_ward=True)
        if bound_rooms.exists():
            bound_room = bound_rooms.first()
            messages.error(request, 
                f"患者 {patient.name} 已绑定病房 {bound_room.room_number}（{bound_room.department.name}），"
                "无法重复办理住院！请先为该患者办理离院。"
            )
            return redirect("admit_hospital")
        
        # 4. 验证经办人是管理人员
        try:
            operator = Employee.objects.get(emp_id=operator_id, job="管理人员")
        except Employee.DoesNotExist:
            messages.error(request, "经办人不是管理人员或工号错误！")
            return redirect("admit_hospital")
        
        # 5. 验证科室存在（可选，提升严谨性）
        try:
            selected_department = Department.objects.get(id=department_id)
        except Department.DoesNotExist:
            messages.error(request, "选中的科室不存在！请刷新页面重试")
            return redirect("admit_hospital")
        
        # 6. 验证病房存在、是病房、可用且未绑定患者（修改：通过room_id查询，替代原ward_number）
        try:
            ward = Room.objects.get(
                id=room_id,
                is_ward=True,  # 确保是病房
                status=True     # 确保可用
            )
        except Room.DoesNotExist:
            messages.error(request, "选中的病房不存在或不可用！请重新选择")
            return redirect("admit_hospital")
        
        # 新增：校验选中的病房是否属于选中的科室（避免跨科室选择，提升业务合理性）
        if ward.department.id != selected_department.id:
            messages.error(request, f"病房 {ward.room_number} 不属于 {selected_department.name}，请重新选择！")
            return redirect("admit_hospital")
        
        # 原有校验：病房是否已绑定患者（虽提前筛选，此处再次校验，防止并发问题）
        if ward.bound_patient:
            messages.error(request, f"病房 {ward.room_number} 已绑定患者 {ward.bound_patient.name}，无法重复绑定！")
            return redirect("admit_hospital")
        
        # 7. 办理住院：创建记录+更新患者状态+绑定房间（核心逻辑不变，仅适配room_id）
        # 7.1 创建住院记录（若想优化，可将Hospitalization的ward_number改为外键关联Room，更规范）
        Hospitalization.objects.create(
            patient=patient,
            ward_number=ward.room_number,  # 从ward对象中获取病房号，替代手动输入
            admit_time=timezone.now(),
            discharge_time=None,
            status="住院中",
            operator=operator
        )
        
        # 7.2 更新患者住院状态
        patient.hospital_status = "住院"
        patient.save()
        
        # 7.3 绑定患者到病房（核心：一人一房）
        ward.bound_patient = patient
        ward.save()
        
        messages.success(request, f"{patient.name} 住院办理成功！病房：{ward.room_number}（{ward.department.name}，已绑定）")
        return redirect("admit_hospital")
    
    # 修改：上下文添加departments和wards，供前端下拉框渲染
    context = {
        "managers": managers,
        "departments": departments,  # 科室数据
        "wards": wards              # 可用病房数据
    }
    return render(request, "hospitalizations/admit_hospital.html", context)




def discharge_hospital(request):
    """办理离院（彻底解绑：清空患者所有绑定的房间）"""
    managers = Employee.objects.filter(job="管理人员")
    
    if request.method == "POST":
        patient_id_card = request.POST.get("patient_id_card", "").strip()
        operator_id = request.POST.get("operator_id")
        
        # 1. 基础空值校验
        if not patient_id_card or not operator_id:
            messages.error(request, "患者身份证号、经办人不能为空！")
            return redirect("discharge_hospital")
        
        # 2. 验证患者存在
        try:
            patient = Patient.objects.get(id_card=patient_id_card)
        except Patient.DoesNotExist:
            messages.error(request, "无匹配患者！")
            return redirect("discharge_hospital")
        
        # 3. 验证患者处于住院状态
        if patient.hospital_status != "住院":
            messages.error(request, f"{patient.name} 未处于住院状态，无法办理离院！")
            return redirect("discharge_hospital")
        
        # 4. 验证经办人是管理人员
        try:
            operator = Employee.objects.get(emp_id=operator_id, job="管理人员")
        except Employee.DoesNotExist:
            messages.error(request, "经办人不是管理人员或工号错误！")
            return redirect("discharge_hospital")
        
        # 5. 更新住院记录为「已离院」
        try:
            hospitalization = Hospitalization.objects.filter(
                patient=patient,
                status="住院中"
            ).latest("admit_time")
            hospitalization.discharge_time = timezone.now()
            hospitalization.status = "已离院"
            hospitalization.save()
        except Hospitalization.DoesNotExist:
            messages.warning(request, "未找到该患者的住院记录，但仍为您解绑房间！")
        
        # 6. 核心：彻底解绑患者所有绑定的房间（兜底逻辑，确保无残留）
        bound_rooms = patient.bound_rooms.filter(is_ward=True)
        if bound_rooms.exists():
            for room in bound_rooms:
                room.bound_patient = None  # 清空绑定
                room.save()
                messages.info(request, f"已解绑病房：{room.room_number}（{room.department.name}）")
        else:
            messages.warning(request, "未找到该患者绑定的病房，已跳过解绑！")
        
        # 7. 更新患者状态为「离院」
        patient.hospital_status = "离院"
        patient.save()
        
        messages.success(request, f"{patient.name} 离院办理成功！所有绑定的病房已清空")
        return redirect("discharge_hospital")
    
    context = {"managers": managers}
    return render(request, "hospitalizations/discharge_hospital.html", context)

# 住院中心导航
def hospitalization_center(request):
    return render(request, 'hospitalizations/hospitalization_center.html')