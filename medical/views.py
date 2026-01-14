

# Create your views here.
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from .models import MedicalRecord, Payment
from django.utils import timezone
from appointments.models import Appointment
from django.db.models import Q
from decimal import Decimal
from django.utils.dateparse import parse_date
from django.urls import path
from users.models import Employee,Doctor
from decimal import Decimal, InvalidOperation



# 缴费记录

def payment_create(request, record_id):
    """创建缴费单（修复InvalidOperation导入问题，解决字符串减法报错）"""
    record = get_object_or_404(MedicalRecord, id=record_id, status="进行中")
    
    if request.method == "POST":
        # 1. 获取前端POST数据，默认空字符串，避免None报错
        total_amount_str = request.POST.get("total_amount", "").strip()
        medical_insurance_str = request.POST.get("medical_insurance", "").strip()

        # 2. 核心：字符串转Decimal，捕获InvalidOperation异常
        try:
            # 转换总费用（非空则转Decimal，为空则默认0.00）
            total_amount = Decimal(total_amount_str) if total_amount_str else Decimal("0.00")
            # 转换医保报销金额，默认0.00
            medical_insurance = Decimal(medical_insurance_str) if medical_insurance_str else Decimal("0.00")
            
            # 3. 金额合理性校验
            if total_amount < 0 or medical_insurance < 0:
                messages.error(request, "费用金额不能为负数，请输入有效数值")
                return render(request, "medical/payment_create.html", {"record": record})
            if medical_insurance > total_amount:
                messages.error(request, "医保报销金额不能超过总费用，请修正后提交")
                return render(request, "medical/payment_create.html", {"record": record})
                
        except InvalidOperation:
            # 此时可正常捕获无效数字转换异常，无识别报错
            messages.error(request, "费用格式错误，请输入有效的数字（支持小数，如100.00、50）")
            return render(request, "medical/payment_create.html", {"record": record})

        # 4. 创建缴费记录（Decimal类型，支持模型减法运算）
        try:
            Payment.objects.create(
                medical_record=record,
                total_amount=total_amount,
                medical_insurance=medical_insurance
            )

            # 5. 更新就诊记录状态
            record.status = "已完成"
            record.save()

            messages.success(request, "缴费单已生成，请通知患者缴费～")
            return redirect("payment_list")
        
        except Exception as e:
            messages.error(request, f"生成缴费单失败：{str(e)}")
            return render(request, "medical/payment_create.html", {"record": record})

    # 6. GET请求：渲染创建页面
    return render(request, "medical/payment_create.html", {"record": record})

def patient_pay(request, payment_id):
    """患者缴费页面"""
    payment = get_object_or_404(Payment, id=payment_id, status="未缴费")
    if request.method == "POST":
        payment_method = request.POST.get("payment_method")
        payment.status = "已缴费"
        payment.payment_method = payment_method
        payment.pay_time = timezone.now()
        payment.save()

        messages.success(request, "缴费成功！感谢您的配合～")
        return redirect("payment_success")

    return render(request, "medical/patient_pay.html", {"payment": payment})

def payment_list(request):
    """缴费记录列表（删除医生验证逻辑，保留核心筛选与查看功能）"""
    user_has_patient_perm = hasattr(request.user, 'patient')
    user_is_staff = request.user.is_staff
    if not (user_has_patient_perm or user_is_staff):
        messages.error(request, "没有权限访问缴费记录")
        return redirect('home')


    # 基础查询集：删除医生视角，简化为患者+管理员/全部记录
    if user_has_patient_perm:
        # 患者视角：自己的缴费单（保留原有逻辑，删除医生相关）
        queryset = Payment.objects.filter(medical_record__patient=request.user.patient)
    else:
        # 管理员/开放视角：所有缴费单
        queryset = Payment.objects.all()

    # 筛选处理（保留核心筛选逻辑，无修改）
    status = request.GET.get('status')
    start_date = request.GET.get('start_date')
    end_date = request.GET.get('end_date')

    # 状态筛选
    if status in dict(Payment.STATUS_CHOICES):
        queryset = queryset.filter(status=status)
    
    # 时间筛选（按缴费时间，未缴费的不筛选时间）
    if start_date:
        start_date_parsed = parse_date(start_date)  # 变量名优化，避免覆盖原参数
        if start_date_parsed:
            queryset = queryset.filter(pay_time__date__gte=start_date_parsed)
    if end_date:
        end_date_parsed = parse_date(end_date)  # 变量名优化，避免覆盖原参数
        if end_date_parsed:
            queryset = queryset.filter(pay_time__date__lte=end_date_parsed)

    # 优化查询性能（保留原有逻辑，关联查询患者和医生信息，不影响显示）
    queryset = queryset.select_related('medical_record__patient', 'medical_record__doctor').order_by('-medical_record__visit_time')

    # 传递模板变量（移除医生相关变量，保留核心筛选与列表数据）
    return render(request, "medical/payment_list.html", {
        'payments': queryset,
        'status_choices': Payment.STATUS_CHOICES,
        'payment_methods': Payment.PAYMENT_METHOD,
        'start_date': start_date,
        'end_date': end_date,
        'current_status': status
    })

# 缴费成功页
def payment_success(request):
    """患者缴费成功后的反馈页面（删除患者验证，无需身份验证即可访问）"""
    
    # 保留缴费信息查询功能（可选，无需验证归属，仅展示传递的缴费记录）
    payment = None
    payment_id = request.GET.get('payment_id')
    if payment_id:
        try:
            # 简化：删除患者归属验证，仅查询有效缴费单（已缴费）
            payment = Payment.objects.get(
                id=payment_id, 
                status="已缴费"  # 仅展示已缴费记录，保留业务合理性
            )
        except (Payment.DoesNotExist, ValueError):
            # 保留异常捕获，提升健壮性
            messages.warning(request, "未查询到对应的缴费记录")

    # 渲染模板，无需重定向，所有用户均可访问
    return render(request, "medical/payment_success.html", {
        'payment': payment  # 传递缴费信息（若有）
    })


# 缴费记录详情页
def payment_detail(request, payment_id):
    """查看单条缴费记录详情（带权限控制）"""
    # 获取缴费记录并验证权限
    payment = get_object_or_404(Payment, id=payment_id)
    
    # 权限检查：医生只能看自己创建的记录，患者只能看自己的记录，管理员可看所有
    if hasattr(request.user, 'doctor'):
        if request.user.doctor != payment.medical_record.doctor:
            messages.error(request, "没有权限查看此缴费记录")
            return redirect('payment_list')
    elif hasattr(request.user, 'patient'):
        if request.user.patient != payment.medical_record.patient:
            messages.error(request, "没有权限查看此缴费记录")
            return redirect('payment_list')
    elif not request.user.is_staff:
        messages.error(request, "没有权限访问缴费记录")
        return redirect('home')

    return render(request, "medical/payment_detail.html", {
        'payment': payment,
        'record': payment.medical_record  # 同时传递关联的就诊记录
    })

def payment_edit(request, payment_id):
    """编辑缴费单（带权限控制与状态校验）"""
    # 获取缴费记录
    payment = get_object_or_404(Payment, id=payment_id)
    
    # 1. 权限检查：
    # - 医生只能编辑自己创建的就诊记录对应的缴费单
    # - 管理员可编辑所有缴费单
    # - 患者无编辑权限
    if hasattr(request.user, 'doctor'):
        if request.user.doctor != payment.medical_record.doctor:
            messages.error(request, "没有权限编辑此缴费记录")
            return redirect('payment_list')
    elif hasattr(request.user, 'patient'):
        messages.error(request, "患者不可编辑缴费单信息")
        return redirect('payment_list')
    elif not request.user.is_staff:
        messages.error(request, "没有权限访问此功能")
        return redirect('home')

    # 2. 状态检查：已缴费的缴费单不可编辑
    if payment.status == "已缴费":
        messages.error(request, "已缴费的缴费单不可修改")
        return redirect('payment_detail', payment_id=payment.id)

    # 3. 处理POST提交
    if request.method == "POST":
        # 获取表单数据
        total_amount = request.POST.get("total_amount")
        medical_insurance = request.POST.get("medical_insurance")

        # 表单校验：总金额为必填项且需为有效数字
        if not total_amount:
            messages.error(request, "缴费总金额为必填项")
            return render(request, "medical/payment_edit.html", {"payment": payment})
        
        try:
            # 转换为Decimal类型（匹配模型字段类型）
            total_amount = Decimal(total_amount)
            if total_amount < 0:
                raise ValueError("金额不能为负数")
        except (ValueError, Decimal.InvalidOperation):
            messages.error(request, "请输入有效的金额数字（非负数）")
            return render(request, "medical/payment_edit.html", {"payment": payment})

        # 更新缴费单信息
        payment.total_amount = total_amount
        payment.medical_insurance = medical_insurance
        payment.save()

        messages.success(request, "缴费单信息已成功更新")
        return redirect('payment_detail', payment_id=payment.id)

    # 4. GET请求：渲染编辑表单
    return render(request, "medical/payment_edit.html", {
        'payment': payment,
        'record': payment.medical_record  # 传递关联的就诊记录，方便页面展示患者/医生信息
    })


# 就诊记录

def record_create(request):
    """创建就诊记录（添加预约是否已关联就诊记录的校验）"""
    current_doctor = None
    has_doctor_permission = False
    
    try:
        valid_employee = Employee.objects.filter(
            job="医生",
            status=True
        ).first()
        
        if valid_employee:
            current_doctor = Doctor.objects.filter(employee=valid_employee).first()
        
        if current_doctor and valid_employee:
            has_doctor_permission = True
    except Exception as e:
        print(f"医生权限验证异常：{e}")
        has_doctor_permission = False
    
    if not has_doctor_permission:
        messages.error(request, "暂无有效医生信息，无法创建就诊记录")
        return redirect('home')

    valid_appointments = Appointment.objects.filter(
        schedule__doctor=current_doctor,
        status__in=["已预约", "已完成"]
    ).select_related('patient', 'schedule__room')
    
    valid_appointment_status = ["已预约", "已完成"]
    
    if request.method == "POST":
        appointment_id = request.POST.get('appointment_id')
        symptoms = request.POST.get('symptoms')
        diagnosis = request.POST.get('diagnosis')
        prescription = request.POST.get('prescription')
        
        # 校验1：必填字段
        if not all([appointment_id, symptoms, diagnosis]):
            messages.error(request, "症状、诊断结果和预约信息为必填项")
            return render(request, "medical/record_create.html", {
                'appointments': valid_appointments,
                'valid_appointment_status': valid_appointment_status
            })
        
        # 校验2：获取预约记录
        appointment = get_object_or_404(Appointment, id=appointment_id, schedule__doctor=current_doctor)
    
        try:
            # 尝试查询是否已存在该预约对应的就诊记录
            MedicalRecord.objects.get(appointment=appointment)
            # 若查询成功，说明已存在，抛出提示并返回
            messages.error(request, f"该预约（ID：{appointment_id}）已创建过就诊记录，无法重复创建")
            return render(request, "medical/record_create.html", {
                'appointments': valid_appointments,
                'valid_appointment_status': valid_appointment_status
            })
        except MedicalRecord.DoesNotExist:
            # 若查询不到，说明未创建，继续执行创建逻辑
            pass
        
        # 创建就诊记录
        medical_record = MedicalRecord.objects.create(
            patient=appointment.patient,
            doctor=current_doctor,
            room=appointment.schedule.room,
            visit_time=timezone.now(),
            symptoms=symptoms,
            diagnosis=diagnosis,
            prescription=prescription,
            status="进行中",
            appointment=appointment
        )
        
        # 更新预约状态为“已就诊”
        appointment.status = "已就诊"
        appointment.save()
        
        messages.success(request, "就诊记录创建成功")
        return redirect('record_detail', record_id=medical_record.id)
    
    return render(request, "medical/record_create.html", {
        'appointments': valid_appointments,
        'valid_appointment_status': valid_appointment_status
    })

def record_edit(request, record_id):
    """编辑就诊记录（删除医生权限验证，保留核心编辑功能）"""
    record = get_object_or_404(MedicalRecord, id=record_id)

    # 彻底删除：医生专属权限检查（移除所有与request.user.doctor相关的判断）
    # 原代码：if not (hasattr(request.user, 'doctor') and request.user.doctor == record.doctor):
    # 已完全移除，不再限制编辑权限

    # 保留核心：状态检查（已完成记录不可编辑）
    if record.status == "已完成":
        messages.error(request, "已完成的就诊记录不可修改")
        return redirect('record_detail', record_id=record.id)

    if request.method == "POST":
        symptoms = request.POST.get('symptoms')
        diagnosis = request.POST.get('diagnosis')
        prescription = request.POST.get('prescription')

        # 保留核心：表单必填项校验
        if not all([symptoms, diagnosis]):
            messages.error(request, "症状描述和诊断结果为必填项")
            return render(request, "medical/record_edit.html", {"record": record})

        # 保留核心：更新记录并保存
        record.symptoms = symptoms
        record.diagnosis = diagnosis
        record.prescription = prescription
        record.save()

        messages.success(request, "就诊记录已成功更新")
        return redirect('record_detail', record_id=record.id)

    # 保留核心：渲染编辑模板，传递就诊记录数据
    return render(request, "medical/record_edit.html", {"record": record})


def record_detail(request, record_id):
    """查看单条就诊记录详情（删除医生验证，适配create函数相同逻辑，无登录验证）"""
    # 1. 获取就诊记录（保留核心，删除原医生权限验证逻辑）
    record = get_object_or_404(MedicalRecord, id=record_id)
    
    # 2. 与record_create函数保持一致，直接筛选在职医生岗位员工
    current_doctor = None
    try:
        valid_employee = Employee.objects.filter(
            job="医生",
            status=True
        ).first()
        
        if valid_employee:
            current_doctor = Doctor.objects.filter(employee=valid_employee).first()
    except Exception as e:
        print(f"获取医生信息异常：{e}")
        current_doctor = None
    
    # 3. 优化：获取关联的【未缴费】缴费记录（仅保留未缴费单，符合缴费业务逻辑）
    payment = None
    try:
        # 核心优化：不仅获取关联的payment，还筛选status="未缴费"，避免显示已缴费单
        payment = record.payment
        # 额外判断：若缴费单已缴费，置为None，不显示缴费按钮
        if payment.status != "未缴费":
            payment = None
    except (Payment.DoesNotExist, AttributeError):
        # 捕获无关联缴费单/属性不存在异常，payment保持None
        pass

    # 4. 补充：判断当前登录用户是否为该就诊记录的患者本人（用于模板权限控制）
    is_patient_owner = False
    try:
        # 条件：用户关联patient属性，且patient与当前记录的patient一致
        if hasattr(request.user, 'patient') and request.user.patient == record.patient:
            is_patient_owner = True
    except Exception as e:
        print(f"判断患者本人异常：{e}")

    # 5. 渲染模板（补充传递payment和患者本人标识，支持缴费按钮渲染）
    return render(request, "medical/record_detail.html", {
        'record': record,
        'current_doctor': current_doctor,
        'payment': payment,  # 传递未缴费缴费单（None表示无未缴费单）
        'is_patient_owner': is_patient_owner  # 传递患者本人标识，控制缴费按钮可见性
    })
def record_list(request):
    """就诊记录列表（删除医生验证逻辑，保留核心筛选功能）"""
    queryset = MedicalRecord.objects.all()
    # 筛选处理（保留核心筛选功能，无修改）
    start_date = request.GET.get('start_date')
    end_date = request.GET.get('end_date')
    patient_name = request.GET.get('patient_name')
    status = request.GET.get('status')

    # 时间筛选
    if start_date:
        start_date_parsed = parse_date(start_date)
        if start_date_parsed:
            queryset = queryset.filter(visit_time__date__gte=start_date_parsed)
    if end_date:
        end_date_parsed = parse_date(end_date)
        if end_date_parsed:
            queryset = queryset.filter(visit_time__date__lte=end_date_parsed)
    
    # 患者姓名筛选
    if patient_name:
        queryset = queryset.filter(patient__name__icontains=patient_name)
    
    # 状态筛选
    if status in dict(MedicalRecord.STATUS_CHOICES):
        queryset = queryset.filter(status=status)

    # 优化查询性能
    queryset = queryset.select_related('patient', 'doctor', 'room').order_by('-visit_time')

    # 传递模板变量
    return render(request, "medical/record_list.html", {
        'records': queryset,
        'status_choices': MedicalRecord.STATUS_CHOICES,
        'start_date': start_date,
        'end_date': end_date,
        'patient_name': patient_name,
        'current_status': status
    })