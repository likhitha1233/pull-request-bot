"""
GitHub API Mock for Integration Testing
Provides realistic mock responses for GitHub API endpoints
"""

import json
from unittest.mock import Mock, MagicMock


class GitHubAPIMock:
    """Mock GitHub API responses for integration testing"""
    
    def __init__(self):
        self.pr_comments = []
        self.changed_files = []
        self.pr_details = {}
        self.issue_labels = []
        self.reviewers = []
        self.labels = []
    
    def setup_mocks(self, mock_get, mock_post):
        """Set up mock responses for GitHub API endpoints"""
        
        # Mock GET requests
        def mock_get_side_effect(url, headers=None, **kwargs):
            response = Mock()
            response.status_code = 200
            
            if "/issues/" in url and "/comments" in url:
                # PR comments endpoint
                response.json.return_value = self.pr_comments
            elif "/pulls/" in url and "/files" in url:
                # Changed files endpoint
                response.json.return_value = self.changed_files
            elif "/pulls/" in url and "/files" not in url:
                # PR details endpoint
                response.json.return_value = self.pr_details
            elif "/issues/" in url and "/labels" not in url:
                # Issue details endpoint (for labels)
                response.json.return_value = {"labels": self.issue_labels}
            else:
                # Default response
                response.json.return_value = {}
            
            return response
        
        # Mock POST requests
        def mock_post_side_effect(url, headers=None, json=None, **kwargs):
            response = Mock()
            response.status_code = 201
            response.text = "Created"
            
            if "/issues/" in url and "/comments" in url:
                # Post comment endpoint
                pass  # Success
            elif "/issues/" in url and "/labels" in url:
                # Assign labels endpoint
                if json and "labels" in json:
                    self.labels.extend(json["labels"])
            elif "/pulls/" in url and "/requested_reviewers" in url:
                # Assign reviewers endpoint
                if json and "reviewers" in json:
                    self.reviewers.extend(json["reviewers"])
            else:
                # Default response
                pass
            
            return response
        
        mock_get.side_effect = mock_get_side_effect
        mock_post.side_effect = mock_post_side_effect
    
    def add_pr_comment(self, body):
        """Add a PR comment to mock response"""
        self.pr_comments.append({"body": body})
    
    def add_changed_file(self, filename):
        """Add a changed file to mock response"""
        self.changed_files.append({"filename": filename})
    
    def set_pr_details(self, title, body, reviewers=None, labels=None):
        """Set PR details for mock response"""
        self.pr_details = {
            "title": title,
            "body": body,
            "requested_reviewers": reviewers or [],
            "labels": labels or []
        }
    
    def add_issue_label(self, label):
        """Add an issue label to mock response"""
        self.issue_labels.append({"name": label})
    
    def reset(self):
        """Reset all mock data"""
        self.pr_comments = []
        self.changed_files = []
        self.pr_details = {}
        self.issue_labels = []
        self.reviewers = []
        self.labels = []


def create_realistic_github_mock():
    """Create a realistic GitHub API mock with sample data"""
    mock = GitHubAPIMock()
    
    # Add realistic PR comments
    mock.add_pr_comment("Great work! This looks good to me. 👍")
    mock.add_pr_comment("I have a few minor suggestions but overall this is solid.")
    mock.add_pr_comment("LGTM! Thanks for the contribution.")
    
    # Add realistic changed files
    mock.add_changed_file("backend/server.py")
    mock.add_changed_file("frontend/app.js")
    mock.add_changed_file("bot/reviewer.py")
    mock.add_changed_file("README.md")
    
    # Set realistic PR details
    mock.set_pr_details(
        title="Add new data processing feature",
        body="This PR adds a comprehensive data processing feature to handle incoming data more efficiently. It includes:\n\n- Backend implementation with proper error handling\n- Frontend interface with responsive design\n- Updated documentation\n- Unit tests for new functionality\n\nThe feature processes data in real-time and provides feedback to users. Please review and let me know if you have any questions.",
        reviewers=["backend-reviewer", "frontend-reviewer"],
        labels=["enhancement", "data-processing"]
    )
    
    # Add issue labels
    mock.add_issue_label("enhancement")
    mock.add_issue_label("data-processing")
    mock.add_issue_label("needs-review")
    
    return mock


def create_failure_github_mock():
    """Create a GitHub API mock that simulates failure scenarios"""
    mock = GitHubAPIMock()
    
    # Add minimal data for failure testing
    mock.add_changed_file("test.py")
    mock.set_pr_details(
        title="fix bug",
        body="fixes issue",
        reviewers=[],
        labels=[]
    )
    
    return mock
