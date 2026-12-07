"""业务异常与统一响应"""
from fastapi import HTTPException, status


class BizError(HTTPException):
    def __init__(self, code: int, message: str, status_code: int = 400):
        self.code = code
        super().__init__(status_code=status_code, detail={"code": code, "message": message})


def ok(data=None, message: str = "success"):
    return {"code": 0, "message": message, "data": data}


def fail(code: int, message: str):
    return {"code": code, "message": message, "data": None}


# 常用错误
def err_bad_request(msg: str = "请求参数错误"):
    return BizError(400, msg, status.HTTP_400_BAD_REQUEST)


def err_unauthorized(msg: str = "未登录或登录已过期"):
    return BizError(401, msg, status.HTTP_401_UNAUTHORIZED)


def err_forbidden(msg: str = "无权限"):
    return BizError(403, msg, status.HTTP_403_FORBIDDEN)


def err_not_found(msg: str = "资源不存在"):
    return BizError(404, msg, status.HTTP_404_NOT_FOUND)


def err_conflict(msg: str = "冲突"):
    return BizError(409, msg, status.HTTP_409_CONFLICT)


def err_payment(msg: str = "额度不足，请订阅会员"):
    return BizError(402, msg, status.HTTP_402_PAYMENT_REQUIRED)
