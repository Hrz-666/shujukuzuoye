from django.db import models

# Create your models here.
from users.models import Patient, Employee  # 关联用户模块的患者、员工模型

class Hospitalization(models.Model):
    """住院记录表（独立模块）"""
    # 关联患者（外键）
    patient = models.ForeignKey(
        Patient, 
        on_delete=models.CASCADE, 
        related_name="hospitalizations", 
        verbose_name="患者"
    )
    # 病房号
    ward_number = models.CharField(max_length=20, verbose_name="病房号")
    # 住院时间（自动记录办理时间）
    admit_time = models.DateTimeField(auto_now_add=True, verbose_name="住院时间")
    # 离院时间（办理离院时填写，默认为空）
    discharge_time = models.DateTimeField(blank=True, null=True, verbose_name="离院时间")
    # 住院记录状态
    STATUS_CHOICES = [("住院中", "住院中"), ("已离院", "已离院")]
    status = models.CharField(
        max_length=10, 
        choices=STATUS_CHOICES, 
        default="住院中", 
        verbose_name="住院记录状态"
    )
    # 经办人（仅管理人员可办理）
    operator = models.ForeignKey(
        Employee, 
        on_delete=models.SET_NULL, 
        null=True, 
        limit_choices_to={"job": "管理人员"},  # Admin后台仅显示管理人员
        verbose_name="经办人"
    )

    class Meta:
        verbose_name = "住院记录"
        verbose_name_plural = "住院记录"
        db_table = "hospitalization"
        ordering = ["-admit_time"]  # 按住院时间倒序排列

    def __str__(self):
        return f"{self.patient.name} - {self.ward_number}（{self.status}）"