#!/usr/bin/env python3
"""
External API storage for persistent data using GitHub Gist or external services
"""

import requests
import json
import os
import logging
from typing import Any

logger = logging.getLogger(__name__)

class ExternalStorage:
    def __init__(self):
        self.github_token = os.getenv('GITHUB_TOKEN')
        self.gist_id = os.getenv('GIST_ID')  # Create a private gist for data storage
        
    def save_contest_data(self, data: dict):
        """Save contest data to GitHub Gist"""
        try:
            if not self.github_token or not self.gist_id:
                logger.warning("GitHub storage not configured")
                return False
                
            headers = {
                'Authorization': f'token {self.github_token}',
                'Accept': 'application/vnd.github.v3+json'
            }
            
            gist_data = {
                'files': {
                    'contest_progress.json': {
                        'content': json.dumps(data, indent=2)
                    }
                }
            }
            
            response = requests.patch(
                f'https://api.github.com/gists/{self.gist_id}',
                headers=headers,
                json=gist_data
            )
            
            return response.status_code == 200
            
        except Exception as e:
            logger.error(f"Failed to save to external storage: {e}")
            return False
    
    def load_contest_data(self, default: dict = None):
        """Load contest data from GitHub Gist"""
        try:
            if not self.gist_id:
                return default
                
            response = requests.get(f'https://api.github.com/gists/{self.gist_id}')
            
            if response.status_code == 200:
                gist = response.json()
                content = gist['files']['contest_progress.json']['content']
                return json.loads(content)
            else:
                return default
                
        except Exception as e:
            logger.error(f"Failed to load from external storage: {e}")
            return default

# Usage example:
# storage = ExternalStorage()
# storage.save_contest_data({"total_spent": 134.1056})