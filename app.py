from fastapi import FastAPI, UploadFile, File, HTTPException, Query, Request
from fastapi.responses import FileResponse, JSONResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.middleware.cors import CORSMiddleware
from pathlib import Path
from config import config
from storage import storage_manager
from datetime import datetime
import uvicorn


app = FastAPI(title="文件托管服务", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

BASE_DIR = Path(__file__).resolve().parent
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))

app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")


@app.on_event("startup")
async def startup_event():
    synced_count = await storage_manager.sync_database()
    if synced_count > 0:
        print(f"数据库同步完成，同步了 {synced_count} 个文件记录")
    else:
        print("数据库同步完成，无需要同步的文件")


@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})


@app.get("/api/files")
async def get_files(
    sort: str = Query("upload_time", description="排序字段：name, size, upload_time"),
    order: str = Query("desc", description="排序方向：asc, desc"),
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(20, ge=1, le=100, description="每页数量")
):
    result = await storage_manager.get_file_list(
        page=page,
        page_size=page_size,
        sort_by=sort,
        sort_order=order
    )
    
    formatted_files = []
    for file in result["files"]:
        formatted_files.append({
            "name": file["name"],
            "size": file["size"],
            "size_formatted": storage_manager.format_size(file["size"]),
            "upload_time": file["upload_time"],
            "upload_time_formatted": storage_manager.format_time(file["upload_time"])
        })
    
    return JSONResponse({
        "success": True,
        "files": formatted_files,
        "pagination": {
            "page": result["page"],
            "page_size": result["page_size"],
            "total": result["total"],
            "total_pages": result["total_pages"],
            "sort_by": result["sort_by"],
            "sort_order": result["sort_order"]
        }
    })


@app.post("/api/upload", status_code=201)
async def upload_file(file: UploadFile = File(...)):
    if not file.filename or file.filename == "":
        raise HTTPException(status_code=400, detail="没有选择文件")
    
    try:
        saved_filename = await storage_manager.save_file(
            file_data=file,
            filename=file.filename,
            file_size=file.size if file.size else 0
        )
        return JSONResponse({
            "success": True,
            "message": "文件上传成功",
            "filename": saved_filename
        }, status_code=201)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"上传失败: {str(e)}")


@app.get("/api/download/{filename}")
async def download_file(filename: str):
    file_path = storage_manager.get_file_path(filename)
    
    if not file_path.exists() or not file_path.is_file():
        raise HTTPException(status_code=404, detail="文件不存在")
    
    return FileResponse(
        path=str(file_path),
        media_type="application/octet-stream",
        filename=filename
    )


@app.delete("/api/files/{filename}")
async def delete_file(filename: str):
    try:
        deleted = await storage_manager.delete_file(filename)
        
        if deleted:
            return JSONResponse({
                "success": True,
                "message": "文件删除成功"
            })
        else:
            raise HTTPException(status_code=404, detail="文件不存在")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"删除失败: {str(e)}")


if __name__ == "__main__":
    print(f"文件托管服务已启动，端口: {config.PORT}")
    print(f"上传目录: {config.UPLOAD_FOLDER}")
    print(f"数据库: {config.DATABASE_PATH}")
    print(f"API 文档: http://localhost:{config.PORT}/docs")
    uvicorn.run(
        "app:app",
        host="0.0.0.0",
        port=config.PORT,
        reload=False
    )
