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

def home(request):
    return "Hello World!"

# -*- coding: utf-8 -*-
import logging
from home_application.models import BizInfo, SetInfo, ModuleInfo, HostInfo

# 获取应用专用日志记录器
logger = logging.getLogger('app')

def get_bizs_list(request):
    """获取业务列表，支持本地缓存优先"""
    try:
        bizs = BizInfo.objects.all()
        if bizs.exists():
            logger.info(u"从本地数据库读取业务列表")
            return JsonResponse({
                "result": True,
                "data": {
                    "count": bizs.count(),
                    "info": list(bizs.values("bk_biz_id", "bk_biz_name"))
                },
                "message": "success (from local db)"
            })

        client = get_client_by_request(request)
        kwargs = {"fields": ["bk_biz_id", "bk_biz_name"], "page": {"start": 0, "limit": 100}}
        result = client.cc.search_business(kwargs)

        if result.get("result"):
            biz_list = result["data"].get("info", [])
            for biz in biz_list:
                BizInfo.objects.update_or_create(
                    bk_biz_id=biz["bk_biz_id"],
                    defaults={"bk_biz_name": biz["bk_biz_name"]}
                )
            logger.info(u"已同步 {} 条业务数据至本地".format(len(biz_list)))
        return JsonResponse(result)
    except Exception as e:
        logger.exception(u"获取业务列表异常: {}".format(e))
        return JsonResponse({"result": False, "message": str(e)})

def get_sets_list(request):
    """根据业务ID查询集群，并同步本地存储"""
    try:
        bk_biz_id = request.GET.get('bk_biz_id')
        if not bk_biz_id:
            return JsonResponse({"result": False, "message": "bk_biz_id is required"})

        client = get_client_by_request(request)
        kwargs = {
            "bk_biz_id": bk_biz_id,
            "fields": ["bk_set_id", "bk_set_name", "bk_biz_id"],
        }
        result = client.cc.search_set(kwargs)

        if result.get("result"):
            set_list = result["data"].get("info", [])
            for s in set_list:
                SetInfo.objects.update_or_create(
                    bk_set_id=s["bk_set_id"],
                    defaults={"bk_set_name": s["bk_set_name"], "bk_biz_id": s["bk_biz_id"]}
                )
        return JsonResponse(result)
    except Exception as e:
        logger.exception(u"获取集群列表异常: {}".format(e))
        return JsonResponse({"result": False, "message": str(e)})

def get_modules_list(request):
    """根据业务和集群ID查询模块"""
    try:
        bk_biz_id = request.GET.get('bk_biz_id')
        bk_set_id = request.GET.get('bk_set_id')
        
        client = get_client_by_request(request)
        kwargs = {
            "bk_biz_id": bk_biz_id,
            "bk_set_id": bk_set_id,
            "fields": ["bk_module_id", "bk_module_name", "bk_set_id", "bk_biz_id"],
        }
        result = client.cc.search_module(kwargs)

        if result.get("result"):
            module_list = result["data"].get("info", [])
            for m in module_list:
                ModuleInfo.objects.update_or_create(
                    bk_module_id=m["bk_module_id"],
                    defaults={
                        "bk_module_name": m["bk_module_name"],
                        "bk_set_id": m["bk_set_id"],
                        "bk_biz_id": m["bk_biz_id"]
                    }
                )
        return JsonResponse(result)
    except Exception as e:
        logger.exception(u"获取模块列表异常: {}".format(e))
        return JsonResponse({"result": False, "message": str(e)})

def get_hosts_list(request):
    """主机查询，包含复杂的参数处理与异常捕获"""
    try:
        bk_biz_id = request.GET.get('bk_biz_id')
        if not bk_biz_id:
            return JsonResponse({"result": False, "message": "bk_biz_id is required"})

        client = get_client_by_request(request)
        # 参数解析安全转换
        start = int(request.GET.get('start', 0))
        limit = int(request.GET.get('limit', 10))

        kwargs = {
            "bk_biz_id": int(bk_biz_id),
            "page": {"start": start, "limit": limit},
            "fields": ["bk_host_id", "bk_host_innerip", "operator", "bk_bak_operator"],
        }

        # 动态组装可选列表参数
        for param, key in [('bk_set_id', 'bk_set_ids'), ('bk_module_id', 'bk_module_ids')]:
            val = request.GET.get(param)
            if val: kwargs[key] = [int(val)]
        
        # 字符串过滤参数
        operator = request.GET.get("operator")
        if operator: kwargs["operator"] = operator

        logger.info(u"请求主机列表，参数: {}".format(kwargs))
        result = client.cc.list_biz_hosts(kwargs)

        if result.get("result"):
            host_list = result["data"].get("info", [])
            for host in host_list:
                HostInfo.objects.update_or_create(
                    bk_host_id=host["bk_host_id"],
                    defaults={
                        "bk_host_innerip": host["bk_host_innerip"],
                        "operator": host.get("operator"),
                        "bk_bak_operator": host.get("bk_bak_operator"),
                        "bk_biz_id": int(bk_biz_id)
                    }
                )
        return JsonResponse(result)
    except ValueError:
        return JsonResponse({"result": False, "message": "Invalid numeric parameter"})
    except Exception as e:
        logger.exception(u"主机查询服务故障: {}".format(e))
        return JsonResponse({"result": False, "message": "Internal Server Error: " + format(e)})

def get_host_detail(request):
    """查询主机详情"""
    try:
        bk_host_id = request.GET.get("bk_host_id")
        if not bk_host_id:
            return JsonResponse({"result": False, "message": "bk_host_id is required"})

        client = get_client_by_request(request)
        result = client.cc.get_host_base_info({"bk_host_id": bk_host_id})
        return JsonResponse(result)
    except Exception as e:
        logger.exception(u"获取主机详情失败: {}".format(e))
        return JsonResponse({"result": False, "message": str(e)})