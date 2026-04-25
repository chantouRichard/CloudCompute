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
    bk_biz_id = models.IntegerField(u"业务ID", unique=True)
    bk_biz_name = models.CharField(u"业务名称", max_length=50)

class SetInfo(models.Model):
    bk_set_id = models.IntegerField(u"集群ID", unique=True)
    bk_set_name = models.CharField(u"集群名称", max_length=50)
    bk_biz_id = models.IntegerField(u"所属业务ID")

class ModuleInfo(models.Model):
    bk_module_id = models.IntegerField(u"模块ID", unique=True)
    bk_module_name = models.CharField(u"模块名称", max_length=50)
    bk_set_id = models.IntegerField(u"所属集群ID")
    bk_biz_id = models.IntegerField(u"所属业务ID")

class HostInfo(models.Model):
    bk_host_id = models.IntegerField(u"主机ID", unique=True)
    bk_host_innerip = models.CharField(u"内网IP", max_length=50)
    operator = models.CharField(u"维护人", max_length=50, null=True)
    bk_bak_operator = models.CharField(u"备份维护人", max_length=50, null=True, blank=True)
    bk_biz_id = models.IntegerField(u"所属业务ID")