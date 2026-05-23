# -*- coding: utf-8 -*-
"""
Tencent is pleased to support the open source community by making 蓝鲸智云PaaS平台社区版 (BlueKing PaaS Community
Edition) available.
Copyright (C) 2017-2021 THL A29 Limited, a Tencent company. All rights reserved.
Licensed under the MIT License (the "License"); you may not use this file except in compliance with the License.
You may obtain a copy of the License at
http://opensource.org/licenses/MIT
Unless required by applicable law or agreed to in writing, software distributed under the License is distributed on
an "AS IS" BASIS, WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied. See the License for the
specific language governing permissions and limitations under the License.
"""

from django.db import models


class BizInfo(models.Model):
    bk_biz_id = models.IntegerField("业务ID", unique=True)
    bk_biz_name = models.CharField("业务名称", max_length=50)


class SetInfo(models.Model):
    bk_set_id = models.IntegerField("集群ID", unique=True)
    bk_set_name = models.CharField("集群名称", max_length=50)
    bk_biz_id = models.IntegerField("所属业务ID")


class ModuleInfo(models.Model):
    bk_module_id = models.IntegerField("模块ID", unique=True)
    bk_module_name = models.CharField("模块名称", max_length=50)
    bk_set_id = models.IntegerField("所属集群ID")
    bk_biz_id = models.IntegerField("所属业务ID")


class HostInfo(models.Model):
    bk_host_id = models.IntegerField("主机ID", unique=True)
    bk_host_innerip = models.CharField("内网IP", max_length=50)
    operator = models.CharField("维护人", max_length=50, null=True)
    bk_bak_operator = models.CharField("备份维护人", max_length=50, null=True, blank=True)
    bk_biz_id = models.IntegerField("所属业务ID")


class BackupRecord(models.Model):
    bk_host_id = models.IntegerField(verbose_name="主机ID")
    bk_file_dir = models.CharField(verbose_name="备份目录", max_length=1024)
    bk_file_suffix = models.CharField(verbose_name="文件名后缀", max_length=255)
    bk_backup_name = models.CharField(verbose_name="备份文件名", max_length=1024)
    bk_file_create_time = models.CharField(verbose_name="备份时间", max_length=30)
    bk_file_operator = models.CharField(verbose_name="备份人", max_length=30)
    bk_job_link = models.CharField(verbose_name="JOB结果", max_length=100)

    class Meta:
        verbose_name = "备份记录"
        verbose_name_plural = verbose_name


class ApiRequestCount(models.Model):
    """
    API请求次数记录模型（聚合计数），用于运营分析
    """

    api_category = models.CharField(verbose_name="API类别", max_length=255)
    api_name = models.CharField(verbose_name="API名称", max_length=255)
    request_count = models.IntegerField(verbose_name="请求次数", default=0)

    class Meta:
        unique_together = ("api_category", "api_name")  # 联合唯一索引
        verbose_name = "API请求次数"
        verbose_name_plural = "API请求次数"

    def __str__(self):
        return f"{self.api_category}-{self.api_name}"


class ApiRequestLog(models.Model):
    """
    API请求时序日志模型，用于按时间维度分析 API 调用趋势

    每次 API 请求记录一条日志，包含类别、名称、时间和用户信息，
    可在 BKVision 中按小时/天/周维度进行时间序列可视化。
    """

    api_category = models.CharField(verbose_name="API类别", max_length=255)
    api_name = models.CharField(verbose_name="API名称", max_length=255)
    request_time = models.DateTimeField(verbose_name="请求时间", auto_now_add=True, db_index=True)
    user = models.CharField(verbose_name="请求用户", max_length=255, default="")

    class Meta:
        verbose_name = "API请求日志"
        verbose_name_plural = "API请求日志"
        indexes = [
            models.Index(fields=["api_category", "request_time"]),
            models.Index(fields=["api_name", "request_time"]),
        ]

    def __str__(self):
        return f"{self.api_category}-{self.api_name} @ {self.request_time}"
