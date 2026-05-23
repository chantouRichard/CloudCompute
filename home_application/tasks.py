# -*- coding: utf-8 -*-
import json
import logging
import time

from celery import shared_task
from django.db.models import F

from blueking.component.shortcuts import get_client_by_user

from .constants import (
    BACKUP_FILE_PLAN_ID,
    BK_JOB_HOST,
    JOB_BK_BIZ_ID,
    JOB_RESULT_ATTEMPTS_INTERVAL,
    MAX_ATTEMPTS,
    SUCCESS_CODE,
    WAITING_CODE,
)
from .models import ApiRequestCount, ApiRequestLog, BackupRecord

logger = logging.getLogger("celery")


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def async_backup_file(self, host_id_list, search_path, suffix, backup_path, username):
    """
    Celery 异步任务：执行文件备份操作

    参数与 views.backup_file 一致，额外接收 username 用于创建蓝鲸 API 客户端
    """
    logger.info(
        "异步备份任务启动: hosts=%s, path=%s, suffix=%s, backup=%s, user=%s",
        host_id_list,
        search_path,
        suffix,
        backup_path,
        username,
    )

    try:
        client = get_client_by_user(username)
    except Exception as e:
        logger.exception("创建蓝鲸客户端失败: %s", e)
        raise self.retry(exc=e)

    # 1. 执行 JOB 备份方案
    kwargs = {
        "bk_scope_type": "biz",
        "bk_scope_id": JOB_BK_BIZ_ID,
        "job_plan_id": BACKUP_FILE_PLAN_ID,
        "global_var_list": [
            {"name": "host_list", "server": {"host_id_list": host_id_list}},
            {"name": "search_path", "value": search_path},
            {"name": "suffix", "value": suffix},
            {"name": "backup_path", "value": backup_path},
        ],
    }

    try:
        job_instance_id = client.jobv3.execute_job_plan(**kwargs).get("data").get("job_instance_id")
    except Exception as e:
        logger.exception("执行JOB方案失败: %s", e)
        raise self.retry(exc=e)

    # 2. 轮询等待 JOB 执行完成
    status_kwargs = {
        "bk_scope_type": "biz",
        "bk_scope_id": JOB_BK_BIZ_ID,
        "job_instance_id": job_instance_id,
    }

    attempts = 0
    step_instance_id = None

    while attempts < MAX_ATTEMPTS:
        try:
            step_instance_list = (
                client.jobv3.get_job_instance_status(**status_kwargs).get("data").get("step_instance_list")
            )
            current_status = step_instance_list[0].get("status")

            if current_status == WAITING_CODE:
                time.sleep(JOB_RESULT_ATTEMPTS_INTERVAL)
            elif current_status != SUCCESS_CODE:
                logger.error("JOB备份执行失败, job_instance_id=%s, status=%s", job_instance_id, current_status)
                return {"result": False, "message": "backup failed"}
            elif current_status == SUCCESS_CODE:
                step_instance_id = step_instance_list[0].get("step_instance_id")
                break
        except Exception as e:
            logger.exception("轮询JOB状态异常: %s", e)
            raise self.retry(exc=e)

        attempts += 1

    # 3. 获取每台主机的执行日志并创建备份记录
    if step_instance_id:
        for bk_host_id in host_id_list:
            log_data = {
                "bk_scope_type": "biz",
                "bk_scope_id": JOB_BK_BIZ_ID,
                "job_instance_id": job_instance_id,
                "step_instance_id": step_instance_id,
                "bk_host_id": bk_host_id,
            }

            try:
                response = client.jobv3.get_job_instance_ip_log(**log_data).get("data")
                step_res = response.get("log_content")
                json_step_res = json.loads(step_res)

                for step_res_item in json_step_res:
                    step_res_item["bk_host_id"] = bk_host_id
                    step_res_item["bk_file_dir"] = search_path
                    step_res_item["bk_file_suffix"] = suffix
                    step_res_item["bk_file_operator"] = username
                    step_res_item["bk_job_link"] = "{}/biz/{}/execute/task/{}".format(
                        BK_JOB_HOST,
                        JOB_BK_BIZ_ID,
                        job_instance_id,
                    )
                    BackupRecord.objects.create(**step_res_item)
            except Exception as e:
                logger.exception("保存备份记录失败, host=%s: %s", bk_host_id, e)

    logger.info("异步备份任务完成: job_instance_id=%s", job_instance_id)
    return {"result": True, "job_instance_id": job_instance_id}


@shared_task
def async_record_api_request(api_category, api_name, username=""):
    """
    Celery 异步任务：记录 API 请求次数和日志

    同时更新聚合计数器 ApiRequestCount 和时序日志 ApiRequestLog
    """
    try:
        # 更新聚合计数（使用 F() 原子递增）
        api_request_count, _ = ApiRequestCount.objects.get_or_create(
            api_category=api_category,
            api_name=api_name,
        )
        api_request_count.request_count = F("request_count") + 1
        api_request_count.save()

        # 记录带时间维度的请求日志
        ApiRequestLog.objects.create(
            api_category=api_category,
            api_name=api_name,
            user=username,
        )
    except Exception as e:
        logger.exception("异步记录API请求异常: %s", e)
