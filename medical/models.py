from django.db import models

# Create your models here.
from django.db import models
from users.models import Patient, Doctor
from departments.models import Room
from django.db.models import F

class MedicalRecord(models.Model):
    """就诊记录表"""
    STATUS_CHOICES = [("进行中", "进行中"), ("已完成", "已完成")]
    patient = models.ForeignKey(Patient, on_delete=models.CASCADE, related_name="medical_records", verbose_name="患者")
    doctor = models.ForeignKey(Doctor, on_delete=models.CASCADE, related_name="medical_records", verbose_name="医生")
    room = models.ForeignKey(Room, on_delete=models.SET_NULL, null=True, verbose_name="诊室")
    visit_time = models.DateTimeField(auto_now_add=True, verbose_name="就诊时间")
    symptoms = models.TextField(verbose_name="症状描述")
    diagnosis = models.TextField(verbose_name="诊断结果")
    prescription = models.TextField(blank=True, null=True, verbose_name="处方")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="进行中", verbose_name="就诊状态")
    appointment = models.OneToOneField("appointments.Appointment", on_delete=models.SET_NULL, null=True, blank=True, verbose_name="关联预约")

    class Meta:
        verbose_name = "就诊记录"
        verbose_name_plural = "就诊记录"
        db_table = "medical_record"
        indexes = [models.Index(fields=["patient", "visit_time", "status"])]

    def __str__(self):
        return f"{self.patient.name}-{self.visit_time.strftime('%Y-%m-%d')}"

class Payment(models.Model):
    """缴费记录表"""
    STATUS_CHOICES = [("未缴费", "未缴费"), ("已缴费", "已缴费")]
    PAYMENT_METHOD = [("现金", "现金"), ("微信", "微信"), ("支付宝", "支付宝"), ("医保", "医保")]
    medical_record = models.OneToOneField(MedicalRecord, on_delete=models.CASCADE, related_name="payment", verbose_name="关联就诊记录")
    pay_time = models.DateTimeField(null=True, blank=True, verbose_name="缴费时间")
    total_amount = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="总费用")
    medical_insurance = models.DecimalField(max_digits=10, decimal_places=2, default=0, verbose_name="医保报销金额")
    self_pay = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="自费金额")
    payment_method = models.CharField(max_length=20, choices=PAYMENT_METHOD, null=True, blank=True, verbose_name="缴费方式")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="未缴费", verbose_name="缴费状态")

    class Meta:
        verbose_name = "缴费记录"
        verbose_name_plural = "缴费记录"
        db_table = "payment"
        indexes = [models.Index(fields=["status", "pay_time"])]

    def save(self, *args, **kwargs):
        # 自动计算自费金额（总费用 - 医保金额）
        self.self_pay = self.total_amount - self.medical_insurance
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.medical_record.patient.name}-{self.total_amount}元-{self.status}"