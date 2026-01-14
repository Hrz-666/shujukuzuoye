from django.db import models

# Create your models here.

class Department(models.Model):
    """科室表"""
    name = models.CharField(max_length=50, verbose_name="科室名称")
    description = models.TextField(blank=True, null=True, verbose_name="科室描述")
    create_time = models.DateTimeField(auto_now_add=True, verbose_name="创建时间")

    class Meta:
        verbose_name = "科室"
        verbose_name_plural = "科室"
        db_table = "department"

    def __str__(self):
        return self.name

class Room(models.Model):
    """诊室表"""
    room_number = models.CharField(max_length=20, verbose_name="诊室编号")
    department = models.ForeignKey(Department, on_delete=models.CASCADE, related_name="rooms", verbose_name="所属科室")
    description = models.TextField(blank=True, null=True, verbose_name="诊室描述")
    status = models.BooleanField(default=True, verbose_name="是否可用")
    # 绑定患者：外键+允许为空，通过业务逻辑保证「一人一房」
    bound_patient = models.ForeignKey(
        "users.Patient", 
        on_delete=models.SET_NULL,
        null=True, 
        blank=True, 
        related_name="bound_rooms",  # 反向查询：患者绑定的所有房间（理论上最多1个）
        verbose_name="绑定患者"
    )
    is_ward = models.BooleanField(default=False, verbose_name="是否为病房")  # 区分诊室/病房
    class Meta:
        verbose_name = "诊室/病房"
        verbose_name_plural = "诊室/病房"
        db_table = "room"

    def __str__(self):
        return f"{self.department.name}-{self.room_number}"