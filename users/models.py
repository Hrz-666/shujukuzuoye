from django.db import models

# Create your models here.
from departments.models import Department

class Patient(models.Model):
    """患者表"""
    HOSPITAL_STATUS = [
        ("离院", "离院"),
        ("住院", "住院"),
    ]
    name = models.CharField(max_length=50, verbose_name="姓名")
    gender = models.CharField(max_length=10, choices=[("男", "男"), ("女", "女")], verbose_name="性别")
    id_card = models.CharField(max_length=18, unique=True, verbose_name="身份证号")
    phone = models.CharField(max_length=11, verbose_name="联系电话")
    hospital_status = models.CharField(  
        max_length=10, 
        choices=HOSPITAL_STATUS, 
        default="离院", 
        verbose_name="住院状态"
    )
    create_time = models.DateTimeField(auto_now_add=True, verbose_name="注册时间")

    class Meta:
        verbose_name = "患者"
        verbose_name_plural = "患者"
        db_table = "patient"
        indexes = [models.Index(fields=["name", "id_card", "phone"])]  # 索引优化查询

    def __str__(self):
        return self.name

class Employee(models.Model):
    """员工表（医生、护士、行政人员）"""
    JOB_CHOICES = [
        ("医生", "医生"),
        ("护士", "护士"),
        ("管理人员", "管理人员")
    ]
    emp_id = models.CharField(max_length=20, unique=True, verbose_name="工号")
    name = models.CharField(max_length=50, verbose_name="姓名")
    gender = models.CharField(max_length=10, choices=[("男", "男"), ("女", "女")], verbose_name="性别")
    id_card = models.CharField(max_length=18, unique=True, verbose_name="身份证号")
    phone = models.CharField(max_length=11, verbose_name="联系电话")
    job = models.CharField(max_length=20, choices=JOB_CHOICES, verbose_name="岗位")
    department = models.ForeignKey(Department, on_delete=models.SET_NULL, null=True, related_name="employees", verbose_name="所属科室")
    title = models.CharField(max_length=30, blank=True, null=True, verbose_name="职称")
    status = models.BooleanField(default=True, verbose_name="工作状态（在职/离职）")
    schedule_permission = models.BooleanField(default=False, verbose_name="排班权限")
    create_time = models.DateTimeField(auto_now_add=True, verbose_name="入职时间")

    class Meta:
        verbose_name = "员工"
        verbose_name_plural = "员工"
        db_table = "employee"
        indexes = [models.Index(fields=["emp_id", "name", "job"])]

    def __str__(self):
        return f"{self.emp_id}-{self.name}"



"""擅长领域为空"""
class Doctor(models.Model):
    """医生扩展表（关联员工表）"""
    employee = models.OneToOneField(Employee, on_delete=models.CASCADE, related_name="doctor_info", verbose_name="关联员工")
    # 新增 null=True 和 blank=True 实现字段可空
    specialty = models.TextField(verbose_name="擅长领域", null=True, blank=True)  # 如：内科常见病、儿科急诊等

    class Meta:
        verbose_name = "医生"
        verbose_name_plural = "医生"
        db_table = "doctor"

    def __str__(self):
        return f"{self.employee.name}（{self.employee.title}）"