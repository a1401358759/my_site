class StatusCode:
    def __init__(self, code, msg, msgcn=""):
        self.code = int(code)
        self.msg = msg
        self.msgcn = msgcn


class CommonError:
    COMMON_BASE = 00000
    SUCCESS = StatusCode(COMMON_BASE + 0, "Successful.", "成功.")
    UNKNOWN = StatusCode(COMMON_BASE + 1, "Unknown error.", "未知错误.")
    FAILED = StatusCode(COMMON_BASE + 2, "Failed.", "失败.")
    PARAM_ERROR = StatusCode(COMMON_BASE + 12, "Params error.", "参数错误")
    NOT_FOUND = StatusCode(COMMON_BASE + 13, "Not found.", "未找到")


class ERRORCODE(CommonError):
    """博客接口沿用公共错误码。"""
