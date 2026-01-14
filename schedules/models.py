from django.db import models

# Create your models here.
# schedules/models.py
from departments.models import Room
from users.models import Doctor

class Schedule(models.Model):
    """排班表（修改time_slot为整点可选时段，限制8:00-18:00）"""
    STATUS_CHOICES = [("可用", "可用"), ("已约满", "已约满"), ("取消", "取消")]
    doctor = models.ForeignKey(Doctor, on_delete=models.CASCADE, related_name="schedules", verbose_name="医生")
    room = models.ForeignKey(Room, on_delete=models.CASCADE, related_name="schedules", verbose_name="诊室")
    date = models.DateField(verbose_name="接诊日期")
    
    # 核心修改：定义8:00-18:00的整点时段choices，作为下拉可选值
    TIME_SLOT_CHOICES = [
    ("08:00-09:00", "08:00-09:00"),
    ("09:00-10:00", "09:00-10:00"),
    ("10:00-11:00", "10:00-11:00"),
    ("11:00-12:00", "11:00-12:00"),
    ("13:00-14:00", "13:00-14:00"),
    ("14:00-15:00", "14:00-15:00"),
    ("15:00-16:00", "15:00-16:00"),
    ("16:00-17:00", "16:00-17:00"),
    ("17:00-18:00", "17:00-18:00"),
]
    # 给time_slot添加choices参数，绑定上述整点时段
    time_slot = models.CharField(
        max_length=50,
        verbose_name="接诊时间段",
        choices=TIME_SLOT_CHOICES,  # 关键：使用预设整点时段作为可选值
        default="8:00-9:00"  # 可选：设置默认时段
    )  # 仅能选择预设的8:00-18:00整点时段，无法手动输入
    
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="可用", verbose_name="状态")
    max_patients = models.IntegerField(default=10, verbose_name="最大接诊人数")

    class Meta:
        verbose_name = "排班"
        verbose_name_plural = "排班"
        db_table = "schedule"
        unique_together = ["doctor", "date", "time_slot"]  # 避免同一医生同一时间重复排班
        indexes = [models.Index(fields=["date", "status"])]

    def __str__(self):
        return f"{self.doctor.employee.name}-{self.date}-{self.time_slot}"