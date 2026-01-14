from django.db import models

# Create your models here.
# appointments/models.py

from users.models import Patient
from schedules.models import Schedule

class Appointment(models.Model):
    """预约表"""
    STATUS_CHOICES = [("已预约", "已预约"), ("已完成", "已完成"), ("已取消", "已取消")]
    patient = models.ForeignKey(Patient, on_delete=models.CASCADE, related_name="appointments", verbose_name="患者")
    schedule = models.ForeignKey(Schedule, on_delete=models.CASCADE, related_name="appointments", verbose_name="关联排班")
    appointment_time = models.DateTimeField(auto_now_add=True, verbose_name="预约时间")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="已预约", verbose_name="状态")
    # expected_arrival = models.DateTimeField(verbose_name="预计到达时间")

    class Meta:
        verbose_name = "预约"
        verbose_name_plural = "预约"
        db_table = "appointment"
        # 修正：仅使用当前模型的直接字段做索引
        indexes = [models.Index(fields=["patient", "status", "schedule"])]  # 替换 schedule__date 为 schedule

    def __str__(self):
        return f"{self.patient.name}-{self.schedule.doctor.employee.name}-{self.schedule.room.room_number}-{self.schedule.date}"