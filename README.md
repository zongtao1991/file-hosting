# 文件托管服务

一个简单易用的文件托管 Web 应用，支持文件上传、列表浏览、下载和删除。

## 功能特性

- **文件上传**：支持拖拽和点击选择，显示上传进度条，上传完成后自动刷新文件列表
- **文件列表**：展示文件名、大小、上传时间，支持按名称/大小/时间排序
- **文件下载**：点击文件名直接下载
- **文件删除**：每行有删除按钮，删除前弹出确认框
- **配置灵活**：存储路径可通过配置文件或环境变量配置

## 技术栈

- **后端**：Python + Flask
- **前端**：原生 HTML/CSS/JavaScript
- **WSGI 服务器**：Waitress

## 项目结构

```
file-hosting/
├── app.py              # 路由入口
├── config.py           # 配置文件
├── storage.py          # 文件操作逻辑
├── requirements.txt    # 依赖项
├── README.md          # 项目说明
├── templates/
│   └── index.html     # 前端页面
├── static/
│   ├── app.js         # 前端逻辑
│   └── style.css      # 样式文件
└── uploads/           # 默认存储目录（运行时自动创建）
```

## 安装步骤

### 1. 环境要求

- Python 3.7+
- pip 包管理器

### 2. 安装依赖

```bash
cd file-hosting
pip install -r requirements.txt
```

## 配置说明

应用支持通过环境变量进行配置：

| 环境变量 | 默认值 | 说明 |
|---------|-------|------|
| `UPLOAD_FOLDER` | `./uploads/` | 文件存储路径 |
| `PORT` | `7741` | 服务端口 |
| `MAX_CONTENT_LENGTH` | `104857600` | 最大文件大小（字节，默认 100MB） |

### 配置示例

**Windows PowerShell:**
```powershell
$env:UPLOAD_FOLDER = "D:\my-files"
$env:PORT = "8080"
$env:MAX_CONTENT_LENGTH = "52428800"  # 50MB
```

**Windows CMD:**
```cmd
set UPLOAD_FOLDER=D:\my-files
set PORT=8080
set MAX_CONTENT_LENGTH=52428800
```

**Linux/macOS:**
```bash
export UPLOAD_FOLDER=/path/to/my/files
export PORT=8080
export MAX_CONTENT_LENGTH=52428800
```

## 启动服务

### 直接启动

```bash
python app.py
```

启动成功后，控制台会显示：
```
文件托管服务已启动，端口: 7741
上传目录: D:\Claude-task\file-hosting\uploads
```

### 访问应用

打开浏览器，访问：
```
http://localhost:7741
```

## API 接口

### 1. 获取文件列表

**GET** `/api/files`

**查询参数：**
- `sort`：排序字段，可选值：`name`、`size`、`upload_time`（默认）
- `order`：排序顺序，可选值：`asc`（升序）、`desc`（降序，默认）

**响应示例：**
```json
{
  "success": true,
  "files": [
    {
      "name": "document.pdf",
      "size": 1048576,
      "size_formatted": "1.0 MB",
      "upload_time": 1714598400.0,
      "upload_time_formatted": "2026-05-01 08:00:00"
    }
  ],
  "total": 1
}
```

### 2. 上传文件

**POST** `/api/upload`

**请求体：** `multipart/form-data` 格式，包含 `file` 字段

**响应示例：**
```json
{
  "success": true,
  "message": "文件上传成功",
  "filename": "document.pdf"
}
```

### 3. 下载文件

**GET** `/api/download/<filename>`

**说明：** 直接下载指定文件

### 4. 删除文件

**DELETE** `/api/files/<filename>`

**响应示例：**
```json
{
  "success": true,
  "message": "文件删除成功"
}
```

## 使用说明

### 上传文件

1. **拖拽上传**：将文件拖拽到页面上的上传区域
2. **点击上传**：点击"选择文件"按钮，在文件选择器中选择文件
3. **多文件上传**：支持同时选择多个文件
4. **进度显示**：上传过程中会显示进度条和百分比

### 文件列表操作

1. **排序**：使用顶部的排序控件，可以按文件名、大小或上传时间排序
2. **升降序**：点击排序按钮可以切换升序/降序
3. **下载**：点击文件名即可下载文件
4. **删除**：点击删除按钮，确认后删除文件

## 注意事项

1. 文件名中的特殊字符会被替换为下划线，以确保文件系统兼容性
2. 同名文件会自动重命名（添加数字后缀），避免覆盖
3. 默认最大文件大小为 100MB，可通过环境变量 `MAX_CONTENT_LENGTH` 调整
4. 上传目录如果不存在会自动创建
5. 服务使用 Waitress 作为 WSGI 服务器，支持生产环境部署

## 许可证

MIT License
