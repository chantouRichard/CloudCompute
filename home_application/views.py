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
from django.shortcuts import render  # noqa: F401

from blueking.component.shortcuts import get_client_by_request

# 开发框架中通过中间件默认是需要登录态的，如有不需要登录的，可添加装饰器login_exempt
# 装饰器引入 from blueapps.account.decorators import login_exempt

# 开发样例，在这里实现了【查询业务列表接口】


def home(request):
    return "Hello World!"


# -*- coding: utf-8 -*-
import logging

from home_application.models import BizInfo, HostInfo, ModuleInfo, SetInfo

# 获取应用专用日志记录器
logger = logging.getLogger("app")


def get_bizs_list(request):
    """获取业务列表，支持本地缓存优先"""
    try:
        bizs = BizInfo.objects.all()
        if bizs.exists():
            logger.info("从本地数据库读取业务列表")
            return JsonResponse(
                {
                    "result": True,
                    "data": {"count": bizs.count(), "info": list(bizs.values("bk_biz_id", "bk_biz_name"))},
                    "message": "success (from local db)",
                }
            )

        client = get_client_by_request(request)
        kwargs = {"fields": ["bk_biz_id", "bk_biz_name"], "page": {"start": 0, "limit": 100}}
        result = client.cc.search_business(kwargs)

        if result.get("result"):
            biz_list = result["data"].get("info", [])
            for biz in biz_list:
                BizInfo.objects.update_or_create(
                    bk_biz_id=biz["bk_biz_id"], defaults={"bk_biz_name": biz["bk_biz_name"]}
                )
            logger.info("已同步 {} 条业务数据至本地".format(len(biz_list)))
        return JsonResponse(result)
    except Exception as e:
        logger.exception("获取业务列表异常: {}".format(e))
        return JsonResponse({"result": False, "message": str(e)})


def get_sets_list(request):
    """根据业务ID查询集群，并同步本地存储"""
    try:
        bk_biz_id = request.GET.get("bk_biz_id")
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
                    bk_set_id=s["bk_set_id"], defaults={"bk_set_name": s["bk_set_name"], "bk_biz_id": s["bk_biz_id"]}
                )
        return JsonResponse(result)
    except Exception as e:
        logger.exception("获取集群列表异常: {}".format(e))
        return JsonResponse({"result": False, "message": str(e)})


def get_modules_list(request):
    """根据业务和集群ID查询模块"""
    try:
        bk_biz_id = request.GET.get("bk_biz_id")
        bk_set_id = request.GET.get("bk_set_id")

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
                        "bk_biz_id": m["bk_biz_id"],
                    },
                )
        return JsonResponse(result)
    except Exception as e:
        logger.exception("获取模块列表异常: {}".format(e))
        return JsonResponse({"result": False, "message": str(e)})


def get_hosts_list(request):
    """主机查询，包含复杂的参数处理与异常捕获"""
    try:
        bk_biz_id = request.GET.get("bk_biz_id")
        if not bk_biz_id:
            return JsonResponse({"result": False, "message": "bk_biz_id is required"})

        client = get_client_by_request(request)
        # 参数解析安全转换
        start = int(request.GET.get("start", 0))
        limit = int(request.GET.get("limit", 10))

        kwargs = {
            "bk_biz_id": int(bk_biz_id),
            "page": {"start": start, "limit": limit},
            "fields": ["bk_host_id", "bk_host_innerip", "operator", "bk_bak_operator"],
        }

        # 动态组装可选列表参数
        for param, key in [("bk_set_id", "bk_set_ids"), ("bk_module_id", "bk_module_ids")]:
            val = request.GET.get(param)
            if val:
                kwargs[key] = [int(val)]

        # 字符串过滤参数
        operator = request.GET.get("operator")
        if operator:
            kwargs["operator"] = operator

        logger.info("请求主机列表，参数: {}".format(kwargs))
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
                        "bk_biz_id": int(bk_biz_id),
                    },
                )
        return JsonResponse(result)
    except ValueError:
        return JsonResponse({"result": False, "message": "Invalid numeric parameter"})
    except Exception as e:
        logger.exception("主机查询服务故障: {}".format(e))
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
        logger.exception("获取主机详情失败: {}".format(e))
        return JsonResponse({"result": False, "message": str(e)})


import json
import time

from .constants import (
    JOB_BK_BIZ_ID,
    JOB_RESULT_ATTEMPTS_INTERVAL,
    MAX_ATTEMPTS,
    SEARCH_FILE_PLAN_ID,
    SUCCESS_CODE,
    WAITING_CODE,
    WEB_SUCCESS_CODE,
)


def search_file(request):
    """
    根据主机IP、文件目录和文件后缀，查询符合条件的主机文件
    """
    try:
        host_id_list_str = request.GET.get("host_id_list")
        if not host_id_list_str:
            return JsonResponse({"result": False, "message": "host_id_list is required"})

        # 解析出主机ID列表（防止出现空字符串导致报错）
        host_id_list = [int(bk_host_id) for bk_host_id in host_id_list_str.split(",") if bk_host_id]

        # 参考新增：安全解析 start 和 limit
        start = int(request.GET.get("start", 0))
        limit = int(request.GET.get("limit", 10))

        # 1. 构造参数并调用 execute_job_plan 接口执行方案
        kwargs = {
            "bk_scope_type": "biz",
            "bk_scope_id": JOB_BK_BIZ_ID,
            "job_plan_id": SEARCH_FILE_PLAN_ID,
            "global_var_list": [
                {
                    "name": "host_list",
                    "server": {
                        "host_id_list": host_id_list,
                    },
                },
                {
                    "name": "search_path",
                    "value": request.GET.get("search_path"),
                },
                {
                    "name": "suffix",
                    "value": request.GET.get("suffix"),
                },
            ],
        }

        client = get_client_by_request(request)
        # 获取执行方案实例ID
        job_instance_id = client.jobv3.execute_job_plan(**kwargs).get("data").get("job_instance_id")

        # 2. 轮询 get_job_instance_status 接口获取执行状态
        status_kwargs = {
            "bk_scope_type": "biz",
            "bk_scope_id": JOB_BK_BIZ_ID,
            "job_instance_id": job_instance_id,
            "return_ip_result": True,  # 新增：要求返回每台主机的具体执行状态
        }

        attempts = 0
        step_instance_id = None

        while attempts < MAX_ATTEMPTS:
            # 获取执行方案执行状态
            step_instance_list = (
                client.jobv3.get_job_instance_status(**status_kwargs).get("data").get("step_instance_list")
            )
            current_status = step_instance_list[0].get("status")

            if current_status == WAITING_CODE:
                time.sleep(JOB_RESULT_ATTEMPTS_INTERVAL)
            elif current_status != SUCCESS_CODE:
                # 执行异常/失败：解析出具体失败的主机 ID
                failed_hosts = []
                ip_result_list = step_instance_list[0].get("step_ip_result_list", [])

                for ip_result in ip_result_list:
                    # JOB v3 中，主机级别的 status 为 9 代表执行成功，非 9 则为异常/失败/超时等
                    if ip_result.get("status") != 9:
                        failed_hosts.append(ip_result.get("bk_host_id"))

                res_data = {
                    "result": False,
                    "code": WEB_SUCCESS_CODE,
                    "message": "查询失败，主机ID: {}".format(", ".join(str(hid) for hid in failed_hosts)),
                }
                return JsonResponse(res_data)
            elif current_status == SUCCESS_CODE:
                # 执行成功，跳出轮询
                step_instance_id = step_instance_list[0].get("step_instance_id")
                break

            attempts += 1

        # 3. 调用 get_job_instance_ip_log 接口获取每台主机的执行日志
        log_list = []
        if step_instance_id:
            for bk_host_id in host_id_list:
                log_data = {
                    "bk_scope_type": "biz",
                    "bk_scope_id": JOB_BK_BIZ_ID,
                    "job_instance_id": job_instance_id,
                    "step_instance_id": step_instance_id,
                    "bk_host_id": bk_host_id,
                }

                # 查询执行日志
                response = client.jobv3.get_job_instance_ip_log(**log_data).get("data")
                step_res = response.get("log_content")

                # 解析日志内容为 JSON 格式
                json_step_res = json.loads(step_res)
                json_step_res["bk_host_id"] = response.get("bk_host_id")
                log_list.append(json_step_res)

        # 参考新增：使用 start 和 limit 对结果进行内存分页，并可选择返回 total
        paginated_log_list = log_list[start : start + limit]

        res_data = {
            "result": True,
            "code": WEB_SUCCESS_CODE,
            "data": paginated_log_list,
            "total": len(log_list),  # 附带一个总数供前端做分页处理
        }
        return JsonResponse(res_data)

    except ValueError:
        return JsonResponse({"result": False, "message": "Invalid numeric parameter"})
    except Exception as e:
        # 如果你有 logger 可以记录一下日志
        # logger.exception(u"文件查询服务故障: {}".format(e))
        return JsonResponse({"result": False, "message": "Internal Server Error: " + str(e)})


from .constants import (
    BACKUP_FILE_PLAN_ID,
    BK_JOB_HOST,
    JOB_BK_BIZ_ID,
    JOB_RESULT_ATTEMPTS_INTERVAL,
    MAX_ATTEMPTS,
    SUCCESS_CODE,
    WAITING_CODE,
    WEB_SUCCESS_CODE,
)
from .models import BackupRecord


def backup_file(request):
    """
    根据主机IP、文件目录和文件后缀，备份符合条件的主机文件到指定目录
    """
    host_id_list_str = request.GET.get("host_id_list")
    if not host_id_list_str:
        return JsonResponse({"result": False, "message": "host_id_list is required"})
    host_id_list = [int(bk_host_id) for bk_host_id in host_id_list_str.split(",")]
    search_path = request.GET.get("search_path")
    suffix = request.GET.get("suffix")

    # 1. 构造参数并调用 execute_job_plan 接口执行方案
    kwargs = {
        "bk_scope_type": "biz",
        "bk_scope_id": JOB_BK_BIZ_ID,
        "job_plan_id": BACKUP_FILE_PLAN_ID,  # 确保constants中已替换为您自己的方案ID
        "global_var_list": [
            {
                "name": "host_list",
                "server": {
                    "host_id_list": host_id_list,
                },
            },
            {"name": "search_path", "value": search_path},
            {"name": "suffix", "value": suffix},
            {
                "name": "backup_path",
                "value": request.GET.get("backup_path"),
            },
        ],
    }

    client = get_client_by_request(request)
    job_instance_id = client.jobv3.execute_job_plan(**kwargs).get("data").get("job_instance_id")

    # 2. 轮询 get_job_instance_status 接口获取执行状态
    status_kwargs = {
        "bk_scope_type": "biz",
        "bk_scope_id": JOB_BK_BIZ_ID,
        "job_instance_id": job_instance_id,
    }

    attempts = 0
    step_instance_id = None

    while attempts < MAX_ATTEMPTS:
        # 获取执行方案执行状态
        step_instance_list = client.jobv3.get_job_instance_status(**status_kwargs).get("data").get("step_instance_list")
        current_status = step_instance_list[0].get("status")

        if current_status == WAITING_CODE:
            time.sleep(JOB_RESULT_ATTEMPTS_INTERVAL)
        elif current_status != SUCCESS_CODE:
            res_data = {
                "result": False,
                "code": WEB_SUCCESS_CODE,
                "message": "backup failed",
            }
            return JsonResponse(res_data)
        elif current_status == SUCCESS_CODE:
            step_instance_id = step_instance_list[0].get("step_instance_id")
            break

        attempts += 1

    # 3. 调用 get_job_instance_ip_log 接口获取执行日志并生成备份记录
    if step_instance_id:
        for bk_host_id in host_id_list:
            log_data = {
                "bk_scope_type": "biz",
                "bk_scope_id": JOB_BK_BIZ_ID,
                "job_instance_id": job_instance_id,
                "step_instance_id": step_instance_id,
                "bk_host_id": bk_host_id,
            }

            # 查询执行日志
            response = client.jobv3.get_job_instance_ip_log(**log_data).get("data")
            step_res = response.get("log_content")
            json_step_res = json.loads(step_res)

            for step_res_item in json_step_res:
                # 补充必要字段并创建数据库备份记录
                step_res_item["bk_host_id"] = bk_host_id
                step_res_item["bk_file_dir"] = search_path
                step_res_item["bk_file_suffix"] = suffix
                step_res_item["bk_file_operator"] = request.user.username
                step_res_item["bk_job_link"] = "{}/biz/{}/execute/task/{}".format(
                    BK_JOB_HOST,
                    JOB_BK_BIZ_ID,
                    job_instance_id,
                )
                BackupRecord.objects.create(**step_res_item)

    res_data = {
        "result": True,
        "data": "success",
        "code": WEB_SUCCESS_CODE,
    }
    return JsonResponse(res_data)


def get_backup_record(request):
    """
    查询备份记录
    """
    try:
        # 1. 参数解析安全转换（参考 get_hosts_list 方式）
        start = int(request.GET.get("start", 0))
        limit = int(request.GET.get("limit", 10))

        # 2. 获取总数（用于前端展示总页数）
        total = BackupRecord.objects.count()

        # 3. 数据库层面进行排序和切片分页，减少内存开销
        # order_by("-id") 保证最新的备份记录排在前面
        queryset = BackupRecord.objects.all().order_by("-id")
        records = list(queryset[start : start + limit].values())

        res_data = {
            "result": True,
            "code": WEB_SUCCESS_CODE,
            "data": records,
            "total": total,
        }
    except ValueError:
        return JsonResponse({"result": False, "message": "Invalid numeric parameter (start or limit)"})
    except Exception as e:
        # logger.exception(u"查询备份记录失败: {}".format(e))
        return JsonResponse({"result": False, "message": "Internal Server Error: " + str(e)})

    return JsonResponse(res_data)


from .tasks import async_backup_file


def backup_file_async(request):
    """
    异步文件备份接口 —— 使用 Celery 异步任务执行备份

    接收与 sync backup_file 相同的参数，但立即返回任务 ID，
    备份操作在后台 Celery Worker 中执行。
    """
    try:
        host_id_list_str = request.GET.get("host_id_list")
        if not host_id_list_str:
            return JsonResponse({"result": False, "message": "host_id_list is required"})

        host_id_list = [int(hid) for hid in host_id_list_str.split(",") if hid]
        search_path = request.GET.get("search_path", "")
        suffix = request.GET.get("suffix", "")
        backup_path = request.GET.get("backup_path", "")
        username = request.user.username

        if not search_path or not suffix or not backup_path:
            return JsonResponse({"result": False, "message": "search_path, suffix, backup_path are required"})

        task = async_backup_file.delay(host_id_list, search_path, suffix, backup_path, username)

        logger.info("异步备份任务已提交: task_id=%s, user=%s, hosts=%s", task.id, username, host_id_list)
        return JsonResponse(
            {
                "result": True,
                "code": WEB_SUCCESS_CODE,
                "data": {"task_id": task.id, "message": "备份任务已提交，请稍后查看备份记录"},
            }
        )

    except ValueError:
        return JsonResponse({"result": False, "message": "Invalid numeric parameter"})
    except Exception as e:
        logger.exception("提交异步备份任务失败: %s", e)
        return JsonResponse({"result": False, "message": "Internal Server Error: " + str(e)})
