from fastapi.responses import JSONResponse

def success(data, status_code=200):
    if status_code != 200:
        return JSONResponse(status_code=status_code, content={"data": data, "error": None})
    return {"data": data, "error": None}

def error(code: str, message: str, status_code: int = 400):
    return JSONResponse(status_code=status_code, content={"data": None, "error": {"code": code, "message": message}})
