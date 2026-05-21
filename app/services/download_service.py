"""Download service for game files with license key validation."""
import os
from flask import current_app
from app import db
from app.models import Key, FileDownload, Game
from datetime import datetime


class DownloadService:
    """Manage game file downloads and access control."""
    
    @staticmethod
    def validate_license_key(user_id, game_id, license_key):
        """Validate that user owns a license key for the game."""
        key = Key.query.filter_by(
            user_id=user_id,
            game_id=game_id,
            license_key=license_key
        ).first()
        return key is not None
    
    @staticmethod
    def get_download_path(game_id):
        """Get safe file path for game."""
        game = Game.query.get(game_id)
        if not game:
            return None
        
        upload_folder = current_app.config.get('UPLOAD_FOLDER', 'uploads/games')
        file_path = os.path.join(upload_folder, game.file_path)
        
        # Security: Ensure path is within upload folder
        if not os.path.abspath(file_path).startswith(os.path.abspath(upload_folder)):
            return None
        
        return file_path if os.path.exists(file_path) else None
    
    @staticmethod
    def record_download(user_id, game_id, license_key_id, ip_address=None, user_agent=None):
        """Record a file download."""
        try:
            download = FileDownload(
                user_id=user_id,
                game_id=game_id,
                license_key_id=license_key_id,
                ip_address=ip_address,
                user_agent=user_agent
            )
            db.session.add(download)
            db.session.commit()
            return download
        except Exception as e:
            current_app.logger.error(f"Failed to record download: {e}")
            return None
    
    @staticmethod
    def get_user_downloads(user_id, limit=100):
        """Get user's download history."""
        return FileDownload.query.filter_by(
            user_id=user_id
        ).order_by(FileDownload.downloaded_at.desc()).limit(limit).all()
    
    @staticmethod
    def get_download_stats(game_id):
        """Get download statistics for a game."""
        stats = {
            'total_downloads': FileDownload.query.filter_by(game_id=game_id).count(),
            'downloads_today': FileDownload.query.filter(
                FileDownload.game_id == game_id,
                FileDownload.downloaded_at >= datetime.utcnow().replace(hour=0, minute=0, second=0)
            ).count(),
            'downloads_this_month': FileDownload.query.filter(
                FileDownload.game_id == game_id,
                FileDownload.downloaded_at >= datetime.utcnow().replace(day=1, hour=0, minute=0, second=0)
            ).count(),
            'unique_downloaders': db.session.query(FileDownload.user_id).filter(
                FileDownload.game_id == game_id
            ).distinct().count()
        }
        return stats
    
    @staticmethod
    def check_download_limit(user_id, game_id, max_downloads_per_day=5):
        """Check if user has exceeded download limit for a game."""
        downloads_today = FileDownload.query.filter(
            FileDownload.user_id == user_id,
            FileDownload.game_id == game_id,
            FileDownload.downloaded_at >= datetime.utcnow().replace(hour=0, minute=0, second=0)
        ).count()
        return downloads_today < max_downloads_per_day


def init_download_service(app):
    """Initialize download service."""
    app.download_service = DownloadService()
