# clinic_management/__init__.py
import pymysql
# 将 pymysql 伪装成 MySQLdb，让 Django 识别
pymysql.install_as_MySQLdb()