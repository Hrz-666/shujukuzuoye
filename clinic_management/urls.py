"""
URL configuration for clinic_management project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.shortcuts import render
from django.contrib import admin
from django.urls import path, include
# 预约相关视图
from appointments.views import patient_appointment, appointment_verification, appointment_success, patient_appointment_list, patient_center 
# 就诊及缴费记录相关视图
from medical.views import record_create, record_detail, record_edit, record_list, payment_create, patient_pay, payment_list, payment_edit, payment_detail, payment_success
# 住院相关视图
from hospitalizations.views import admit_hospital, discharge_hospital, hospitalization_center


def main_center(request):
    return render(request, 'main_center.html')



urlpatterns = [
    path('admin/', admin.site.urls),  # Django自带Admin后台（管理员用）
    # 主界面
    path('main/', main_center, name="main_center"),
    # 预约模块
    path('appointment/', patient_appointment, name="appointment"),  # 患者预约
    path('appointment/success/', appointment_success, name="appointment_success"), # 预约成功
    path('appointment/verify/', appointment_verification, name="appointment_verify"),  # 前台核验
    path('appointment/my/', patient_appointment_list, name="patient_appointment_list"),  # 查看预约
    path('patient/', patient_center, name="patient_center"),  # 患者主界面

    # ==================== 就诊记录模块 ====================
    path('medical/record/create/', record_create, name="record_create"),  # 创建就诊记录
    path('medical/record/list/', record_list, name="record_list"),  # 查看就诊记录
    path('medical/record/detail/<int:record_id>/', record_detail, name="record_detail"),  # 查看就诊记录详情
    path('medical/record/edit/<int:record_id>/', record_edit, name="record_edit"),  # 编辑就诊记录
    

    # ==================== 缴费记录模块 ====================
    path('medical/payment/create/<int:record_id>/', payment_create, name="payment_create"),  # 生成缴费单（关联就诊记录ID）
    path('medical/payment/pay/<int:payment_id>/', patient_pay, name="patient_pay"),  # 患者缴费（传缴费单ID）
    path('medical/payment/list/', payment_list, name="payment_list"),  # 查看缴费记录
    path('medical/payment/detail/<int:payment_id>/', payment_detail, name="payment_detail"),  # 查看缴费记录详情
    path('medical/payment/edit/<int:payment_id>/', payment_edit, name="payment_edit"),  # 编辑缴费记录
    path('medical/payment/success/', payment_success, name="payment_success"),  # 缴费成功

    # 住院模块
    path('hospital/admit/', admit_hospital, name="admit_hospital"), # 住院办理
    path('hospital/discharge/', discharge_hospital, name="discharge_hospital"), # 离院办理
    path('hospital/center/', hospitalization_center, name="hospitalization_center"),  # 住院导航主界面
    # path('users/', include('users.urls')),
    # path('departments/', include('departments.urls')),
    # path('schedules/', include('schedules.urls')),
]