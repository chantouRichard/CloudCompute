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
from django.http import JsonResponse
from django.shortcuts import render

from blueking.component.shortcuts import get_client_by_request


# 开发框架中通过中间件默认是需要登录态的，如有不需要登录的，可添加装饰器login_exempt
# 装饰器引入 from blueapps.account.decorators import login_exempt

# 开发样例，在这里实现了【查询业务列表接口】
from django.http import JsonResponse
from blueking.component.shortcuts import get_client_by_request
from home_application.models import BizInfo

def home(request):
    return "Hello World!"

def get_bizs_list(request):
    """
    获取业务列表
    """
    # [Step A] 优先从数据库获取业务列表
    bizs = BizInfo.objects.all()
    if bizs.exists():
        return JsonResponse({
            "result": True,
            "data": {
                "count": bizs.count(),
                "info": list(bizs.values("bk_biz_id", "bk_biz_name"))
            },
            "message": "success (from local db)"
        })    

    # [Step B] 数据库无数据时，调用蓝鲸 CC 组件接口
    client = get_client_by_request(request)
    kwargs = {
        "fields": ["bk_biz_id", "bk_biz_name"],
        "page": {"start": 0, "limit": 10, "sort": ""}
    }
    
    # 调用 search_business 接口
    result = client.cc.search_business(kwargs)
    
    # [Step C] 如果接口请求成功，将数据同步到数据库
    if result.get("result"):
        biz_list = result["data"].get("info", [])
        for biz in biz_list:
            BizInfo.objects.update_or_create(
                bk_biz_id=biz["bk_biz_id"],
                defaults={"bk_biz_name": biz["bk_biz_name"]}
            )
    
    return JsonResponse(result)


def get_sets_list(request):
    """
    根据业务 ID (bk_biz_id)，查询该业务下的集群列表
    """
    client = get_client_by_request(request)
    
    # 从 GET 请求的 URL 参数中获取 bk_biz_id
    bk_biz_id = request.GET.get('bk_biz_id')
    
    kwargs = {
        "bk_biz_id": bk_biz_id,
        "fields": ["bk_set_id", "bk_set_name", "bk_biz_id"],
    }
    
    # 调用 search_set 接口
    result = client.cc.search_set(kwargs)
    return JsonResponse(result)

def get_modules_list(request):
    """
    根据业务 ID 和 集群 ID，查询对应的模块列表
    """
    client = get_client_by_request(request)
    
    # 构造请求参数，需要同时提供业务 ID 和集群 ID
    kwargs = {
        "bk_biz_id": request.GET.get('bk_biz_id'),
        "bk_set_id": request.GET.get("bk_set_id"),
        "fields": ["bk_module_id", "bk_module_name", "bk_set_id"],
    }
    
    # 调用 search_module 接口
    result = client.cc.search_module(kwargs)
    return JsonResponse(result)

def get_hosts_list(request):
    """
    根据业务、集群、模块、维护人等条件查询主机
    """
    client = get_client_by_request(request)
    
    # 1. 获取基础参数与分页参数
    bk_biz_id = request.GET.get('bk_biz_id')
    start = request.GET.get('start', 0)  # 获取起始位置，默认为 0
    limit = request.GET.get('limit', 10) # 获取每页条数，默认为 10
    
    # 2. 构造基础请求参数
    kwargs = {
        "bk_biz_id": int(bk_biz_id) if bk_biz_id else None,
        "page": {
            "start": int(start),
            "limit": int(limit),
        },
        "fields": ["bk_host_id", "bk_host_innerip", "operator", "bk_bak_operator", "bk_host_name"],
    }
    
    # 3. 动态添加可选参数（注意数据结构：ID类参数需转为 int 列表）
    set_id = request.GET.get("bk_set_id")
    if set_id:
        kwargs["bk_set_ids"] = [int(set_id)]
        
    module_id = request.GET.get("bk_module_id")
    if module_id:
        kwargs["bk_module_ids"] = [int(module_id)]
        
    operator = request.GET.get("operator")
    if operator:
        kwargs["operator"] = operator

    # 调用接口
    result = client.cc.list_biz_hosts(kwargs)
    return JsonResponse(result)


def get_host_detail(request):
    """
    根据主机ID，查询主机属性详情
    """
    client = get_client_by_request(request)
    
    # 构造请求参数，bk_host_id 为必填
    kwargs = {
        "bk_host_id": request.GET.get("bk_host_id"),
    }
    
    # 调用蓝鲸组件：获取主机基础信息
    result = client.cc.get_host_base_info(kwargs)
    return JsonResponse(result)
