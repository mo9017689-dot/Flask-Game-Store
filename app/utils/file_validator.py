"""File validation utilities for secure file uploads."""
import os
import struct


class FileValidator:
    """Validate files against magic bytes and size limits."""
    
    # Magic bytes for different file types
    MAGIC_BYTES = {
        # ZIP archives (used for game files)
        'zip': [b'PK\x03\x04'],
        # Executable files
        'exe': [b'MZ'],
        # Images
        'png': [b'\x89PNG\r\n\x1a\n'],
        'jpg': [b'\xff\xd8\xff'],
        'jpeg': [b'\xff\xd8\xff'],
        'gif': [b'GIF8'],
        'webp': [b'RIFF'],  # RIFF format, followed by "WEBP"
        # Video
        'mp4': [b'\x00\x00\x00\x20ftyp', b'\x00\x00\x00\x18ftyp', b'\x00\x00\x00\x08ftyp'],
        'webm': [b'\x1a\x45\xdf\xa3'],
        'mov': [b'\x00\x00\x00\x20ftyp'],
    }
    
    # File size limits per type (in bytes)
    SIZE_LIMITS = {
        'exe': 200 * 1024 * 1024,      # 200MB
        'zip': 200 * 1024 * 1024,      # 200MB
        'png': 10 * 1024 * 1024,       # 10MB
        'jpg': 10 * 1024 * 1024,       # 10MB
        'jpeg': 10 * 1024 * 1024,      # 10MB
        'gif': 10 * 1024 * 1024,       # 10MB
        'webp': 10 * 1024 * 1024,      # 10MB
        'mp4': 500 * 1024 * 1024,      # 500MB
        'webm': 500 * 1024 * 1024,     # 500MB
        'mov': 500 * 1024 * 1024,      # 500MB
    }
    
    @staticmethod
    def get_file_extension(filename):
        """Extract file extension from filename."""
        if '.' not in filename:
            return None
        return filename.rsplit('.', 1)[1].lower()
    
    @staticmethod
    def check_magic_bytes(file_obj, allowed_extensions):
        """
        Validate file content against magic bytes.
        
        Args:
            file_obj: File-like object (from Flask FileStorage)
            allowed_extensions: List/set of allowed file extensions
        
        Returns:
            tuple: (is_valid, error_message)
        """
        if not file_obj or not file_obj.filename:
            return False, "No file provided"
        
        # Get extension
        extension = FileValidator.get_file_extension(file_obj.filename)
        if not extension:
            return False, "No file extension"
        
        # Normalize extension
        extension = extension.lower()
        
        # Check if extension is allowed
        if extension not in allowed_extensions:
            return False, f"File extension .{extension} not allowed"
        
        # Read first bytes for magic byte check
        file_obj.seek(0)
        try:
            header = file_obj.read(32)
            file_obj.seek(0)
        except Exception as e:
            return False, f"Error reading file: {str(e)}"
        
        if not header:
            return False, "File is empty"
        
        # Check magic bytes if defined for this extension
        if extension in FileValidator.MAGIC_BYTES:
            valid_signatures = FileValidator.MAGIC_BYTES[extension]
            is_valid = any(header.startswith(sig) for sig in valid_signatures)
            
            if not is_valid:
                return False, f"File content does not match .{extension} format (invalid magic bytes)"
        
        return True, None
    
    @staticmethod
    def check_file_size(file_obj, extension):
        """
        Validate file size against limits.
        
        Args:
            file_obj: File-like object
            extension: File extension
        
        Returns:
            tuple: (is_valid, error_message, file_size)
        """
        if not extension:
            return False, "No extension provided", 0
        
        extension = extension.lower()
        
        # Get size limit
        size_limit = FileValidator.SIZE_LIMITS.get(
            extension,
            500 * 1024 * 1024  # Default to 500MB
        )
        
        # Get file size
        file_obj.seek(0, 2)  # Seek to end
        file_size = file_obj.tell()
        file_obj.seek(0)  # Reset to beginning
        
        if file_size == 0:
            return False, "File is empty", 0
        
        if file_size > size_limit:
            limit_mb = size_limit / (1024 * 1024)
            actual_mb = file_size / (1024 * 1024)
            return False, f"File size {actual_mb:.1f}MB exceeds limit of {limit_mb:.0f}MB", file_size
        
        return True, None, file_size
    
    @staticmethod
    def validate_upload(file_obj, allowed_extensions):
        """
        Comprehensive file validation.
        
        Args:
            file_obj: File-like object (from Flask FileStorage)
            allowed_extensions: List/set of allowed extensions
        
        Returns:
            tuple: (is_valid, error_message)
        
        Raises:
            ValueError: If validation fails
        """
        # Check magic bytes
        is_valid, error = FileValidator.check_magic_bytes(file_obj, allowed_extensions)
        if not is_valid:
            raise ValueError(error)
        
        # Check file size
        extension = FileValidator.get_file_extension(file_obj.filename)
        is_valid, error, _ = FileValidator.check_file_size(file_obj, extension)
        if not is_valid:
            raise ValueError(error)
        
        return True, None
