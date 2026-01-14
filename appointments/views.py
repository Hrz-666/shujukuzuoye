from django.shortcuts import render

# Create your views here.
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from .models import Appointment
from users.models import Patient
from schedules.models import Schedule
from django.utils import timezone
from datetime import timedelta


def patient_appointment(request):
    """患者预约挂号（彻底移除预计到达时间）+ 同一患者一天仅能预约一次（修正语法错误）"""
    if request.method == "POST":
        name = request.POST.get("name")
        id_card = request.POST.get("id_card")
        schedule_id = request.POST.get("schedule_id")
        gender = request.POST.get("gender")
        phone = request.POST.get("phone")
        
        # 1. 获取/创建患者（原有逻辑保留，无语法问题）
        patient, created = Patient.objects.get_or_create(
            id_card=id_card,
            defaults={
                "name": name, 
                "gender": gender, 
                "phone": phone
            }
        )
        
        # 2. 获取选中的排班（原有逻辑保留）
        schedule = get_object_or_404(Schedule, id=schedule_id)
        appointment_date = schedule.date  # 提取就诊日期

        has_daily_appointment = Appointment.objects.filter(
            patient=patient,  
            schedule__date=appointment_date,  
            status="已预约"  
        ).exists()

        # 若已存在有效预约，阻止提交
        if has_daily_appointment:
            date_str = appointment_date.strftime("%Y-%m-%d")
            messages.error(request, f"今天预约过门诊，一天仅可预约一次！")
            return redirect("appointment")
        
        # 3. 检查号源（原有逻辑保留，无语法问题）
        appointment_count = Appointment.objects.filter(schedule=schedule).count()
        if appointment_count >= schedule.max_patients:
            messages.error(request, "该排班号源已满！请选择其他时间段～")
            return redirect("appointment")
        
        # 4. 创建预约（原有逻辑保留）
        Appointment.objects.create(
            patient=patient,
            schedule=schedule,
            appointment_time=timezone.now(),
            status="已预约"
        )

        messages.success(request, "预约成功！请按时到院就诊～")
        return redirect("appointment_success")
    
    # GET请求：展示排班（原有逻辑保留，新增排序优化）
    schedules = Schedule.objects.filter(
        date__gte=timezone.now().date(),
        status="可用"
    ).order_by("date", "time_slot")
    context = {"schedules": schedules}
    return render(request, "appointments/patient_appointment.html", context)

# 前台核验预约的视图
def appointment_verification(request):
    """前台核验预约（患者到院登记）- 修复404错误"""
    if request.method == "POST":
        patient_id_card = request.POST.get("id_card", "").strip()  # 去除首尾空格
        
        # 1. 空值校验
        if not patient_id_card:
            messages.error(request, "请输入患者身份证号！")
            return redirect("appointment_verify")
        
        # 2. 放宽查询条件（测试阶段：允许查近3天的预约，避免日期严格限制）
        start_date = timezone.now().date() - timedelta(days=2)  # 近3天（今天+前两天）
        end_date = timezone.now().date()
        
        # 3. 查找匹配的预约记录（不再用get_object_or_404，避免直接404）
        appointments = Appointment.objects.filter(
            patient__id_card=patient_id_card,
            status="已预约",
            schedule__date__range=[start_date, end_date]  # 日期范围：近3天
        )
        
        # 4. 无匹配记录：返回友好提示
        if not appointments.exists():
            messages.error(request, 
                "未找到符合条件的预约记录！请检查：\n"
                "1. 身份证号是否输入正确\n"
                "2. 是否已完成预约（访问 /appointment/ 创建）\n"
                "3. 预约日期是否在近3天内"
            )
            return redirect("appointment_verify")
        
        # 5. 有匹配记录（取最新的一条）
        appointment = appointments.latest("appointment_time")
        
        # 6. 标记预约为已完成
        appointment.status = "已完成"
        appointment.save()
        
        # 7. 创建就诊记录
        try:
            messages.success(request, f"核验成功！{appointment.patient.name} 已登记就诊～")
        except Exception as e:
            messages.error(request, f"核验成功，但创建就诊记录失败：{str(e)}")
        
        return redirect("appointment_verify")

    # GET请求：展示核验表单
    return render(request, "appointments/appointment_verification.html")


# 预约成功页面的视图
def appointment_success(request):
    """预约成功提示页面"""
    return render(request, "appointments/appointment_success.html")



# 患者查询/取消/删除自己的预约记录
def patient_appointment_list(request):
    """患者查询/取消/删除自己的预约记录（新增删除已取消记录逻辑）"""
    appointments = None
    patient = None
    
    if request.method == "POST":
        # 1. 处理「取消预约」请求（原有逻辑保留）
        cancel_id = request.POST.get("cancel_id")
        if cancel_id:
            try:
                appointment = get_object_or_404(Appointment, id=cancel_id)
                # 仅允许取消「已预约」状态的记录
                if appointment.status == "已预约":
                    appointment.status = "已取消"
                    appointment.save()
                    messages.success(request, f"预约（{appointment.schedule.date}）已成功取消！")
                else:
                    messages.error(request, "仅可取消「已预约」状态的记录！")
            except Exception as e:
                messages.error(request, f"取消失败：{str(e)}")
            # 取消后重定向回当前页面（保持查询结果）
            return redirect("patient_appointment_list", 
                            name=request.POST.get("name"), 
                            id_card=request.POST.get("id_card"))
        
        # ===================== 核心新增：处理「删除已取消预约记录」请求 =====================
        delete_id = request.POST.get("delete_id")
        if delete_id:
            try:
                # 获取要删除的预约记录
                appointment_to_delete = get_object_or_404(Appointment, id=delete_id)
                # 安全校验：仅允许删除「已取消」状态的记录（兼容两种状态值，避免遗漏）
                if appointment_to_delete.status in ["已取消", "取消"]:
                    # 执行删除操作
                    appointment_to_delete.delete()
                    messages.success(request, "预约记录已成功删除！")
                else:
                    messages.error(request, "仅可删除「已取消」状态的预约记录！")
            except Exception as e:
                messages.error(request, f"删除失败：{str(e)}")
            # 删除后重定向，保留姓名和身份证号查询条件，保持页面查询结果
            return redirect("patient_appointment_list")
        
        # 2. 处理「查询预约」请求（原有逻辑保留）
        name = request.POST.get("name", "").strip()
        id_card = request.POST.get("id_card", "").strip()
        
        # 空值校验
        if not name or not id_card:
            messages.error(request, "姓名和身份证号不能为空！")
            return redirect("patient_appointment_list")
        
        # 验证姓名+身份证号匹配
        try:
            patient = Patient.objects.get(name=name, id_card=id_card)
            # 查询该患者所有预约记录（按预约时间倒序，最新的在前）
            appointments = Appointment.objects.filter(patient=patient).order_by("-appointment_time")
            if not appointments.exists():
                messages.info(request, "暂无预约记录！")
        except Patient.DoesNotExist:
            messages.error(request, "姓名或身份证号错误，无匹配患者！")
    
    # 渲染页面（GET请求/查询后/操作后）
    context = {
        "patient": patient,
        "appointments": appointments
    }
    return render(request, "appointments/patient_appointment_list.html", context)

#患者预约信息主界面
def patient_center(request):
    """患者预约信息查询的主界面"""
    return render(request, 'appointments/patient.html')