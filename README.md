
clinic_management/  # 项目根目录（所有文件都放在这个文件夹下）
├─ clinic_management/  # 项目核心配置目录（与manage.py同级，命名和项目名一致）
│  ├─ __init__.py       # 关键！添加了pymysql伪装MySQLdb的代码（解决MySQLdb缺失问题）
│  ├─ asgi.py           # ASGI协议配置（部署异步服务用，开发阶段无需修改）
│  ├─ settings.py       # 全局配置文件（数据库、APP注册、模板/静态文件路径等）
│  ├─ urls.py           # 项目总路由（分发各APP的URL）
│  └─ wsgi.py           # WSGI协议配置（部署用，开发阶段无需修改）
├─ users/               # 「用户模块」APP（患者、员工、医生管理）
│  ├─ migrations/       # 数据迁移文件（自动生成，存放模型变更记录）
│  │  └─ __init__.py
│  ├─ __init__.py       # 标记为Python包，必填
│  ├─ admin.py          # 注册模型到Django Admin后台（方便管理数据）
│  ├─ apps.py           # APP配置（默认无需修改）
│  ├─ models.py         # 核心：用户相关模型（Patient、Employee、Doctor）
│  ├─ tests.py          # 单元测试文件（可选，开发阶段可空）
│  └─ views.py          # 视图函数（用户相关业务逻辑，如患者信息查询）
├─ departments/         # 「科室/诊室模块」APP
│  ├─ migrations/
│  │  └─ __init__.py
│  ├─ __init__.py
│  ├─ admin.py
│  ├─ apps.py
│  ├─ models.py         # 科室（Department）、诊室（Room）模型
│  ├─ tests.py
│  └─ views.py          # 科室/诊室管理视图（如新增科室、查看诊室列表）
├─ schedules/           # 「排班模块」APP
│  ├─ migrations/
│  │  └─ __init__.py
│  ├─ __init__.py
│  ├─ admin.py
│  ├─ apps.py
│  ├─ models.py         # 排班（Schedule）模型
│  ├─ tests.py
│  └─ views.py          # 排班管理视图（如新增排班、修改排班状态）
├─ appointments/        # 「预约模块」APP
│  ├─ migrations/
│  │  └─ __init__.py
│  ├─ __init__.py
│  ├─ admin.py
│  ├─ apps.py
│  ├─ models.py         # 预约（Appointment）模型
│  ├─ tests.py
│  └─ views.py          # 核心：患者预约、前台核验预约视图
├─ medical/             # 「就诊/缴费模块」APP
│  ├─ migrations/
│  │  └─ __init__.py
│  ├─ __init__.py
│  ├─ admin.py
│  ├─ apps.py
│  ├─ models.py         # 就诊记录（MedicalRecord）、缴费（Payment）模型
│  ├─ tests.py
│  └─ views.py          # 核心：生成缴费单、患者缴费视图
├─ templates/           # 全局模板文件夹（所有APP的前端页面都放这里）
│  ├─ appointments/     # 预约模块的模板子文件夹（按APP分类，避免重名）
│  │  ├─ patient_appointment.html       # 患者预约页面
│  │  ├─ appointment_verification.html  # 前台核验预约页面
│  │  └─ appointment_success.html       # 预约成功提示页面
│  ├─ medical/          # 就诊/缴费模块的模板子文件夹
│  │  ├─ payment_create.html            # 生成缴费单页面
│  │  ├─ patient_pay.html               # 患者缴费页面
│  │  └─ payment_success.html           # 缴费成功提示页面
│  └─ base.html         # 全局基础模板（可复用头部、导航、底部，其他页面继承）
├─ static/              # 静态文件文件夹（CSS、JS、图片等）
│  ├─ css/              # 自定义CSS（如页面样式优化）
│  ├─ js/               # 自定义JS（如表单验证、按钮交互）
│  └─ images/           # 图片资源（如医院logo、图标）
├─ manage.py            # Django核心脚本（执行迁移、启动服务、创建超级用户等）
├─ requirements.txt     # 项目依赖清单（方便一键安装）
└─ .gitignore           # Git忽略文件（可选，如忽略虚拟环境、__pycache__等）




# 1. 生成迁移文件
python manage.py makemigrations users departments schedules appointments medical hospitalizations

# 2. 执行迁移（创建数据库表）
python manage.py migrate(superuser glU9ov5me)

# 3. 创建超级管理员（用于登录Admin后台）
python manage.py createsuperuser

# 4. 运行项目
python manage.py runserver




登录: http://127.0.0.1:8000/admin/
主界面: http://127.0.0.1:8000/main
住院主界面: http://127.0.0.1:8000/hospital/center/
病患主界面: http://127.0.0.1:8000/patient/


患者预约：在 http://127.0.0.1:8000/appointment/ 填写信息，选择排班提交预约；
前台核验：访问 http://127.0.0.1:8000/appointment/verify/，输入患者身份证号核验预约；
生成缴费单：访问 http://127.0.0.1:8000/payment/create/[就诊记录ID]/（ID 可从 Admin 后台「就诊记录」中查看），输入费用生成缴费单；
患者缴费：访问 http://127.0.0.1:8000/payment/pay/[缴费单ID]/，选择缴费方式完成缴费。
患者查看预约记录:http://127.0.0.1:8000/appointment/my/

办理住院: 管理人员访问 http://127.0.0.1:8000/hospital/admit/，输入患者身份证号、病房号、选择经办人（管理人员）提交；
办理离院: 管理人员访问 http://127.0.0.1:8000/hospital/discharge/, 输入患者身份证号、选择经办人提交；


生成就诊记录: http://127.0.0.1:8000/medical/record/create/
查看就诊记录: http://127.0.0.1:8000/medical/record/list/
查看缴费记录: http://127.0.0.1:8000/medical/payment/list/


pip install cryptography