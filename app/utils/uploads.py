import os
import uuid
from werkzeug.utils import secure_filename
from app.utils.file_validator import FileValidator


def _ext_ok(filename, allowed):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in allowed


def save_upload(file_storage, upload_folder, allowed_extensions):
    """
    Save uploaded file with validation.
    
    Args:
        file_storage: Flask FileStorage object
        upload_folder: Destination folder
        allowed_extensions: Set of allowed extensions
    
    Returns:
        str: Saved filename, or None if validation fails
    
    Raises:
        ValueError: If file validation fails
    """
    if not file_storage or not file_storage.filename:
        return None
    
    if not _ext_ok(file_storage.filename, allowed_extensions):
        return None
    
    # Validate file content and size
    try:
        FileValidator.validate_upload(file_storage, allowed_extensions)
    except ValueError as e:
        raise ValueError(str(e))
    
    os.makedirs(upload_folder, exist_ok=True)
    filename = f"{uuid.uuid4().hex}_{secure_filename(file_storage.filename)}"
    path = os.path.join(upload_folder, filename)
    file_storage.save(path)
    return filename
