"""北京时间工具：WebUI 与桌面端统一使用 UTC+8。"""
from datetime import datetime, timedelta, timezone
import os
import time


BEIJING = timezone(timedelta(hours=8), "Asia/Shanghai")
DEFAULT_FORMAT = "%Y-%m-%d %H:%M:%S"


def configure_beijing_timezone():
    """强制当前进程使用北京时间，兼容 Windows 无 tzset 的情况。"""
    os.environ["TZ"] = "Asia/Shanghai"
    if hasattr(time, "tzset"):
        time.tzset()


def beijing_now():
    """返回带 +08:00 时区的当前北京时间。"""
    return datetime.now(BEIJING)


def to_beijing(value):
    """把数据库中的 UTC/ISO 时间转换为北京时间；无法解析时返回 None。"""
    if value is None or value == "":
        return None
    if isinstance(value, datetime):
        moment = value
    else:
        text = str(value).strip()
        if not text:
            return None
        if text.endswith("Z"):
            text = text[:-1] + "+00:00"
        try:
            moment = datetime.fromisoformat(text)
        except ValueError:
            return None
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=timezone.utc)
    return moment.astimezone(BEIJING)


def format_beijing(value, fmt=DEFAULT_FORMAT, fallback="—"):
    """按北京时间格式化；空值返回 fallback，无法解析的原样返回。"""
    moment = to_beijing(value)
    if moment is None:
        return fallback if value in (None, "") else str(value)
    return moment.strftime(fmt)
