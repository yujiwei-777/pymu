import os
import uuid
from datetime import datetime


def generate_filename(original_filename):
    """生成唯一的文件名"""
    # Only keep the basename in case a path is provided
    basename = os.path.basename(original_filename or '')
    ext = basename.rsplit('.', 1)[1].lower() if '.' in basename else ''
    timestamp = datetime.utcnow().strftime('%Y%m%d%H%M%S')
    unique_id = str(uuid.uuid4())[:8]
    return f"{timestamp}_{unique_id}.{ext}" if ext else f"{timestamp}_{unique_id}"


def save_file(file, upload_folder, allowed_extensions):
    """保存上传的文件"""
    if file and file.filename:
        filename = os.path.basename(file.filename)
        if '.' not in filename:
            return None
        ext = filename.rsplit('.', 1)[1].lower()
        if ext in allowed_extensions:
            new_filename = generate_filename(filename)
            file_path = os.path.join(upload_folder, new_filename)
            file.save(file_path)
            return new_filename
    return None


def paginate_query(query, page=1, per_page=20):
    """分页查询"""
    page = max(1, page)
    per_page = min(max(1, per_page), 100)  # 限制最大每页数量
    
    pagination = query.paginate(
        page=page,
        per_page=per_page,
        error_out=False
    )
    
    return {
        'items': [item.to_dict() for item in pagination.items],
        'total': pagination.total,
        'page': page,
        'per_page': per_page,
        'pages': pagination.pages
    }
