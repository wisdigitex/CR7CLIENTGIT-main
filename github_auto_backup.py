#!/usr/bin/env python3
"""
Automatic GitHub backup system
Automatically commits data to a separate branch - fully automatic
"""

import os
import json
import logging
import requests
import base64
from datetime import datetime
from typing import Any

logger = logging.getLogger(__name__)

class GitHubAutoBackup:
    def __init__(self):
        # Try to auto-detect GitHub info from Railway
        self.token = os.getenv('GITHUB_TOKEN')
        self.repo = os.getenv('RAILWAY_GIT_REPO_NAME', 'CR7token')  
        self.owner = os.getenv('RAILWAY_GIT_REPO_OWNER', 'Onanemaltd29')
        self.branch = 'data-backup'  # Separate branch for data
        
        if self.token:
            self.ensure_backup_branch()
    
    def ensure_backup_branch(self):
        """Automatically create backup branch if it doesn't exist"""
        try:
            headers = {'Authorization': f'token {self.token}'}
            
            # Check if branch exists
            response = requests.get(
                f'https://api.github.com/repos/{self.owner}/{self.repo}/branches/{self.branch}',
                headers=headers
            )
            
            if response.status_code == 404:
                # Create branch from main
                main_sha = self.get_main_sha()
                if main_sha:
                    self.create_branch(main_sha)
                    
        except Exception as e:
            logger.error(f"Branch creation failed: {e}")
    
    def get_main_sha(self):
        """Get SHA of main branch"""
        try:
            headers = {'Authorization': f'token {self.token}'}
            response = requests.get(
                f'https://api.github.com/repos/{self.owner}/{self.repo}/git/refs/heads/main',
                headers=headers
            )
            if response.status_code == 200:
                return response.json()['object']['sha']
        except:
            pass
        return None
    
    def create_branch(self, sha: str):
        """Create backup branch"""
        try:
            headers = {'Authorization': f'token {self.token}'}
            data = {
                'ref': f'refs/heads/{self.branch}',
                'sha': sha
            }
            response = requests.post(
                f'https://api.github.com/repos/{self.owner}/{self.repo}/git/refs',
                headers=headers,
                json=data
            )
            if response.status_code == 201:
                logger.info(f"✅ Created backup branch: {self.branch}")
        except Exception as e:
            logger.error(f"Failed to create branch: {e}")
    
    def auto_commit_data(self, filename: str, data: Any):
        """Automatically commit data to backup branch"""
        if not self.token:
            return False
            
        try:
            headers = {'Authorization': f'token {self.token}'}
            content = json.dumps(data, indent=2)
            encoded_content = base64.b64encode(content.encode()).decode()
            
            # Get current file SHA if it exists
            file_sha = self.get_file_sha(filename)
            
            commit_data = {
                'message': f'Auto-backup {filename} - {datetime.utcnow().isoformat()}Z',
                'content': encoded_content,
                'branch': self.branch
            }
            
            if file_sha:
                commit_data['sha'] = file_sha
            
            response = requests.put(
                f'https://api.github.com/repos/{self.owner}/{self.repo}/contents/{filename}',
                headers=headers,
                json=commit_data
            )
            
            if response.status_code in [200, 201]:
                logger.debug(f"✅ Auto-committed {filename} to GitHub")
                return True
            else:
                logger.error(f"GitHub commit failed: {response.status_code}")
                return False
                
        except Exception as e:
            logger.error(f"Auto-commit failed: {e}")
            return False
    
    def get_file_sha(self, filename: str):
        """Get current file SHA for updates"""
        try:
            headers = {'Authorization': f'token {self.token}'}
            response = requests.get(
                f'https://api.github.com/repos/{self.owner}/{self.repo}/contents/{filename}?ref={self.branch}',
                headers=headers
            )
            if response.status_code == 200:
                return response.json()['sha']
        except:
            pass
        return None
    
    def auto_load_from_github(self, filename: str, default: Any = None):
        """Automatically load data from GitHub backup"""
        if not self.token:
            return default
            
        try:
            headers = {'Authorization': f'token {self.token}'}
            response = requests.get(
                f'https://api.github.com/repos/{self.owner}/{self.repo}/contents/{filename}?ref={self.branch}',
                headers=headers
            )
            
            if response.status_code == 200:
                content = response.json()['content']
                decoded = base64.b64decode(content).decode()
                data = json.loads(decoded)
                logger.debug(f"✅ Loaded {filename} from GitHub backup")
                return data
                
        except Exception as e:
            logger.error(f"GitHub load failed: {e}")
        
        return default

# Global instance
github_backup = GitHubAutoBackup()

def github_auto_save(filename: str, data: Any):
    """Automatically save to GitHub with zero config"""
    return github_backup.auto_commit_data(filename, data)

def github_auto_load(filename: str, default: Any = None):
    """Automatically load from GitHub with zero config"""
    return github_backup.auto_load_from_github(filename, default)